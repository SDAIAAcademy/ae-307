"""Replay of a recorded week of jobs under queue admission, as a job queueing controller does it.

    report = replay(jobs)                       # no queues: whoever comes first takes the devices
    report = replay(jobs, queues=manifests)     # ClusterQueue and LocalQueue manifests (YAML text)

What is modelled, from the queueing controller's documented behaviour: a ClusterQueue with a
nominal quota of devices, an optional cohort in which unused quota is lent (borrowingLimit,
lendingLimit), reclaim of lent quota by eviction (preemption.reclaimWithinCohort), priority
inside a queue (preemption.withinClusterQueue), and strict or best-effort order. A job is
admitted whole or not at all. An evicted job starts again from zero. Time is in minutes from
the start of the week; the model is deterministic."""

from __future__ import annotations

import heapq
from dataclasses import dataclass, field

import yaml

from .cel import parse_quantity
from .cluster import KINDS, PLUGIN_RESOURCE, ApplyError

WEEK_MIN = 7 * 1440
_CQ_SPEC = {"namespaceSelector", "resourceGroups", "cohortName", "preemption", "queueingStrategy", "flavorFungibility", "stopPolicy", "fairSharing", "admissionChecksStrategy"}
_RECLAIM = ("Never", "LowerPriority", "Any")


def parse_queues(manifests) -> dict:
    """Validate ClusterQueue and LocalQueue manifests; return {cluster_queues, namespace_to_queue}."""
    if isinstance(manifests, str):
        try:
            docs = [d for d in yaml.safe_load_all(manifests) if d]
        except yaml.YAMLError as e:
            raise ApplyError(f"error: the manifest is not valid YAML: {e}") from None
    else:
        docs = [d for m in manifests for d in (yaml.safe_load_all(m) if isinstance(m, str) else [m]) if d]
    cqs, local = {}, {}
    for d in docs:
        kind = d.get("kind")
        if kind not in ("ClusterQueue", "LocalQueue", "ResourceFlavor"):
            raise ApplyError(f'error: the replay takes ClusterQueue, LocalQueue and ResourceFlavor manifests, not "{kind}"')
        if d.get("apiVersion") != KINDS[kind][0]:
            raise ApplyError(f'error: resource mapping not found for kind "{kind}" in version "{d.get("apiVersion")}": this cluster serves {KINDS[kind][0]}')
        name = d.get("metadata", {}).get("name")
        if not name:
            raise ApplyError(f"error: {kind}: metadata.name is required")
        spec = d.get("spec", {})
        if kind == "LocalQueue":
            local[d["metadata"].get("namespace", "default")] = spec.get("clusterQueue")
        elif kind == "ClusterQueue":
            unknown = set(spec) - _CQ_SPEC
            if unknown:
                hint = ' (in kueue.x-k8s.io/v1beta2 the field is "cohortName")' if "cohort" in unknown else ""
                raise ApplyError(f'Error from server (BadRequest): strict decoding error: unknown field "spec.{sorted(unknown)[0]}"{hint}')
            quota, borrow, lend = None, None, None
            for g in spec.get("resourceGroups", []):
                for fl in g.get("flavors", []):
                    for r in fl.get("resources", []):
                        if r.get("name") == PLUGIN_RESOURCE:
                            quota = (quota or 0) + parse_quantity(r.get("nominalQuota", 0))
                            if "borrowingLimit" in r:
                                borrow = parse_quantity(r["borrowingLimit"])
                            if "lendingLimit" in r:
                                lend = parse_quantity(r["lendingLimit"])
            if quota is None:
                raise ApplyError(f'The ClusterQueue "{name}" is invalid: no nominalQuota for {PLUGIN_RESOURCE} in spec.resourceGroups[].flavors[].resources[]')
            pre = spec.get("preemption", {}) or {}
            reclaim = pre.get("reclaimWithinCohort", "Never")
            if reclaim not in _RECLAIM:
                raise ApplyError(f'The ClusterQueue "{name}" is invalid: spec.preemption.reclaimWithinCohort: Unsupported value: "{reclaim}": supported values: "Never", "LowerPriority", "Any"')
            cqs[name] = {"name": name, "nominal": int(quota), "cohort": spec.get("cohortName"), "borrowing_limit": borrow, "lending_limit": lend,
                         "reclaim": reclaim, "within": pre.get("withinClusterQueue", "Never"), "strict": spec.get("queueingStrategy", "BestEffortFIFO") == "StrictFIFO"}
    for ns, cq in local.items():
        if cq not in cqs:
            raise ApplyError(f'The LocalQueue in namespace "{ns}" points at ClusterQueue "{cq}", which does not exist')
    return {"cluster_queues": cqs, "namespace_to_queue": local}


@dataclass
class _Run:
    job: dict
    need: int
    queue: str | None
    start: float | None = None
    end: float | None = None
    first_start: float | None = None
    evictions: int = 0
    lost: float = 0.0
    serial: int = 0
    borrowed: int = 0


@dataclass
class Report:
    rows: list
    capacity: int
    queues: dict
    busy_device_minutes: float
    lost_device_minutes: float
    evictions: int
    unplaced: list = field(default_factory=list)

    def per_team(self) -> dict:
        out = {}
        for team in sorted({r["team"] for r in self.rows}):
            waits = sorted(r["wait_min"] for r in self.rows if r["team"] == team)
            out[team] = {"jobs": len(waits), "wait_median_min": round(_q(waits, 0.5), 1), "wait_p90_min": round(_q(waits, 0.9), 1), "wait_max_min": round(waits[-1], 1)}
        return out

    def deadlines(self) -> dict:
        """Nights (0 to 6) on which the nightly embedding run finished after its deadline."""
        nights = {}
        for r in self.rows:
            if r.get("deadline_min") is not None:
                night = r["deadline_min"] // 1440
                nights[night] = max(nights.get(night, 0), r["end_min"] - r["deadline_min"])
        missed = sorted(n for n, late in nights.items() if late > 0)
        return {"nights": len(nights), "missed": len(missed), "missed_nights": missed, "worst_late_min": round(max([0.0] + list(nights.values())), 0)}

    def summary(self) -> dict:
        return {
            "wait": self.per_team(), "deadline": self.deadlines(),
            "utilisation": round(self.busy_device_minutes / (self.capacity * WEEK_MIN), 3),
            "evictions": self.evictions, "lost_device_hours": round(self.lost_device_minutes / 60, 1),
            "jobs_partly_placed": 0, "jobs_never_admitted": len(self.unplaced),
        }

    def table(self, title=None):
        from .cluster import table as _table

        s = self.summary()
        rows = [{"team": t, "jobs": w["jobs"], "median wait (min)": w["wait_median_min"], "p90 wait (min)": w["wait_p90_min"], "longest (min)": w["wait_max_min"]} for t, w in s["wait"].items()]
        _table(rows, title=title)
        d = s["deadline"]
        print(f"nightly run late on {d['missed']} of {d['nights']} nights (worst: {d['worst_late_min']:.0f} min) · utilisation {100 * s['utilisation']:.1f}% · "
              f"evictions {s['evictions']} · work lost {s['lost_device_hours']} device-hours · partly placed {s['jobs_partly_placed']}")
        if self.unplaced:
            print(f"never admitted: {len(self.unplaced)} jobs (their request exceeds what their queue can ever give)")
        return s


def _q(sorted_values, q):
    return sorted_values[min(len(sorted_values) - 1, int(q * len(sorted_values)))] if sorted_values else 0.0


def replay(jobs, queues=None, capacity: int = 6) -> Report:
    """Replay the jobs. `queues` is None (no admission control) or manifests of ClusterQueues and
    LocalQueues. `capacity` is the number of devices the batch tenants may use."""
    cfg = parse_queues(queues) if queues is not None else None
    cqs = cfg["cluster_queues"] if cfg else {}
    runs = []
    for i, j in enumerate(jobs):
        q = None
        if cfg:
            q = cfg["namespace_to_queue"].get(j["namespace"])
            if q is None:
                raise ApplyError(f'jobs of namespace "{j["namespace"]}" have no LocalQueue: add one that points at a ClusterQueue')
        runs.append(_Run(j, j["workers"] * j["gpus_per_worker"], q, serial=i))
    events = [(r.job["submit_min"], 0, r.serial) for r in runs]   # (time, kind, serial); kind 0 submit, 1 finish
    heapq.heapify(events)
    pending: list[_Run] = []
    running: dict[int, _Run] = {}
    usage = {name: 0 for name in cqs}
    done, unplaced = [], []
    busy = lost = 0.0
    evictions = 0
    free = capacity

    def lendable(to: str) -> int:
        """Unused quota the other queues of the cohort would lend to queue `to`."""
        me = cqs[to]
        if not me["cohort"]:
            return 0
        total = 0
        for other in cqs.values():
            if other["name"] == to or other["cohort"] != me["cohort"]:
                continue
            spare = max(0, other["nominal"] - usage[other["name"]])
            if other["lending_limit"] is not None:
                spare = min(spare, int(other["lending_limit"]))
            total += spare
        return total

    def start(r: _Run, t):
        nonlocal free
        r.start, r.end = t, t + r.job["run_min"]
        if r.first_start is None:
            r.first_start = t
        free -= r.need
        if r.queue:
            usage[r.queue] += r.need
        running[r.serial] = r
        heapq.heappush(events, (r.end, 1, r.serial))

    def stop(r: _Run, t, evicted=False):
        nonlocal free, busy, lost, evictions
        free += r.need
        if r.queue:
            usage[r.queue] -= r.need
        del running[r.serial]
        if evicted:
            lost += (t - r.start) * r.need
            busy += min(t, WEEK_MIN) * r.need - min(r.start, WEEK_MIN) * r.need
            evictions += 1
            r.evictions += 1
            r.start = r.end = None
            pending.append(r)
        else:
            busy += (min(t, WEEK_MIN) - min(r.start, WEEK_MIN)) * r.need
            done.append(r)

    def victims_for(r: _Run, t):
        """Running jobs to evict so that r fits inside its own nominal quota, or None."""
        me = cqs[r.queue]
        cands = []
        if me["reclaim"] != "Never" and me["cohort"]:
            for v in running.values():
                o = cqs[v.queue]
                if o["name"] != me["name"] and o["cohort"] == me["cohort"] and usage[o["name"]] > o["nominal"]:
                    if me["reclaim"] == "Any" or v.job["priority"] < r.job["priority"]:
                        cands.append(v)
        if me["within"] == "LowerPriority":
            cands += [v for v in running.values() if v.queue == me["name"] and v.job["priority"] < r.job["priority"]]
        cands.sort(key=lambda v: (v.job["priority"], -v.start))   # lowest priority, most recently started first
        chosen, freed, over = [], 0, dict(usage)
        for v in cands:
            if free + freed >= r.need:
                break
            if v.queue != me["name"] and over[v.queue] <= cqs[v.queue]["nominal"]:
                continue   # that queue is back inside its own quota
            chosen.append(v)
            freed += v.need
            over[v.queue] -= v.need
        return chosen if free + freed >= r.need else None

    def admit(t):
        progressed = True
        while progressed:
            progressed = False
            blocked = set()
            order = (lambda r: (r.job["submit_min"], r.serial)) if cfg is None else (lambda r: (-r.job["priority"], r.job["submit_min"], r.serial))
            for r in sorted(pending, key=order):
                if cfg is None:
                    if r.need <= free:
                        pending.remove(r)
                        start(r, t)
                        progressed = True
                    continue
                me = cqs[r.queue]
                if me["name"] in blocked:
                    continue
                inside = usage[me["name"]] + r.need <= me["nominal"]
                if inside and r.need <= free:
                    ok = True
                elif inside:
                    chosen = victims_for(r, t)
                    ok = chosen is not None
                    for v in chosen or []:
                        stop(v, t, evicted=True)
                else:
                    extra = usage[me["name"]] + r.need - me["nominal"]
                    limit = me["borrowing_limit"]
                    ok = bool(me["cohort"]) and extra <= lendable(me["name"]) and (limit is None or extra <= limit) and r.need <= free
                    if not ok and me["within"] == "LowerPriority" and r.need <= me["nominal"]:
                        chosen = victims_for(r, t)
                        ok = chosen is not None and usage[me["name"]] - sum(v.need for v in chosen if v.queue == me["name"]) + r.need <= me["nominal"]
                        for v in (chosen or []) if ok else []:
                            stop(v, t, evicted=True)
                if ok and r.need <= free:
                    pending.remove(r)
                    start(r, t)
                    progressed = True
                    break   # usage changed: look at the queue again from the top
                if me["strict"]:
                    blocked.add(me["name"])

    while events:
        t, kind, serial = heapq.heappop(events)
        r = runs[serial]
        if kind == 0:
            biggest = capacity if cfg is None else cqs[r.queue]["nominal"] + (capacity if cqs[r.queue]["cohort"] else 0)
            if r.need > min(capacity, biggest):
                unplaced.append(r)
            else:
                pending.append(r)
        else:
            if serial not in running or running[serial].end != t:
                continue   # a stale finish of a job that was evicted
            stop(r, t)
        admit(t)

    rows = []
    for r in sorted(done, key=lambda r: r.serial):
        rows.append({"id": r.job["id"], "team": r.job["team"], "namespace": r.job["namespace"], "kind": r.job["kind"], "devices": r.need,
                     "submit_min": r.job["submit_min"], "start_min": r.start, "end_min": r.end, "wait_min": r.start - r.job["submit_min"],
                     "evictions": r.evictions, "deadline_min": r.job.get("deadline_min")})
    return Report(rows, capacity, cqs, busy, lost, evictions, [r.job["id"] for r in unplaced])
