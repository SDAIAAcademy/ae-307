"""A deterministic, event-driven model of language-model serving replicas behind a gateway.

No model runs here. A replica is a stand-in with a latency profile (data/engine_profiles.json):
it prefills the prompt, then decodes tokens at a rate that falls as more sequences share the
device. The profile is synthetic, shaped like a small open-weight model on one accelerator.

    result = simulate(trace, replicas=2, picker="round_robin")
    result.summary()        # goodput, minutes over objective, replica-hours ...
"""

from __future__ import annotations

import heapq
import json
import math
from collections import OrderedDict, deque
from dataclasses import dataclass, field
from pathlib import Path

_DATA = Path(__file__).resolve().parents[1] / "data"


def profiles() -> dict:
    return json.loads((_DATA / "engine_profiles.json").read_text(encoding="utf-8"))


def single_request(profile: dict, prompt_tokens: int, output_tokens: int) -> dict:
    """One request alone on an idle engine: time to first token, tokens a second, total seconds."""
    ttft = prompt_tokens / profile["prefill_tokens_per_second"]
    decode = output_tokens / profile["decode_tokens_per_second"]
    return {"ttft_s": round(ttft, 2), "tokens_per_second": profile["decode_tokens_per_second"], "total_s": round(ttft + decode, 1)}


@dataclass
class Replica:
    id: int
    ready_at: float
    slots: int
    created_at: float = 0.0
    running: list = field(default_factory=list)      # heap of (end time, serial, request)
    queue: deque = field(default_factory=deque)
    prefixes: OrderedDict = field(default_factory=OrderedDict)
    removed_at: float | None = None
    draining: bool = False
    served: int = 0

    def has_prefix(self, prefix_id) -> bool:
        return prefix_id in self.prefixes

    @property
    def n_running(self) -> int:
        return len(self.running)

    @property
    def n_queued(self) -> int:
        return len(self.queue)


def round_robin():
    state = {"i": -1}

    def pick(replicas, request):
        state["i"] += 1
        return replicas[state["i"] % len(replicas)]

    return pick


def least_queue(replicas, request):
    return min(replicas, key=lambda r: (r.n_queued + r.n_running / r.slots, r.id))


class Autoscaler:
    """The horizontal autoscaler's rule: desired = ceil(current x metric / target), a 10%
    tolerance, and a stabilisation window for scaling down (the highest recommendation of the
    window wins). `metric` names a field of the metrics dict the simulator passes every tick."""

    def __init__(self, metric: str, target: float, min_replicas=1, max_replicas=6, scale_down_window_s=300, tolerance=0.1, activation=0.0, cooldown_s=300):
        self.metric, self.target = metric, target
        self.min, self.max = min_replicas, max_replicas
        self.window, self.tolerance, self.activation = scale_down_window_s, tolerance, activation
        self.cooldown = cooldown_s          # idle seconds before the last replica goes (scale to zero)
        self._recent: deque = deque()
        self._last_active = -math.inf

    def __repr__(self):
        return f"Autoscaler({self.metric} target {self.target}, replicas {self.min}..{self.max}, scale-down window {self.window}s)"

    def desired(self, t: float, metrics: dict, current: int) -> int:
        value = metrics[self.metric]
        if metrics["in_flight_total"] > self.activation:
            self._last_active = t
        if current == 0:  # scaled to zero: an activator wakes the service when work arrives
            want = 1 if metrics["in_flight_total"] > self.activation else 0
        else:
            ratio = value / self.target if self.target else 1.0
            want = current if abs(ratio - 1) <= self.tolerance else math.ceil(current * ratio)
            if want < 1:
                want = 0 if (self.min == 0 and t - self._last_active >= self.cooldown) else 1
        want = max(self.min, min(self.max, want))
        self._recent.append((t, want))
        while self._recent and self._recent[0][0] < t - self.window:
            self._recent.popleft()
        if want == 0:
            return 0                    # the cool-down has passed; the stabilisation window is for N to 1
        return max(want, max(w for _, w in self._recent)) if want < current else want


@dataclass
class Result:
    requests: list
    minutes: list
    replica_seconds: float
    objective_ttft_s: float
    horizon_s: float
    events: list

    def served(self):
        return [r for r in self.requests if not r.get("shed")]

    def summary(self, by: str | None = None) -> dict:
        """Totals, or one row per value of a request field (by='tenant' or by='kind')."""
        if by:
            keys = sorted({r[by] for r in self.requests})
            return {k: self._summary([r for r in self.requests if r[by] == k]) for k in keys}
        out = self._summary(self.requests)
        out["minutes_over_objective"] = sum(1 for m in self.minutes if m["over"])
        out["replica_hours"] = round(self.replica_seconds / 3600, 2)
        return out

    def _summary(self, reqs) -> dict:
        served = [r for r in reqs if not r.get("shed")]
        good = [r for r in served if r["ttft_s"] <= self.objective_ttft_s]
        ttfts = sorted(r["ttft_s"] for r in served)
        return {
            "requests": len(reqs),
            "shed": len(reqs) - len(served),
            "within_objective": len(good),
            "goodput_per_s": round(len(good) / self.horizon_s, 3),
            "good_share": round(len(good) / len(reqs), 4) if reqs else 0.0,
            "ttft_p50_s": round(_quantile(ttfts, 0.50), 2),
            "ttft_p95_s": round(_quantile(ttfts, 0.95), 2),
        }


def _quantile(sorted_values, q):
    if not sorted_values:
        return 0.0
    return sorted_values[min(len(sorted_values) - 1, int(q * len(sorted_values)))]


def cpu_signal(replicas) -> float:
    """What a processor-load metric shows for an engine whose work is on the accelerator:
    one busy core per replica that saturates long before the queue does."""
    live = [r for r in replicas]
    if not live:
        return 0.0
    return sum(0.22 + 0.33 * min(1.0, r.n_running / max(1, r.slots * 0.5)) for r in live) / len(live)


def simulate(trace, *, profile: dict | None = None, replicas: int = 2, picker=None, autoscaler: Autoscaler | None = None,
             cold_start_s: float = 0.0, priority: bool = False, shed=None, objective_ttft_s: float = 2.0, tick_s: float = 15.0,
             prefix_cache_entries: int = 4, start_s: float | None = None, end_s: float | None = None) -> Result:
    """Replay a trace (dicts with t, tenant, kind, prompt_tokens, prefix_id, prefix_tokens,
    output_tokens) against a pool of replicas.

    picker(replicas, request) -> replica   round robin when None
    autoscaler                             an Autoscaler, or None for a fixed pool
    cold_start_s                           seconds before a new replica serves
    priority                               interactive requests leave a replica's queue first
    shed(request, state) -> bool           True rejects the request at the gateway
    """
    profile = profile or profiles()["accelerator"]
    picker = picker or round_robin()
    trace = [r for r in trace if (start_s is None or r["t"] >= start_s) and (end_s is None or r["t"] < end_s)]
    t0 = start_s if start_s is not None else (trace[0]["t"] if trace else 0.0)
    t1 = end_s if end_s is not None else (trace[-1]["t"] + 1 if trace else 1.0)
    pool: list[Replica] = [Replica(i, t0, profile["slots"], t0) for i in range(replicas)]
    retired: list[Replica] = []
    draining: list[Replica] = []
    gateway_queue: deque = deque()     # requests waiting while no replica is ready
    done, events, serial = [], [], [0]
    next_id = [replicas]

    def start(rep: Replica, req, t):
        n = rep.n_running + 1
        cached = rep.has_prefix(req["prefix_id"])
        tokens = req["prompt_tokens"] - (req["prefix_tokens"] if cached else 0)
        crowd = 1 + profile["slowdown_per_sequence"] * (n - 1)
        prefill = tokens / profile["prefill_tokens_per_second"] * crowd
        decode = req["output_tokens"] / (profile["decode_tokens_per_second"] / crowd)
        req.update(ttft_s=round(t - req["t"] + prefill, 3), replica=rep.id, prefix_hit=cached, e2e_s=round(t - req["t"] + prefill + decode, 2))
        rep.prefixes[req["prefix_id"]] = True
        rep.prefixes.move_to_end(req["prefix_id"])
        while len(rep.prefixes) > prefix_cache_entries:
            rep.prefixes.popitem(last=False)
        serial[0] += 1
        heapq.heappush(rep.running, (t + prefill + decode, serial[0], req))
        rep.served += 1

    def pop_queue(rep: Replica):
        if priority:
            for i, q in enumerate(rep.queue):
                if q["kind"] == "interactive":
                    del rep.queue[i]
                    return q
        return rep.queue.popleft()

    def drain(rep: Replica, until):
        while rep.running and rep.running[0][0] <= until:
            end, _, req = heapq.heappop(rep.running)
            done.append(req)
            if rep.queue:
                start(rep, pop_queue(rep), max(end, rep.ready_at))

    def ready(t):
        return [r for r in pool if r.ready_at <= t]

    def reap(t):
        for rep in [r for r in draining if not r.n_running and not r.n_queued]:
            draining.remove(rep)
            rep.removed_at = t
            retired.append(rep)

    def advance(t):
        for rep in pool + draining:
            drain(rep, t)
        reap(t)
        live = ready(t)
        while gateway_queue and live:
            req = gateway_queue.popleft()
            place(req, max(t, req["t"]), live)

    def place(req, t, live):
        rep = picker(live, req)
        if rep.n_running < rep.slots and not rep.queue:
            start(rep, req, max(t, rep.ready_at))
        else:
            rep.queue.append(req)

    def metrics(t):
        live = ready(t)
        qsum = sum(r.n_queued for r in pool) + len(gateway_queue)
        return {
            "cpu_utilisation": round(cpu_signal(live), 3),
            "queue_per_replica": qsum / max(1, len(live)),
            "queue_total": qsum,
            "running_per_replica": sum(r.n_running for r in live) / max(1, len(live)),
            "in_flight_per_replica": (qsum + sum(r.n_running for r in live)) / max(1, len(live)),
            "in_flight_total": qsum + sum(r.n_running for r in pool + draining),
            "ready": len(live), "replicas": len(pool),
        }

    def scale(t):
        m = metrics(t)
        want = autoscaler.desired(t, m, len(pool))
        if want > len(pool):
            for _ in range(want - len(pool)):
                pool.append(Replica(next_id[0], t + cold_start_s, profile["slots"], t))
                next_id[0] += 1
            events.append({"t": t, "event": "scale up", "replicas": len(pool), "metric": round(m[autoscaler.metric], 3)})
        elif want < len(pool):
            idle = sorted(pool, key=lambda r: (r.n_running + r.n_queued, -r.id))
            for rep in idle[: len(pool) - want]:
                pool.remove(rep)          # no new requests; it finishes what it holds, then goes
                rep.draining = True
                draining.append(rep)
                for q in reversed(list(rep.queue)):  # requests still waiting go back to the gateway
                    rep.queue.remove(q)
                    gateway_queue.appendleft(q)
            reap(t)
            events.append({"t": t, "event": "scale down", "replicas": len(pool), "metric": round(m[autoscaler.metric], 3)})

    replica_log = []   # (t, replicas) samples for the per-minute table
    next_tick = t0
    i = 0
    while next_tick < t1 or i < len(trace):
        t_arr = trace[i]["t"] if i < len(trace) else math.inf
        if next_tick <= t_arr and next_tick < t1:
            advance(next_tick)
            if autoscaler:
                scale(next_tick)
            replica_log.append((next_tick, len(pool), metrics(next_tick)))
            next_tick += tick_s
            continue
        if i >= len(trace):
            break
        req = dict(trace[i])
        i += 1
        advance(req["t"])
        state = metrics(req["t"])
        if shed and shed(req, state):
            req.update(shed=True, ttft_s=None)
            done.append(req)
            continue
        live = ready(req["t"])
        if live:
            place(req, req["t"], live)
        else:
            gateway_queue.append(req)
    # finish what is still running or queued
    tail = t1
    for _ in range(100000):
        pending = sum(r.n_running + r.n_queued for r in pool + draining) + len(gateway_queue)
        if not pending:
            break
        tail += tick_s
        advance(tail)
        if autoscaler and gateway_queue and not pool:
            scale(tail)
    for rep in pool + draining:
        rep.removed_at = max(t1, rep.created_at)
    retired.extend(draining)
    replica_seconds = sum(max(0.0, min(r.removed_at, t1) - r.created_at) for r in pool + retired)

    # per-minute table
    by_minute: dict[int, list] = {}
    for r in done:
        by_minute.setdefault(int((r["t"] - t0) // 60), []).append(r)
    minutes = []
    n_minutes = int(math.ceil((t1 - t0) / 60))
    log_i = 0
    for m in range(n_minutes):
        reqs = by_minute.get(m, [])
        ttfts = sorted(r["ttft_s"] for r in reqs if not r.get("shed"))
        p95 = _quantile(ttfts, 0.95)
        while log_i + 1 < len(replica_log) and replica_log[log_i + 1][0] <= t0 + m * 60:
            log_i += 1
        snap = replica_log[log_i] if replica_log else (t0, len(pool), {})
        minutes.append({"minute": m, "requests": len(reqs), "ttft_p95_s": round(p95, 2), "over": bool(ttfts) and p95 > objective_ttft_s,
                        "replicas": snap[1], "queue_total": snap[2].get("queue_total", 0), "cpu_utilisation": snap[2].get("cpu_utilisation", 0.0)})
    done.sort(key=lambda r: r["t"])
    return Result(done, minutes, replica_seconds, objective_ttft_s, t1 - t0, events)


def autoscaler_from(manifest) -> Autoscaler:
    """Read a KEDA ScaledObject (keda.sh/v1alpha1) into an Autoscaler. Triggers understood:
    type cpu (metricType Utilization, metadata.value in percent) and type prometheus, whose
    query names engine_requests_waiting, engine_requests_running or both (metadata.threshold)."""
    import yaml
    doc = yaml.safe_load(manifest) if isinstance(manifest, str) else manifest
    if not isinstance(doc, dict) or doc.get("kind") != "ScaledObject" or doc.get("apiVersion") != "keda.sh/v1alpha1":
        raise ValueError("expected one manifest of kind ScaledObject, apiVersion keda.sh/v1alpha1")
    spec = doc.get("spec", {})
    known = {"scaleTargetRef", "minReplicaCount", "maxReplicaCount", "idleReplicaCount", "cooldownPeriod", "pollingInterval", "triggers", "advanced", "fallback"}
    unknown = sorted(set(spec) - known)
    if unknown:
        raise ValueError(f'ScaledObject: unknown field "spec.{unknown[0]}"')
    if not spec.get("scaleTargetRef", {}).get("name"):
        raise ValueError("ScaledObject: spec.scaleTargetRef.name: Required value")
    triggers = spec.get("triggers") or []
    if len(triggers) != 1:
        raise ValueError("ScaledObject: this lab reads exactly one trigger")
    trig, meta = triggers[0], triggers[0].get("metadata", {})
    if trig.get("type") == "cpu":
        if trig.get("metricType") != "Utilization":
            raise ValueError('cpu trigger: metricType must be "Utilization"')
        metric, target = "cpu_utilisation", float(meta["value"]) / 100
    elif trig.get("type") == "prometheus":
        query = meta.get("query", "")
        if "threshold" not in meta or "serverAddress" not in meta:
            raise ValueError("prometheus trigger: metadata.serverAddress and metadata.threshold are required")
        waiting, running = "engine_requests_waiting" in query, "engine_requests_running" in query
        if not (waiting or running):
            raise ValueError("prometheus trigger: the query names neither engine_requests_waiting nor engine_requests_running")
        metric = "in_flight_per_replica" if waiting and running else ("queue_per_replica" if waiting else "running_per_replica")
        target = float(meta["threshold"])
    else:
        raise ValueError(f'trigger type "{trig.get("type")}" is not emulated here')
    behavior = spec.get("advanced", {}).get("horizontalPodAutoscalerConfig", {}).get("behavior", {})
    window = behavior.get("scaleDown", {}).get("stabilizationWindowSeconds", 300)
    return Autoscaler(metric, target, int(spec.get("minReplicaCount", 0)), int(spec.get("maxReplicaCount", 100)), window, cooldown_s=int(spec.get("cooldownPeriod", 300)))


def desired_replicas(current: int, metric: float, target: float, tolerance: float = 0.1) -> int:
    """The horizontal autoscaler's rule, without bounds or stabilisation."""
    ratio = metric / target
    return current if abs(ratio - 1) <= tolerance else math.ceil(current * ratio)


def cold_start_events(weights_gb: float = 15.2, weights_cached: bool = False, image_cached: bool = True, pull_mb_per_s: float = 120.0,
                      load_gb_per_s: float = 0.55, t0: float = 0.0) -> list:
    """The event log of one replica starting on a node that has a free device. Synthetic, with
    the shape of a real one: every phase has a reason and a timestamp in seconds."""
    t, out = t0, []

    def ev(reason, message, dt):
        nonlocal t
        t += dt
        out.append({"t": round(t, 1), "reason": reason, "message": message})

    ev("Created", "pod created by the deployment", 0.0)
    ev("Scheduled", "assigned to a node; device claim allocated", 2.0)
    ev("Pulled", "engine image " + ("already present on the node" if image_cached else "pulled (6.1 GB)"), 0.5 if image_cached else 6100 / pull_mb_per_s)
    ev("WeightsReady", "weights " + ("already present on the node" if weights_cached else f"pulled ({weights_gb} GB)"), 1.0 if weights_cached else weights_gb * 1000 / pull_mb_per_s)
    ev("Loaded", f"weights loaded into device memory ({weights_gb} GB)", weights_gb / load_gb_per_s)
    ev("Ready", "warm-up request answered; readiness probe passed", 14.0)
    return out


def jain_index(values) -> float:
    """Fairness of a list of shares: 1.0 when all are equal, 1/n when one takes everything."""
    values = list(values)
    if not values or not any(values):
        return 0.0
    return round(sum(values) ** 2 / (len(values) * sum(v * v for v in values)), 4)
