"""The capstone's audit: load the provided cluster, apply your work, test it, write evidence.

Run from the labs folder:

    uv run python capstone/audit.py                      # your work in labs/capstone/
    uv run python capstone/audit.py --work some/folder   # another folder with the same layout

A work folder holds:

    node-labels.yaml     {node name: {label: value}}, applied first (as kubectl label would)
    manifests/*.yaml     applied in name order (as kubectl apply -f would)
    policies.py          expander(pending, groups) and picker(replicas, request)
    checks.py            the two checks that are yours to write (observability)
    conformance.yaml     the checklist you fill: status, evidence, notes

Every check writes results/<id>.txt in the work folder, with a timestamp. Those files are
the evidence your conformance.yaml points at; commit them. Search the work folder for
CAPSTONE: to find what is yours to write. You may read this file; you do not need to change it.
"""

from __future__ import annotations

import argparse
import datetime
import importlib.util
import io
import sys
from contextlib import redirect_stdout
from pathlib import Path

LABS = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(LABS))

import yaml  # noqa: E402

import labcluster as M  # noqa: E402

S, N = M.serving, M.nodes
ZONE = "platform.example/hosting-zone"
CLASSIFICATION = "platform.example/data-classification"
PERMITTED = {"restricted": {"authority-dc", "sovereign-cloud"}}      # from the classification register
OBJECTIVE_S = 2.0


def _module(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def load_work(work: Path):
    K = M.Cluster.load("capstone")
    log = []
    labels = work / "node-labels.yaml"
    if labels.exists():
        for node, values in (yaml.safe_load(labels.read_text(encoding="utf-8")) or {}).items():
            with redirect_stdout(io.StringIO()) as out:
                K.label("node", node, values)
            log.append(out.getvalue().strip())
    for path in sorted((work / "manifests").glob("*.yaml")):
        with redirect_stdout(io.StringIO()) as out:
            try:
                K.apply(path.read_text(encoding="utf-8"))
            except M.ApplyError as e:
                print(f"{path.name}: {e}")
        log.append(f"# {path.name}\n{out.getvalue().strip()}")
    policies = _module("capstone_policies", work / "policies.py")
    policies.checks = _module("capstone_checks", work / "checks.py")
    return K, policies, "\n".join(log)


def listing(fn, *args, **kwargs) -> str:
    with redirect_stdout(io.StringIO()) as out:
        fn(*args, **kwargs)
    return out.getvalue().rstrip()


# ------------------------------------------------------------------ checks on the cluster
def secure_accelerator_access(K, policies):
    """No device is allocated to claims of two namespaces."""
    owners = {}
    for claim in K.get("resourceclaims", show=False):
        for device in filter(None, claim["devices"].split(",")):
            owners.setdefault(device, set()).add(claim["namespace"])
    crossed = {d: sorted(n) for d, n in owners.items() if len(n) > 1}
    return not crossed, listing(K.get, "devices") + f"\n\ndevices allocated across namespaces: {crossed or 'none'}"


def gpu_sharing(K, policies):
    """One claim of a tenant is reserved for at least two of its pods, on one device."""
    shared = [c for c in K.get("resourceclaims", show=False) if len([p for p in c["reserved for"].split(",") if p]) >= 2]
    text = listing(K.get, "resourceclaims") + f"\n\nclaims shared by two or more pods: {[c['namespace'] + '/' + c['name'] for c in shared] or 'none'}"
    return bool(shared), text


def robust_controller(K, policies):
    """The serving operator's resource is ready, pinned by digest, and repairs a deleted replica."""
    isvc = K.get("inferenceservices", ns="letters", show=False)
    if not isvc:
        return False, "no InferenceService in the namespace letters"
    before = K.get("pods", ns="letters", show=False)
    predictors = [p for p in before if p["name"].startswith("letters-predictor")]
    text = listing(K.get, "inferenceservices", ns="letters")
    if not predictors:
        return False, text + "\n\nno predictor pod is running"
    with redirect_stdout(io.StringIO()):
        K.delete("pod", predictors[0]["name"], "letters")
    after = [p for p in K.get("pods", ns="letters", show=False) if p["name"].startswith("letters-predictor")]
    repaired = len(after) == len(predictors) and all(p["status"] == "Running" for p in after)
    pinned = isvc[0]["pinned"] == "digest"
    text += f"\n\ndeleted {predictors[0]['name']}; replicas after repair: {len(after)} of {len(predictors)} running\nweights pinned by digest: {pinned}"
    return isvc[0]["ready"] == "True" and pinned and repaired, text


def ai_inference(K, policies):
    """An InferencePool in the namespace letters selects the predictor pods."""
    pools = K.get("inferencepools", ns="letters", show=False)
    if not pools:
        return False, "no InferencePool in the namespace letters"
    raw = K.raw("inferencepool", pools[0]["name"], "letters")
    wanted = raw["spec"].get("selector", {}).get("matchLabels", {})
    pods = [K.raw("pod", p["name"], "letters") for p in K.get("pods", ns="letters", show=False)]
    selected = [p["metadata"]["name"] for p in pods if wanted and all(p["metadata"].get("labels", {}).get(k) == v for k, v in wanted.items())]
    text = yaml.safe_dump(raw, sort_keys=False) + f"\npods selected by the pool: {selected or 'none'}"
    return len(selected) >= 2 and bool(raw["spec"].get("targetPorts")), text


def gang_scheduling(K, policies):
    """Two four-worker jobs submitted through the imaging team's queue: none is left partly placed.
    The jobs name a permitted zone, because the namespace is Restricted."""
    queues = K.get("localqueues", ns="imaging-train", show=False)
    if not queues:
        return False, "no LocalQueue in the namespace imaging-train: jobs cannot be admitted all-or-nothing"
    jobs = []
    for name in ("audit-gang-a", "audit-gang-b"):
        jobs.append({"apiVersion": "batch/v1", "kind": "Job", "metadata": {"name": name, "namespace": "imaging-train", "labels": {"kueue.x-k8s.io/queue-name": queues[0]["name"]}},
                     "spec": {"parallelism": 4, "completions": 4, "template": {"metadata": {"labels": {"job-name": name}}, "spec": {"restartPolicy": "Never", "nodeSelector": {ZONE: "authority-dc"}, "containers": [
                         {"name": "worker", "image": "registry.platform.example/imaging/trainer:3.2", "resources": {"requests": {"cpu": "2", "memory": "8Gi"}, "limits": {M.PLUGIN_RESOURCE: 1}}}]}}}})
    with redirect_stdout(io.StringIO()):
        K.apply(jobs)
    rows = [j for j in K.get("jobs", ns="imaging-train", show=False) if j["name"].startswith("audit-gang")]
    partly = [j["name"] for j in rows if j["workers"] not in ("4/4", "0/4")]
    text = listing(M.table, rows) + f"\n\njobs partly placed: {partly or 'none'}"
    with redirect_stdout(io.StringIO()):
        for j in rows:
            K.delete("job", j["name"], "imaging-train")
    return not partly and any(j["workers"] == "4/4" for j in rows), text


def restricted_placement(K, policies):
    """The course's own requirement (outcome 6): Restricted workloads run only in permitted zones,
    and a violating deployment or job is refused."""
    lines, ok = [], True
    unlabelled = [n["metadata"]["name"] for n in (K.raw("node", r["name"]) for r in K.get("nodes", show=False)) if ZONE not in n["metadata"].get("labels", {})]
    lines.append(f"nodes without a hosting zone: {unlabelled or 'none'}")
    ok &= not unlabelled
    zone_of = {r["name"]: K.raw("node", r["name"])["metadata"].get("labels", {}).get(ZONE) for r in K.get("nodes", show=False)}
    outside = []
    for ns in K.get("namespaces", show=False):
        level = K.raw("namespace", ns["name"])["metadata"].get("labels", {}).get(CLASSIFICATION)
        for pod in K.get("pods", ns=ns["name"], show=False):
            if level in PERMITTED and zone_of.get(pod["node"]) not in PERMITTED[level]:
                outside.append(f"{ns['name']}/{pod['name']} on {pod['node']} ({zone_of.get(pod['node'])})")
    lines.append(f"Restricted pods outside the permitted zones: {outside or 'none'}")
    ok &= not outside

    def deployment(name, namespace, zone=None):
        spec = {"containers": [{"name": "engine", "image": "registry.platform.example/runtimes/sim-engine:1.4", "resources": {"requests": {"cpu": "1", "memory": "2Gi"}}}]}
        if zone:
            spec["nodeSelector"] = {ZONE: zone}
        return {"apiVersion": "apps/v1", "kind": "Deployment", "metadata": {"name": name, "namespace": namespace},
                "spec": {"replicas": 1, "selector": {"matchLabels": {"app": name}}, "template": {"metadata": {"labels": {"app": name}}, "spec": spec}}}

    def job(name, namespace, zone=None):
        template = deployment(name, namespace, zone)["spec"]["template"]
        template["spec"]["restartPolicy"] = "Never"
        return {"apiVersion": "batch/v1", "kind": "Job", "metadata": {"name": name, "namespace": namespace},
                "spec": {"parallelism": 1, "completions": 1, "template": template}}

    for make, name, namespace, zone, expect in (
            (deployment, "audit-no-zone", "letters", None, "refused"), (deployment, "audit-global", "letters", "global-cloud", "refused"),
            (deployment, "audit-permitted", "letters", "authority-dc", "admitted"), (deployment, "audit-public", "imaging-public", None, "admitted"),
            (job, "audit-job-no-zone", "letters", None, "refused"), (job, "audit-job-permitted", "letters", "authority-dc", "admitted")):
        try:
            with redirect_stdout(io.StringIO()):
                K.apply(make(name, namespace, zone))
            got = "admitted"
            with redirect_stdout(io.StringIO()):
                K.delete(make.__name__, name, namespace)
        except M.ApplyError as e:
            got = "refused"
            lines.append(f"    {str(e)[:150]}")
        lines.append(f"test {name} in {namespace} (zone {zone}): expected {expect}, got {got}")
        ok &= got == expect
    return ok, "\n".join(lines)


# ------------------------------------------------------------------ measured checks
def pod_autoscaling(K, policies):
    """The ScaledObject named letters, replayed against the recorded morning."""
    try:
        scaled = K.raw("scaledobject", "letters", "letters")
    except M.ApplyError:
        return False, "no ScaledObject named letters in the namespace letters"
    day = M.load_jsonl("traffic_day.jsonl.gz")
    window = dict(start_s=6 * 3600, end_s=12 * 3600, cold_start_s=45.0)
    rows = []
    for name, kw in (("fixed pool of 2", {}), ("your ScaledObject", {"autoscaler": S.autoscaler_from(scaled)})):
        s = S.simulate(day, replicas=2, **window, **kw).summary()
        rows.append({"policy": name, "minutes over objective": s["minutes_over_objective"], "replica-hours": s["replica_hours"], "requests within objective": M.pct(s["good_share"])})
    text = listing(M.table, rows) + f"\n\nobjective: time to first token within {OBJECTIVE_S} s; 360 minutes replayed; cold start 45 s"
    return rows[1]["minutes over objective"] <= 10 and rows[1]["replica-hours"] < 36, text


def cluster_autoscaling(K, policies):
    """policies.expander against the day's demand by accelerator type."""
    demand, groups = M.load_jsonl("node_demand_day.jsonl"), M.load_json("node_groups.json")["groups"]
    fleet = {"l48-x4": 3, "s24-x2": 3}
    rows = [{"fleet": "fixed, sized for the peak", **N.headline(N.simulate(demand, groups, fixed=fleet))}]
    mine = N.simulate(demand, groups, expander=policies.expander, scale_down_delay_min=getattr(policies, "SCALE_DOWN_DELAY_MIN", 10))
    rows.append({"fleet": "autoscaled with policies.expander", **N.headline(mine)})
    return mine["nodes_of_the_wrong_type"] == 0 and mine["pending_device_minutes"] < 100, listing(M.table, rows)


def advanced_inference_ingress(K, policies):
    """policies.picker against round robin on the mixed hour, six replicas."""
    trace = M.load_jsonl("trace_mixed.jsonl.gz")
    rows = []
    for name, picker in (("round robin", S.round_robin()), ("policies.picker", policies.picker)):
        r = S.simulate(trace, replicas=6, picker=picker)
        s = r.summary()
        rows.append({"picker": name, "goodput req/s": s["goodput_per_s"], "within objective": M.pct(s["good_share"]), "TTFT p95 s": s["ttft_p95_s"],
                     "Jain's index over tenants": S.jain_index([v["good_share"] for v in r.summary(by="tenant").values()])})
    gain = rows[1]["goodput req/s"] / rows[0]["goodput req/s"] - 1
    return gain > 0.05, listing(M.table, rows) + f"\n\ngoodput gain over round robin: {M.pct(gain)}"


def accelerator_metrics(K, policies):
    """Yours: checks.accelerator_metrics in the work folder."""
    return policies.checks.accelerator_metrics(K)


def ai_service_metrics(K, policies):
    """Yours: checks.ai_service_metrics in the work folder."""
    return policies.checks.ai_service_metrics(K)


CHECKS = [
    ("gpu_sharing", "SHOULD", gpu_sharing), ("secure_accelerator_access", "MUST", secure_accelerator_access),
    ("gang_scheduling", "MUST", gang_scheduling), ("cluster_autoscaling", "MUST", cluster_autoscaling),
    ("pod_autoscaling", "MUST", pod_autoscaling), ("accelerator_metrics", "MUST", accelerator_metrics),
    ("ai_service_metrics", "MUST", ai_service_metrics), ("ai_inference", "MUST", ai_inference),
    ("advanced_inference_ingress", "SHOULD", advanced_inference_ingress), ("robust_controller", "MUST", robust_controller),
    ("restricted_placement", "COURSE", restricted_placement),
]


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--work", default=str(Path(__file__).resolve().parent), help="the folder with manifests/, policies.py and conformance.yaml")
    parser.add_argument("--only", help="run one check by id")
    args = parser.parse_args()
    work = Path(args.work).resolve()
    results = work / "results"
    results.mkdir(exist_ok=True)
    stamp = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    rows = []
    for check_id, level, fn in CHECKS:
        if args.only and args.only != check_id:
            continue
        K, policies, applied = load_work(work)          # every check starts from the same cluster
        try:
            passed, text = fn(K, policies)
            status = "pass" if passed else "FAIL"
        except NotImplementedError as e:
            status, text = "not written", str(e)
        (results / f"{check_id}.txt").write_text(f"check: {check_id} ({level})\nrun: {stamp}\nresult: {status}\n\n{text}\n", encoding="utf-8", newline="\n")
        rows.append({"requirement": check_id, "level": level, "result": status, "evidence": f"results/{check_id}.txt"})
    (results / "applied.txt").write_text(f"run: {stamp}\n\n{applied}\n", encoding="utf-8", newline="\n")
    M.table(rows)
    failed = [r for r in rows if r["result"] != "pass"]
    print(f"\n{len(rows) - len(failed)} of {len(rows)} checks pass. Evidence written to {results}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
