# %% [markdown]
# # Lab 1.1 · A cluster with simulated accelerators
#
# Day 1 · Session 1 (Why AI workloads strain a cluster) · 25 min.
#
# You are a platform engineer on the shared AI platform of a regional public health authority
# (the case organisation). You bring up the lab cluster with its eight simulated accelerators, deploy
# the letter assistant, which drafts patient letters, on processors only, and then watch a request that counts
# devices land a 30 GiB job on a 24 GiB device.
#
# The cluster is an emulator written for this course: it accepts the manifests a real cluster
# accepts and answers the way `kubectl` does. No model runs: the engine is a stand-in with a
# synthetic latency profile. AI policy for the labs: an assistant may explain a manifest or an
# error to you; it does not write the configuration.
#
# **Tasks**
# - [ ] Bring the cluster up and read its node and its devices · 4 min
# - [ ] Deploy the letter assistant on processors with a probe, requests and limits · 8 min
# - [ ] Replay three letters on processors and on the accelerator profile · 4 min
# - [ ] Request a device by count for a 30 GiB job and read why it fails · 5 min
# - [ ] List the devices that fit and name what a count cannot say · 4 min
# - [ ] ✱ Stretch · Request two devices by count and predict which two the job gets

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

import labcluster as M

# %% [markdown]
# ## 1 · Bring the cluster up
#
# `M.Cluster.load("1.1")` starts the supplied state: one node, `platform-lab-0`, and a driver that
# publishes eight simulated accelerators. On a laptop with a container runtime the same state is
# a `kind` cluster with simulated devices (see `cluster/README.md`); here it is the emulator.

# %%
K = M.Cluster.load("1.1")
K.get("nodes")
print()
devices = K.get("devices")

# %% [markdown]
# **Look at** the node line and the device table. The node says `sim.platform.example/gpu 8`: a
# count. The device table says more: three devices have 24 GiB, five have 48 GiB.

# %% [markdown]
# ## 2 · Deploy the letter assistant on processors
#
# ✏️ **Exercise** · Return the manifest of a Deployment named `letters` in the namespace `letters`:
# one replica, labels `app: letters`, one container `engine` with the image
# `registry.platform.example/runtimes/sim-engine:1.4`, requests of 4 processors and 16Gi of memory,
# a memory limit of 16Gi, and a readiness probe on `/health`, port 8000. No accelerator yet.

# %%
def letters_on_processors() -> str:
    # BEGIN SOLUTION
    return """
apiVersion: apps/v1
kind: Deployment
metadata:
  name: letters
  namespace: letters
spec:
  replicas: 1
  selector:
    matchLabels: {app: letters}
  template:
    metadata:
      labels: {app: letters}
    spec:
      containers:
      - name: engine
        image: registry.platform.example/runtimes/sim-engine:1.4
        resources:
          requests: {cpu: "4", memory: 16Gi}
          limits: {memory: 16Gi}
        readinessProbe:
          httpGet: {path: /health, port: 8000}
"""
    # END SOLUTION

# %%
manifest = M.attempt("d1_1_deployment", letters_on_processors)
K.apply(manifest)
pods = K.get("pods", ns="letters")
engine = K.raw("deployment", "letters", "letters")["spec"]["template"]["spec"]["containers"][0]
assert pods and pods[0]["status"] == "Running", "the pod is not running: read its message"
assert engine["readinessProbe"]["httpGet"]["path"] == "/health", "the readiness probe is missing"
assert engine["resources"]["requests"] == {"cpu": "4", "memory": "16Gi"} and engine["resources"]["limits"] == {"memory": "16Gi"}
assert pods[0]["devices"] == "", "this deployment must not hold an accelerator"
print("✅ The letter assistant runs on processors, with a probe, requests and a memory limit")

# %% [markdown]
# ## 3 · Three letters, two engines
#
# Three requests from the recorded day. Before you run the cell: a letter prompt is about 2,000
# tokens and the answer about 800. How long until the clerk sees the first word on processors?

# %%
profiles = M.serving.profiles()
letters = M.load_jsonl("traffic_day.jsonl.gz")[:3]
rows = []
for letter in letters:
    for name in ("processor", "accelerator"):
        r = M.serving.single_request(profiles[name], letter["prompt_tokens"], letter["output_tokens"])
        rows.append({"engine": name, "prompt tokens": letter["prompt_tokens"], "output tokens": letter["output_tokens"],
                     "first token (s)": r["ttft_s"], "whole letter (s)": r["total_s"]})
M.table(rows)
slow = [r for r in rows if r["engine"] == "processor"]
print(f"\nOn processors the first word takes {min(r['first token (s)'] for r in slow)} to {max(r['first token (s)'] for r in slow)} s; "
      f"the whole letter takes about {sum(r['whole letter (s)'] for r in slow) / 3 / 60:.1f} minutes.")

# %% [markdown]
# **Look at** the two engines. Processors serve the letter; nobody would wait for it. The service
# needs an accelerator, and so does every other tenant of the platform.

# %% [markdown]
# ## 4 · A device by count
#
# The imaging team's fine-tuning job needs 30 GiB of device memory. Its manifest asks the way a
# device plugin lets you ask: `sim.platform.example/gpu: 1`. Apply it and read what happens.

# %%
finetune = """
apiVersion: batch/v1
kind: Job
metadata:
  name: finetune-segmenter
  namespace: imaging-train
spec:
  parallelism: 1
  template:
    metadata:
      annotations:
        sim.platform.example/device-memory: 30Gi      # what the job will really use
    spec:
      restartPolicy: Never
      containers:
      - name: trainer
        image: registry.platform.example/imaging/trainer:3.2
        resources:
          requests: {cpu: "4", memory: 24Gi}
          limits: {sim.platform.example/gpu: 1}
"""
K.apply(finetune)
job_pods = K.get("pods", ns="imaging-train")
print()
K.events(4)
assert job_pods[0]["status"] == "CrashLoopBackOff" and job_pods[0]["devices"] == "gpu-0"

# %% [markdown]
# **Look at** the events. The scheduler did its job: the pod asked for one device and got one,
# `gpu-0`. The count was satisfied. The job still cannot run.

# %% [markdown]
# ## 5 · What the count cannot say
#
# ✏️ **Exercise** · Return the names of the devices that could hold a job of `need_gi` GiB, from
# the rows of `K.get("devices")` (each row has `device` and `memory`, such as `"48Gi"`).

# %%
def devices_that_fit(device_rows, need_gi: float) -> list:
    # BEGIN SOLUTION
    return [d["device"] for d in device_rows if M.parse_quantity(d["memory"]) >= need_gi * 2**30]
    # END SOLUTION

# %%
fit = M.attempt("d1_1_fit", devices_that_fit, K.get("devices", show=False), 30)
print("devices that can hold 30 GiB:", fit)
assert fit == ["gpu-2", "gpu-3", "gpu-4", "gpu-5", "gpu-6"], fit
print("✅ five devices fit; the count gave the job one of the three that do not")
print("\nA count cannot say: how much memory, which model, which device is healthy, or 'the same device as that pod'.")

# %% [markdown]
# ## ✱ Stretch
#
# Change the job to ask for `sim.platform.example/gpu: 2` and 20 GiB of device memory on each.
# Predict which two devices it gets before you apply it. What would a job that needs two devices
# of the same model have to do on a cluster that only counts?

# %% [markdown]
# ## Check yourself
#
# 1. The pod was scheduled and still failed. Which component was wrong?
# <details><summary>Answer</summary>None of them. The request was too poor to express the need: a count of one is satisfied by any device. The fix is a richer request, which is session 2.</details>
#
# 2. Why not label the node `memory=48Gi` and use a node selector?
# <details><summary>Answer</summary>The node holds both kinds of device. A node label describes the node, not one device on it; on mixed nodes it cannot choose.</details>
#
# 3. The letter assistant ran on processors. Why is that not the plan?
# <details><summary>Answer</summary>The first word took over ten seconds and the letter about two and a half minutes. The objective you will work with from day 3 is a first token within 2 seconds.</details>
#
# ## Carry forward
#
# Nothing is saved. Lab 1.2 starts from its own supplied state and asks for the device properly:
# by a claim with a selector on device memory.
