"""A deterministic model of pod priority and preemption on the platform's five 48 GiB devices during
the morning ramp, in steps of five seconds.

The letter assistant's autoscaler asks for more replicas as the clinics open (data/morning_devices.json); each
replica needs one whole device. Batch jobs hold the devices: the last job of the nightly
embedding run and an imaging training job, with a second training job waiting. Which pod gets a
device, and whom it may evict, follows the priority classes you write:

    classes = priority_classes(yaml_text)          # validated like the API server would
    result = simulate(morning, classes, assign={"letters": "serving", "records": "batch", ...})
    result["letters"]["replica_minutes_short"], result["evictions"], result["jobs"]

The scheduler here keeps the rules of the real one that matter for the lab: pending pods are
tried in order of priority, then of submission; a pod may evict only pods of lower priority;
a class with preemptionPolicy Never jumps the queue and evicts nobody; a victim keeps its device
for its grace period. Among victims of equal priority it takes the job that started last. The
real scheduler has more rules (disruption budgets, fewest victims, nodes): read them before
relying on an order. Every number is a property of synthetic data, not a measurement.
"""

from __future__ import annotations

import math

import yaml

API = "scheduling.k8s.io/v1"
MAX_USER_VALUE = 1_000_000_000
POLICIES = ("PreemptLowerPriority", "Never")
STEP_S = 5


def priority_classes(text: str) -> dict:
    """Read PriorityClass manifests: {name: {"value", "preemptionPolicy", "globalDefault"}}.
    Raises ValueError with the message the API server would give for the mistakes the lab meets."""
    try:
        docs = [d for d in yaml.safe_load_all(text) if d]
    except yaml.YAMLError as e:
        raise ValueError(f"error: the manifest is not valid YAML: {e}") from None
    out, defaults = {}, []
    for d in docs:
        if d.get("kind") != "PriorityClass":
            raise ValueError(f'error: expected kind PriorityClass, got "{d.get("kind")}"')
        if d.get("apiVersion") != API:
            raise ValueError(f'error: resource mapping not found for kind "PriorityClass" in version "{d.get("apiVersion")}": this cluster serves {API}')
        name = (d.get("metadata") or {}).get("name", "")
        if not name:
            raise ValueError("error: PriorityClass: metadata.name is required")
        if name.startswith("system-"):
            raise ValueError(f'The PriorityClass "{name}" is invalid: metadata.name: Forbidden: the prefix "system-" is reserved')
        if set(d) - {"apiVersion", "kind", "metadata", "value", "globalDefault", "description", "preemptionPolicy"}:
            extra = sorted(set(d) - {"apiVersion", "kind", "metadata", "value", "globalDefault", "description", "preemptionPolicy"})[0]
            hint = " (a PriorityClass has no spec: value sits at the top level)" if extra == "spec" else ""
            raise ValueError(f'Error from server (BadRequest): strict decoding error: unknown field "{extra}"{hint}')
        value = d.get("value")
        if not isinstance(value, int) or isinstance(value, bool):
            raise ValueError(f'The PriorityClass "{name}" is invalid: value: Required value: an integer')
        if value > MAX_USER_VALUE:
            raise ValueError(f'The PriorityClass "{name}" is invalid: value: Invalid value: {value}: must be at most {MAX_USER_VALUE:,}; higher values are reserved for system classes')
        policy = d.get("preemptionPolicy", "PreemptLowerPriority")
        if policy not in POLICIES:
            raise ValueError(f'The PriorityClass "{name}" is invalid: preemptionPolicy: Unsupported value: "{policy}": supported values: "Never", "PreemptLowerPriority"')
        if d.get("globalDefault"):
            defaults.append(name)
        out[name] = {"value": value, "preemptionPolicy": policy, "globalDefault": bool(d.get("globalDefault"))}
    if len(defaults) > 1:
        raise ValueError(f"error: only one PriorityClass may set globalDefault: true; found {', '.join(defaults)}")
    return out


def _priority(classes: dict, name: str | None) -> tuple[int, str]:
    if name is None:
        default = [c for c in classes.values() if c["globalDefault"]]
        return (default[0]["value"], default[0]["preemptionPolicy"]) if default else (0, "PreemptLowerPriority")
    if name not in classes:
        raise ValueError(f'pods "{name}" is forbidden: no PriorityClass with name {name} was found')
    return classes[name]["value"], classes[name]["preemptionPolicy"]


def simulate(morning: dict, classes: dict | None = None, *, assign: dict | None = None, grace_s: int = 30) -> dict:
    """Replay the morning.

    classes       from priority_classes(); None or {} means no classes (every pod has priority 0)
    assign        {tenant: class name}; a tenant left out gets the global default, or 0
    grace_s       the victims' termination grace period, in seconds
    """
    classes = classes or {}
    assign = assign or {}
    n_dev = morning["devices"]
    horizon = morning["minutes"] * 60
    cold = morning["cold_start_s"]
    write_s = morning["checkpoint_write_s"]
    desired = morning["letters_desired"]

    def prio(tenant):
        return _priority(classes, assign.get(tenant))

    devices: list = [None] * n_dev      # None, ("letters", id), ("job", name) or ("hold", free_at, reserved for)
    jobs = {}
    serial = [0]
    for j in morning["jobs"]:
        p, pol = prio(j["tenant"])
        job = {**j, "priority": p, "policy": pol, "progress_s": j["done_min"] * 60, "state": "pending", "devices_held": [],
               "started_s": None, "finished_s": None, "lost_device_s": 0.0, "evicted": 0, "order": j["submitted_min"] * 60}
        jobs[j["name"]] = job
    for j in morning["jobs"]:
        if j.get("running_at_start"):
            job = jobs[j["name"]]
            free = [i for i, d in enumerate(devices) if d is None][: job["devices"]]
            for i in free:
                devices[i] = ("job", job["name"])
            job.update(state="running", devices_held=free, started_s=j["started_min"] * 60)
    replicas = []                        # {"id", "device", "ready_s", "pending_since", "order"}
    kp, kpol = prio("letters")
    for _ in range(morning["letters_start_replicas"]):
        i = devices.index(None)
        devices[i] = ("letters", len(replicas))
        replicas.append({"id": len(replicas), "device": i, "ready_s": -1, "order": -10**9})
    next_id = [len(replicas)]
    evictions, short, short_minutes, idle_device_s = [], 0.0, 0, 0.0
    per_minute = []

    def free_devices():
        return [i for i, d in enumerate(devices) if d is None]

    def last_checkpoint(job):
        every = job["checkpoint_every_min"] * 60
        return math.floor(job["progress_s"] / every) * every

    def evict(job, t, preemptor):
        keep = job["progress_s"] if grace_s >= write_s else last_checkpoint(job)
        lost = job["progress_s"] - keep
        job["lost_device_s"] += lost * job["devices"]
        job["progress_s"] = keep
        job["evicted"] += 1
        for i in job["devices_held"]:
            devices[i] = ("hold", t + grace_s, None)
        evictions.append({"minute": round(t / 60, 1), "victim": job["name"], "devices": job["devices"], "by": preemptor,
                          "work lost, device-min": round(lost * job["devices"] / 60, 1)})
        job.update(state="pending", devices_held=[], order=job["order"])

    def bind_replica(rep, i, t):
        devices[i] = ("letters", rep["id"])
        rep["device"] = i
        rep["ready_s"] = t + cold

    def start_job(job, idx, t):
        for i in idx:
            devices[i] = ("job", job["name"])
        job.update(state="running", devices_held=list(idx), started_s=t)

    for t in range(0, horizon, STEP_S):
        # devices whose grace period has ended
        for i, d in enumerate(devices):
            if d and d[0] == "hold" and d[1] <= t:
                devices[i] = None
                if d[2] is not None and d[2]["device"] is None and d[2] in replicas:
                    bind_replica(d[2], i, t)
        # running jobs make progress; finished jobs free their devices
        for job in jobs.values():
            if job["state"] == "running":
                job["progress_s"] += STEP_S
                if job["progress_s"] >= job["work_min"] * 60:
                    job.update(state="done", finished_s=t + STEP_S)
                    for i in job["devices_held"]:
                        devices[i] = None
                    job["devices_held"] = []
        # the autoscaler's wish for this minute
        want = desired[min(t // 60, len(desired) - 1)]
        if want > len(replicas):
            for _ in range(want - len(replicas)):
                replicas.append({"id": next_id[0], "device": None, "ready_s": None, "order": t})
                next_id[0] += 1
        elif want < len(replicas):
            for rep in sorted(replicas, key=lambda r: (r["device"] is not None, -r["id"]))[: len(replicas) - want]:
                if rep["device"] is not None:
                    devices[rep["device"]] = None
                for i, d in enumerate(devices):  # a hold reserved for it is released to the others
                    if d and d[0] == "hold" and d[2] is rep:
                        devices[i] = ("hold", d[1], None)
                replicas.remove(rep)
        # scheduling: pending pods by priority, then by submission
        pending = [("letters", r, kp, kpol, 1, r["order"]) for r in replicas if r["device"] is None and not any(d and d[0] == "hold" and d[2] is r for d in devices)]
        pending += [("job", j, j["priority"], j["policy"], j["devices"], j["order"]) for j in jobs.values() if j["state"] == "pending"]
        pending.sort(key=lambda x: (-x[2], x[5], x[1]["id"] if x[0] == "letters" else 0))
        for kind, obj, p, pol, need, _ in pending:
            free = free_devices()
            if len(free) >= need:
                if kind == "letters":
                    bind_replica(obj, free[0], t)
                else:
                    start_job(obj, free[:need], t)
                continue
            if pol != "PreemptLowerPriority":
                continue
            # victims: running jobs of lower priority, the lowest priority and the latest start first
            got = len(free)
            victims = sorted([j for j in jobs.values() if j["state"] == "running" and j["priority"] < p],
                             key=lambda j: (j["priority"], -j["started_s"]))
            chosen = []
            for v in victims:
                if got >= need:
                    break
                chosen.append(v)
                got += v["devices"]
            if got < need:
                continue
            for v in chosen:
                evict(v, t, "letters" if kind == "letters" else obj["name"])
            # the preemptor is nominated: one held device is reserved for it
            if kind == "letters":
                held = [i for i, d in enumerate(devices) if d and d[0] == "hold" and d[2] is None]
                if free:
                    bind_replica(obj, free[0], t)
                elif held:
                    devices[held[0]] = ("hold", devices[held[0]][1], obj)
        # measure this step
        ready = sum(1 for r in replicas if r["ready_s"] is not None and r["ready_s"] <= t)
        gap = max(0, want - ready)
        short += gap * STEP_S / 60
        idle_device_s += sum(1 for d in devices if d is None) * STEP_S
        if t % 60 == 0:
            per_minute.append({"minute": t // 60, "wanted": want, "ready": ready})
            short_minutes += 1 if gap else 0

    job_rows = {}
    for job in jobs.values():
        fin = job["finished_s"]
        row = {"finished minute": None if fin is None else round(fin / 60, 1), "evicted": job["evicted"],
               "work lost, device-min": round(job["lost_device_s"] / 60, 1)}
        if job.get("deadline_min") is not None:
            row["deadline minute"] = job["deadline_min"]
            row["late by, min"] = None if fin is None else max(0.0, round(fin / 60 - job["deadline_min"], 1))
            if fin is None:
                row["late by, min"] = f"> {morning['minutes'] - job['deadline_min']}"
        job_rows[job["name"]] = row
    return {
        "letters": {"replica_minutes_short": round(short, 1), "minutes_short": short_minutes,
                   "peak_ready": max(r["ready"] for r in per_minute)},
        "jobs": job_rows,
        "evictions": evictions,
        "work_lost_device_min": round(sum(j["lost_device_s"] for j in jobs.values()) / 60, 1),
        "idle_device_hours": round(idle_device_s / 3600, 2),
        "per_minute": per_minute,
    }


def headline(result: dict, deadline_job: str = "indexer-night-4") -> dict:
    """One row for a comparison table."""
    f = result["jobs"].get(deadline_job, {})
    return {"letter-assistant replica-minutes short": result["letters"]["replica_minutes_short"],
            "minutes with too few replicas": result["letters"]["minutes_short"],
            "nightly run late by, min": f.get("late by, min"),
            "evictions": len(result["evictions"]),
            "batch work lost, device-min": result["work_lost_device_min"]}


QUOTA_API = "v1"


def admit(namespace: str, priority_class: str | None, quotas: list, limited: tuple = ("serving",)) -> tuple[bool, str]:
    """The ResourceQuota admission rule for limited priority classes: a pod that names a limited
    class is admitted only in a namespace with a ResourceQuota whose scopeSelector matches it,
    and while that quota's pod count is not used up (counts are not tracked here: the lab
    checks the scope)."""
    if priority_class not in limited:
        return True, "admitted: the class is not limited"
    for q in quotas:
        if q.get("kind") != "ResourceQuota" or q.get("apiVersion") != QUOTA_API:
            continue
        if (q.get("metadata") or {}).get("namespace", "default") != namespace:
            continue
        for e in ((q.get("spec") or {}).get("scopeSelector") or {}).get("matchExpressions", []):
            if e.get("scopeName") == "PriorityClass" and e.get("operator") == "In" and priority_class in e.get("values", []):
                return True, f"admitted: quota {q['metadata']['name']} in {namespace} covers class {priority_class}"
    return False, f'pods is forbidden: insufficient quota to match these scopes: [{{PriorityClass In [{priority_class}]}}] in namespace {namespace}'
