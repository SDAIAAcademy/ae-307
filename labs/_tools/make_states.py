"""Writes the supplied cluster states of the labs (labs/data/states/*.yaml) and the registry.

    uv run python _tools/make_states.py

Each state is a multi-document YAML file of ordinary manifests: the lab cluster loads it the way
`kubectl apply -f` would. Deterministic: the same bytes on every run."""

from __future__ import annotations

import hashlib
from pathlib import Path

import yaml

OUT = Path(__file__).resolve().parents[1] / "data"
DRIVER = "gpu.sim.mihwar.example"
PLUGIN = "sim.mihwar.example/gpu"
ZONE = "mihwar.example/hosting-zone"
RACK = "mihwar.example/rack"
CLASSIFICATION = "mihwar.example/data-classification"


def ns(name, tenant, classification="restricted"):
    return {"apiVersion": "v1", "kind": "Namespace", "metadata": {"name": name, "labels": {"mihwar.example/tenant": tenant, CLASSIFICATION: classification}}}


def node(name, plugin=0, labels=None, cpu="32", memory="128Gi"):
    alloc = {"cpu": cpu, "memory": memory}
    if plugin:
        alloc[PLUGIN] = plugin
    return {"apiVersion": "v1", "kind": "Node", "metadata": {"name": name, "labels": {"kubernetes.io/hostname": name, **(labels or {})}}, "status": {"allocatable": alloc}}


def device(name, model):
    return {"name": name, "attributes": {"model": {"string": model}, "index": {"int": int(name.split("-")[1])}}, "capacity": {"memory": {"value": "24Gi" if model == "S24" else "48Gi"}}}


def slice_(node_name, devices):
    return {"apiVersion": "resource.k8s.io/v1", "kind": "ResourceSlice", "metadata": {"name": f"{node_name}-{DRIVER}"},
            "spec": {"driver": DRIVER, "nodeName": node_name, "pool": {"name": node_name, "generation": 1, "resourceSliceCount": 1}, "devices": devices}}


EIGHT = [device("gpu-0", "S24"), device("gpu-1", "S24")] + [device(f"gpu-{i}", "L48") for i in range(2, 7)] + [device("gpu-7", "S24")]
DEVICE_CLASS = {"apiVersion": "resource.k8s.io/v1", "kind": "DeviceClass", "metadata": {"name": "accelerator.mihwar.example"},
                "spec": {"selectors": [{"cel": {"expression": f'device.driver == "{DRIVER}"'}}]}}
TENANTS = [ns("khitab", "khitab"), ns("imaging-train", "imaging"), ns("fihris", "records")]


def engine_pod_template(labels, memory_gi, claims=None, lazy=True, node_selector=None):
    ann = {"sim.mihwar.example/device-memory": f"{memory_gi}Gi"}
    if lazy:
        ann["sim.mihwar.example/device-memory-lazy"] = "true"
    spec = {"containers": [{"name": "engine", "image": "registry.mihwar.example/runtimes/sim-engine:1.4", "resources": {"requests": {"cpu": "2", "memory": "8Gi"}, "limits": {"memory": "8Gi"}}}]}
    if claims:
        spec["resourceClaims"] = claims
    if node_selector:
        spec["nodeSelector"] = node_selector
    return {"metadata": {"labels": labels, "annotations": ann}, "spec": spec}


def worker_job(name, namespace, workers, queue=None, annotations=None):
    meta = {"name": name, "namespace": namespace}
    if queue:
        meta["labels"] = {"kueue.x-k8s.io/queue-name": queue}
    return {"apiVersion": "batch/v1", "kind": "Job", "metadata": meta,
            "spec": {"parallelism": workers, "completions": workers,
                     "template": {"metadata": {"labels": {"job-name": name}, "annotations": dict(annotations or {})},
                                  "spec": {"restartPolicy": "Never", "containers": [{"name": "worker", "image": "registry.mihwar.example/imaging/trainer:3.2",
                                                                                        "resources": {"requests": {"cpu": "2", "memory": "8Gi"}, "limits": {PLUGIN: 1}}}]}}}}


def holder(name, namespace, n, node_name):
    """A deployment that already holds n devices of one node (Khitab's serving replicas)."""
    tpl = engine_pod_template({"app": name}, 20, lazy=False, node_selector={"kubernetes.io/hostname": node_name})
    tpl["spec"]["containers"][0]["resources"]["limits"][PLUGIN] = 1
    return {"apiVersion": "apps/v1", "kind": "Deployment", "metadata": {"name": name, "namespace": namespace},
            "spec": {"replicas": n, "selector": {"matchLabels": {"app": name}}, "template": tpl}}


def racks(free_a, free_b):
    """Two rack nodes of four L48 devices each, with Khitab holding the rest."""
    docs = [ns("khitab", "khitab"), ns("imaging-train", "imaging"),
            node("rack-a-node", plugin=4, labels={RACK: "rack-a"}), node("rack-b-node", plugin=4, labels={RACK: "rack-b"}),
            slice_("rack-a-node", [device(f"gpu-{i}", "L48") for i in range(0, 4)]), slice_("rack-b-node", [device(f"gpu-{i}", "L48") for i in range(4, 8)])]
    if 4 - free_a:
        docs.append(holder("khitab-a", "khitab", 4 - free_a, "rack-a-node"))
    if 4 - free_b:
        docs.append(holder("khitab-b", "khitab", 4 - free_b, "rack-b-node"))
    return docs


STATES = {
    # Day 1
    "1.1": TENANTS + [node("mihwar-lab-0", plugin=8), slice_("mihwar-lab-0", EIGHT)],
    "1.2": TENANTS + [node("mihwar-lab-0"), slice_("mihwar-lab-0", EIGHT)],
    "1.3": TENANTS + [node("mihwar-lab-0"), slice_("mihwar-lab-0", EIGHT), DEVICE_CLASS],
    # Day 2
    "2.3": racks(4, 2),
    "2.3-topology": racks(3, 3),
    "2.4": [ns("khitab", "khitab"), ns("imaging-public", "imaging", "public"),
            node("gc-node-1", plugin=4, labels={"mihwar.example/site": "global-region-1"}),
            node("sov-node-1", plugin=4, labels={"mihwar.example/site": "kingdom-provider-1"}),
            node("dc-node-1", plugin=4, labels={"mihwar.example/site": "riyadh-dc"}),
            slice_("gc-node-1", [device(f"gpu-{i}", "L48") for i in range(0, 4)]),
            slice_("sov-node-1", [device(f"gpu-{i}", "L48") for i in range(4, 8)]),
            slice_("dc-node-1", [device(f"gpu-{i}", "L48") for i in range(8, 12)]),
            {"apiVersion": "admissionregistration.k8s.io/v1", "kind": "ValidatingAdmissionPolicyBinding", "metadata": {"name": "restricted-placement"},
             "spec": {"policyName": "restricted-placement", "validationActions": ["Audit"],
                      "matchResources": {"namespaceSelector": {"matchLabels": {CLASSIFICATION: "restricted"}}}}}],
    # Day 3
    "3.1": [ns("khitab", "khitab"), node("mihwar-lab-0"), slice_("mihwar-lab-0", EIGHT), DEVICE_CLASS,
            {"apiVersion": "resource.k8s.io/v1", "kind": "ResourceClaimTemplate", "metadata": {"name": "large-accelerator", "namespace": "khitab"},
             "spec": {"spec": {"devices": {"requests": [{"name": "accelerator", "exactly": {"deviceClassName": "accelerator.mihwar.example",
                      "selectors": [{"cel": {"expression": f'device.capacity["{DRIVER}"].memory.compareTo(quantity("40Gi")) >= 0'}}]}}]}}}}],
    # Capstone: a provided cluster with gaps to find (see labs/capstone/README.md)
    "capstone": [ns("khitab", "khitab"), ns("imaging-train", "imaging"), ns("imaging-public", "imaging", "public"),
                 node("gc-node-1", plugin=4, labels={"mihwar.example/site": "global-region-1", ZONE: "global-cloud"}),
                 node("dc-node-1", plugin=4, labels={"mihwar.example/site": "riyadh-dc", RACK: "rack-a"}),
                 node("dc-node-2", plugin=4, labels={"mihwar.example/site": "riyadh-dc", ZONE: "authority-dc", RACK: "rack-b"}),
                 slice_("gc-node-1", [device(f"gpu-{i}", "L48") for i in range(0, 4)]),
                 slice_("dc-node-1", [device(f"gpu-{i}", "L48") for i in range(4, 8)]),
                 slice_("dc-node-2", [device(f"gpu-{i}", "L48") for i in range(8, 10)] + [device(f"gpu-{i}", "S24") for i in range(10, 12)]),
                 DEVICE_CLASS,
                 {"apiVersion": "resource.k8s.io/v1", "kind": "ResourceClaimTemplate", "metadata": {"name": "large-accelerator", "namespace": "khitab"},
                  "spec": {"spec": {"devices": {"requests": [{"name": "accelerator", "exactly": {"deviceClassName": "accelerator.mihwar.example",
                           "selectors": [{"cel": {"expression": f'device.capacity["{DRIVER}"].memory.compareTo(quantity("40Gi")) >= 0'}}]}}]}}}},
                 {"apiVersion": "serving.kserve.io/v1beta1", "kind": "InferenceService", "metadata": {"name": "khitab", "namespace": "khitab"},
                  "spec": {"predictor": {"minReplicas": 2, "resourceClaims": [{"name": "accelerator", "resourceClaimTemplateName": "large-accelerator"}],
                           "model": {"modelFormat": {"name": "huggingface"}, "storageUri": "oci://registry.mihwar.example/models/khitab-s:latest",
                                     "resources": {"requests": {"cpu": "4", "memory": "24Gi"}, "claims": [{"name": "accelerator"}]}}}}}],
}

def _digest(text):
    return "sha256:" + hashlib.sha256(text.encode()).hexdigest()


D12, DNIGHTLY, D11 = _digest("khitab-s 1.2"), _digest("khitab-s nightly"), _digest("khitab-s 1.1")
REGISTRY = {
    "pull_megabytes_per_second": 120,
    "repositories": {
        "registry.mihwar.example/models/khitab-s": {
            "tags": {"1.2": D12, "latest": DNIGHTLY},
            "manifests": {
                D12: {"size_gb": 15.2, "signed": True, "evaluated": True, "note": "release 1.2, evaluated on the Arabic and English letter sets"},
                DNIGHTLY: {"size_gb": 15.4, "signed": False, "evaluated": False, "note": "nightly build, not evaluated"},
                D11: {"size_gb": 15.2, "signed": True, "evaluated": True, "note": "release 1.1"},
            },
        },
    },
}


def cluster_queue(name, quota):
    return {"apiVersion": "kueue.x-k8s.io/v1beta2", "kind": "ClusterQueue", "metadata": {"name": name},
            "spec": {"namespaceSelector": {}, "resourceGroups": [{"coveredResources": [PLUGIN], "flavors": [{"name": "default", "resources": [{"name": PLUGIN, "nominalQuota": quota}]}]}]}}


def local_queue(namespace, cluster_queue_name):
    return {"apiVersion": "kueue.x-k8s.io/v1beta2", "kind": "LocalQueue", "metadata": {"name": "team", "namespace": namespace}, "spec": {"clusterQueue": cluster_queue_name}}


FLAVOR = {"apiVersion": "kueue.x-k8s.io/v1beta2", "kind": "ResourceFlavor", "metadata": {"name": "default"}}
LOCAL_QUEUES = [FLAVOR, local_queue("imaging-train", "imaging"), local_queue("khitab-dev", "khitab-dev"), local_queue("fihris", "records")]
QUEUE_FILES = {
    # the part of lab 2.1 that is supplied: the flavour and one local queue per team namespace
    "queues_local.yaml": LOCAL_QUEUES,
    # the starting point of lab 2.2: lab 2.1 finished (quotas 3, 1 and 2, no cohort)
    "queues_three_teams.yaml": [cluster_queue("imaging", 3), cluster_queue("khitab-dev", 1), cluster_queue("records", 2)] + LOCAL_QUEUES,
}


def main():
    for name, docs in QUEUE_FILES.items():
        (OUT / name).write_text("# Written by labs/_tools/make_states.py.\n" + yaml.safe_dump_all(docs, sort_keys=False, width=160), encoding="utf-8", newline="\n")

    (OUT / "states").mkdir(parents=True, exist_ok=True)
    for name, docs in STATES.items():
        text = "# Supplied state " + name + " of the Mihwar lab cluster. Written by labs/_tools/make_states.py.\n"
        text += yaml.safe_dump_all(docs, sort_keys=False, allow_unicode=True, width=160)
        (OUT / "states" / f"{name}.yaml").write_text(text, encoding="utf-8", newline="\n")
    (OUT / "registry.yaml").write_text("# The emulated artefact registry. Written by labs/_tools/make_states.py.\n" + yaml.safe_dump(REGISTRY, sort_keys=False, width=160), encoding="utf-8", newline="\n")
    print("wrote", ", ".join(sorted(STATES)), "and registry.yaml")


if __name__ == "__main__":
    main()
