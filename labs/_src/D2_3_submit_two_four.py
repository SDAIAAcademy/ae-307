# %% [markdown]
# # Lab 2.3 · Two jobs that block each other
#
# Day 2 · Session 3 (Gang and topology-aware placement) · 25 min.
#
# A distributed training job with four workers does nothing until all four run. You submit two
# such jobs to six free devices, watch each take three and wait for ever, and then admit them
# through a queue: all four workers or none. Last, you place a job by rack and read why a
# required topology can make it wait.
#
# AI policy: an assistant may explain a manifest or an error; it does not write the configuration.
#
# **Tasks**
# - [ ] Submit two four-worker jobs to six free devices and read the deadlock · 5 min
# - [ ] Write a cluster queue and a local queue for the imaging team · 6 min
# - [ ] Resubmit through the queue: four workers or none · 6 min
# - [ ] Finish the first job and see the second start · 3 min
# - [ ] Require one rack for a four-worker job and read why it waits · 5 min
# - [ ] ✱ Stretch · A quota larger than the cluster: what admission cannot see

# %%
import os, sys, subprocess
from pathlib import Path

IN_COLAB = "google.colab" in sys.modules
if IN_COLAB:
    REPO_URL = "https://github.com/SDAIAAcademy/ae-307.git"
    if not Path("/content/ae-307").exists():
        subprocess.run(["git", "clone", "-q", REPO_URL, "/content/ae-307"], check=True)
    os.chdir("/content/ae-307/labs")
else:
    while not Path("_tools").exists() and Path.cwd() != Path.cwd().parent:
        os.chdir("..")  # solutions/ notebooks run from labs/
sys.path.insert(0, os.getcwd())

import copy
import yaml
import labcluster as M

def worker_job(name: str, workers: int = 4) -> dict:
    """A distributed training job: `workers` pods, one device each. It trains only when all run."""
    return yaml.safe_load(f"""
apiVersion: batch/v1
kind: Job
metadata:
  name: {name}
  namespace: imaging-train
spec:
  parallelism: {workers}
  completions: {workers}
  template:
    metadata:
      labels: {{job-name: {name}}}
    spec:
      restartPolicy: Never
      containers:
      - name: worker
        image: registry.platform.example/imaging/trainer:3.2
        resources:
          requests: {{cpu: "2", memory: 8Gi}}
          limits: {{sim.platform.example/gpu: 1}}
""")

# %% [markdown]
# ## 1 · Two jobs, six devices
#
# The supplied state has two rack nodes of four devices. The letter assistant holds two devices of rack B, so
# six are free. Two four-worker jobs are submitted in the same minute.

# %%
K = M.Cluster.load("2.3")
K.get("devices")
print()
K.apply([worker_job("segment-a"), worker_job("segment-b")])
print()
jobs = K.get("jobs", ns="imaging-train")
assert [j["workers"] for j in jobs] == ["3/4", "3/4"] and all(j["state"] == "Stuck" for j in jobs)
print("\nSix devices held, eight asked, no worker training. Neither job will ever get its fourth worker.")

# %% [markdown]
# **Look at** the pods of both jobs (`K.get("pods", ns="imaging-train")`). The scheduler placed
# pods one at a time as they came, as it should. It has no idea that four of them are one job.

# %% [markdown]
# ## 2 · A queue for the imaging team
#
# ✏️ **Exercise** · Return three manifests separated by `---` (API `kueue.x-k8s.io/v1beta2`):
# a `ResourceFlavor` named `default`; a `ClusterQueue` named `imaging` with `namespaceSelector: {}`
# and a `nominalQuota` of 6 for `sim.platform.example/gpu` in the flavour `default`; and a
# `LocalQueue` named `imaging` in the namespace `imaging-train` whose `clusterQueue` is `imaging`.

# %%
def imaging_queue() -> str:
    # BEGIN SOLUTION
    return """
apiVersion: kueue.x-k8s.io/v1beta2
kind: ResourceFlavor
metadata:
  name: default
---
apiVersion: kueue.x-k8s.io/v1beta2
kind: ClusterQueue
metadata:
  name: imaging
spec:
  namespaceSelector: {}
  resourceGroups:
  - coveredResources: ["sim.platform.example/gpu"]
    flavors:
    - name: default
      resources:
      - name: sim.platform.example/gpu
        nominalQuota: 6
---
apiVersion: kueue.x-k8s.io/v1beta2
kind: LocalQueue
metadata:
  name: imaging
  namespace: imaging-train
spec:
  clusterQueue: imaging
"""
    # END SOLUTION

# %%
queue_manifests = M.attempt("d2_3_queue", imaging_queue)
K.delete("job", "segment-a", "imaging-train")
K.delete("job", "segment-b", "imaging-train")
K.apply(queue_manifests)
assert K.get("clusterqueues", show=False) and K.get("localqueues", ns="imaging-train", show=False)
print("✅ the queue exists; both stuck jobs are deleted and the six devices are free again")

# %% [markdown]
# ## 3 · Four workers or none
#
# A job enters the queue through one label: `kueue.x-k8s.io/queue-name`. The queueing controller
# keeps a labelled job suspended, with no pods, until its whole request fits.
#
# ✏️ **Exercise** · Return a copy of `job` with the label `kueue.x-k8s.io/queue-name: imaging`
# in its `metadata.labels`.

# %%
def queued(job: dict) -> dict:
    job = copy.deepcopy(job)
    # BEGIN SOLUTION
    job["metadata"].setdefault("labels", {})["kueue.x-k8s.io/queue-name"] = "imaging"
    # END SOLUTION
    return job

# %%
def _queued_check():
    jobs = [queued(worker_job("segment-a")), queued(worker_job("segment-b"))]
    if "kueue.x-k8s.io/queue-name" not in jobs[0]["metadata"].get("labels", {}):
        raise NotImplementedError
    return jobs

queued_jobs = M.attempt("d2_3_queued", _queued_check)
K.apply(queued_jobs)
print()
jobs = K.get("jobs", ns="imaging-train")
assert [(j["state"], j["workers"]) for j in jobs] == [("Running", "4/4"), ("Suspended", "0/4")], jobs
print("\n✅ segment-a trains with all four workers; segment-b holds nothing and waits for quota")

# %% [markdown]
# ## 4 · The second job's turn

# %%
K.finish_job("segment-a", "imaging-train")
jobs = K.get("jobs", ns="imaging-train")
print()
K.events(6)
assert [(j["state"], j["workers"]) for j in jobs] == [("Complete", "0/4"), ("Running", "4/4")]
print("\n✅ both jobs trained, one after the other. Before, neither did.")

# %% [markdown]
# ## 5 · One rack, or two
#
# Workers of one job exchange gradients all the time; across racks the link is slower. A new
# state: three devices free in each rack. A queued job may ask for one rack with the annotation
# `kueue.x-k8s.io/podset-required-topology` on its pod template; the value is the node label
# that defines the level, here `platform.example/rack`.
#
# ✏️ **Exercise** · Return a copy of `job` whose pod template carries that annotation.

# %%
def in_one_rack(job: dict) -> dict:
    job = copy.deepcopy(job)
    # BEGIN SOLUTION
    job["spec"]["template"]["metadata"].setdefault("annotations", {})["kueue.x-k8s.io/podset-required-topology"] = "platform.example/rack"
    # END SOLUTION
    return job

# %%
K2 = M.Cluster.load("2.3-topology")
K2.apply(queue_manifests)
def renamed(job: dict, name: str) -> dict:
    job = copy.deepcopy(job)
    job["metadata"]["name"] = name
    job["spec"]["template"]["metadata"]["labels"] = {"job-name": name}
    return job

K2.apply(renamed(queued_jobs[0], "anywhere"))
spread = K2.get("jobs", ns="imaging-train")[0]
K2.finish_job("anywhere", "imaging-train")

def _rack_check():
    job = in_one_rack(renamed(queued_jobs[0], "one-rack"))
    if not job["spec"]["template"]["metadata"].get("annotations"):
        raise NotImplementedError
    return job

K2.apply(M.attempt("d2_3_one_rack", _rack_check))
print()
strict = [j for j in K2.get("jobs", ns="imaging-train") if j["name"] == "one-rack"][0]
assert spread["state"] == "Running" and spread["racks"] == "rack-a,rack-b"
assert strict["state"] == "Suspended" and "no domain has 4 free devices" in strict["message"]
print("\nWithout the annotation the job ran at once, spread over two racks.")
print("With it the job waits: no rack has four free devices, though six are free in total.")

# %% [markdown]
# **Look at** the choice. Required: wait until the letter assistant frees a device in one rack. Preferred
# (`podset-preferred-topology`): start now across racks and train more slowly. Which is right
# depends on how long the wait is and how much the slower link costs this job; the platform
# offers both and the team that owns the job chooses.

# %% [markdown]
# ## ✱ Stretch
#
# Back in the first state (`M.Cluster.load("2.3")`), give the queue a `nominalQuota` of 8 and
# submit both jobs through it. The quota says eight; the cluster has six free. What does
# admission do, and what do you see in `K.get("jobs")`? Which setting of a queueing controller
# exists for exactly this (session slides: waiting for pods to be ready)?

# %% [markdown]
# ## Check yourself
#
# 1. In step 1, which component should have refused to start the second job?
# <details><summary>Answer</summary>None of the components that were running: the scheduler places pods, and each pod it placed fitted. Something has to decide about whole jobs before pods exist. That is admission.</details>
#
# 2. Is all-or-nothing the same as a quota?
# <details><summary>Answer</summary>No. The quota says how much a team may hold; all-or-nothing says a job is admitted whole. Admission by quota gives all-or-nothing only while the quota does not exceed what the cluster can really place.</details>
#
# 3. Why is the topology a property of the job and not of the queue?
# <details><summary>Answer</summary>Because the cost of a slow link depends on the job: four workers that talk every step care, four independent trials do not.</details>
#
# ## Carry forward
#
# The two job tables of steps 1 and 3 are the evidence for the gang scheduling requirement of
# the conformance checklist: before, partly placed; after, all or none.
