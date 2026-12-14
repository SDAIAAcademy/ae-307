# %% [markdown]
# # Lab 1.3 · Share a device, then lose one
#
# Day 1 · Session 3 (Sharing and isolating devices) · 25 min.
#
# Two letter-assistant replicas of 14 GiB each fit one 48 GiB device. You share the device through one
# claim, find out what sharing does not protect, and then handle a fault: the driver reports a
# failing device, you taint it, and the pods move. The run you save at the end is the evidence
# of outcome 1: allocation, sharing, and the eviction of a pod from a tainted device.
#
# AI policy: an assistant may explain a manifest or an error; it does not write the configuration.
#
# **Tasks**
# - [ ] Share one device between two letter-assistant pods through one claim · 7 min
# - [ ] Scale to four replicas and see which pod pays · 5 min
# - [ ] Let the driver report a fault and see what does not happen · 4 min
# - [ ] Taint the device with a rule and watch the pods move · 6 min
# - [ ] Collect the test run as evidence · 3 min
# - [ ] ✱ Stretch · A debug pod that tolerates the taint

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

import yaml
import labcluster as M

K = M.Cluster.load("1.3")   # the node, eight devices, the device class accelerator.platform.example

# %% [markdown]
# ## 1 · One claim, two pods
#
# A claim written by hand exists once. Every pod that names it in `resourceClaimName` gets the
# same device.
#
# ✏️ **Exercise** · Return the manifest of a `ResourceClaim` named `letters-shared` in the
# namespace `letters`: one request named `accelerator`, class `accelerator.platform.example`, with
# the 40Gi memory selector of lab 1.2.

# %%
def shared_claim() -> str:
    # BEGIN SOLUTION
    return """
apiVersion: resource.k8s.io/v1
kind: ResourceClaim
metadata:
  name: letters-shared
  namespace: letters
spec:
  devices:
    requests:
    - name: accelerator
      exactly:
        deviceClassName: accelerator.platform.example
        selectors:
        - cel:
            expression: device.capacity["gpu.sim.platform.example"].memory.compareTo(quantity("40Gi")) >= 0
"""
    # END SOLUTION

# %%
letters = """
apiVersion: apps/v1
kind: Deployment
metadata:
  name: letters
  namespace: letters
spec:
  replicas: 2
  selector:
    matchLabels: {app: letters}
  template:
    metadata:
      labels: {app: letters}
      annotations:
        sim.platform.example/device-memory: 14Gi          # weights and cache of one replica
        sim.platform.example/device-memory-lazy: "true"   # the cache is taken when requests arrive
    spec:
      resourceClaims:
      - name: accelerator
        resourceClaimName: letters-shared
      containers:
      - name: engine
        image: registry.platform.example/runtimes/sim-engine:1.4
        resources:
          requests: {cpu: "2", memory: 8Gi}
          claims:
          - name: accelerator
"""
K.apply(M.attempt("d1_3_shared_claim", shared_claim))
K.apply(letters)
pods = K.get("pods", ns="letters")
print()
K.get("resourceclaims", ns="letters")
assert len(pods) == 2 and {p["devices"] for p in pods} == {"gpu-2"} and all(p["status"] == "Running" for p in pods)
print("\n✅ two pods, one claim, one device: gpu-2 holds 28 GiB of its 48")

# %% [markdown]
# ## 2 · Four replicas on one device
#
# The patient communications team wants four replicas before the morning peak. The claim allows it:
# nothing in a shared claim counts memory. Scale and read the pods.

# %%
def scale(K, replicas):
    d = K.raw("deployment", "letters", "letters")
    d["spec"]["replicas"] = replicas
    K.apply(d)

scale(K, 4)
pods = K.get("pods", ns="letters")
crashed = [p for p in pods if p["status"] != "Running"]
assert len(crashed) == 1 and "out of memory" in crashed[0]["message"]
print(f"\n4 x 14 GiB = 56 GiB asked of a 48 GiB device. The pod that failed, {crashed[0]['name']}, is one of the first two:")
print("it was serving, it asked for its cache last, and its neighbours had taken the memory.")

# %% [markdown]
# **Look at** which pod failed. Sharing by one claim, like time-slicing, isolates nothing:
# no memory limit per pod, no protection from a neighbour. Three replicas fit; put it back.

# %%
scale(K, 3)
assert all(p["status"] == "Running" for p in K.get("pods", ns="letters"))

# %% [markdown]
# ## 3 · The driver reports a fault
#
# The driver sees uncorrectable memory errors on `gpu-2` and publishes a taint on the device.
# Its effect is `None`: a report for people and controllers.

# %%
K.driver.report_fault("gpu-2", "uncorrectable-memory-errors")
K.get("devices")
still_there = [p for p in K.get("pods", ns="letters", show=False) if p["devices"] == "gpu-2"]
assert len(still_there) == 3
print(f"\n{len(still_there)} pods still serve patient letters from a device with memory errors. A report evicts nobody.")

# %% [markdown]
# ## 4 · A taint that acts
#
# ✏️ **Exercise** · Return the manifest of a `DeviceTaintRule` named `evict-gpu-2` (API
# `resource.k8s.io/v1`). Its `deviceSelector` names the driver `gpu.sim.platform.example`, the pool
# `platform-lab-0` and the device `gpu-2`; its `taint` has the key `platform.example/faulty`, the
# value `memory-errors` and the effect that evicts running pods.

# %%
def taint_rule() -> str:
    # BEGIN SOLUTION
    return """
apiVersion: resource.k8s.io/v1
kind: DeviceTaintRule
metadata:
  name: evict-gpu-2
spec:
  deviceSelector:
    driver: gpu.sim.platform.example
    pool: platform-lab-0
    device: gpu-2
  taint:
    key: platform.example/faulty
    value: memory-errors
    effect: NoExecute
"""
    # END SOLUTION

# %%
before = {p["name"] for p in K.get("pods", ns="letters", show=False)}
K.apply(M.attempt("d1_3_taint_rule", taint_rule))
pods = K.get("pods", ns="letters")
print()
K.get("devicetaintrules")
after = {p["name"] for p in pods}
assert not (before & after), "the pods on gpu-2 were not evicted: check the effect and the selector"
assert {p["devices"] for p in pods} == {"gpu-3"} and all(p["status"] == "Running" for p in pods)
print("\n✅ three pods evicted from gpu-2, three new pods on gpu-3; the claim was released and allocated again")

# %% [markdown]
# ## 5 · The evidence
#
# The events of this run are the test evidence for accelerator allocation, sharing and eviction.
# In the capstone you commit such a run, with timestamps, beside the manifests.

# %%
evidence = [e for e in K.events(40, show=False) if e["reason"] in ("Allocated", "DeviceOutOfMemory", "DeviceFault", "DeviceTaintEviction", "Deallocated")]
M.table(evidence)
reasons = [e["reason"] for e in evidence]
assert reasons.count("DeviceTaintEviction") == 3 and "DeviceFault" in reasons and reasons.count("Allocated") == 2
print("\n✅ allocation, sharing, the neighbour's failure, the fault, the eviction and the move: all in the log")

# %% [markdown]
# ## ✱ Stretch
#
# The imaging team wants to open `gpu-2` to read its error counters. Write a claim whose request
# carries `tolerations: [{key: platform.example/faulty, operator: Exists, effect: NoExecute}]`
# under `exactly`, and a pod that uses it. Does it get `gpu-2`? Should a tenant be allowed to
# write that toleration?

# %% [markdown]
# ## Check yourself
#
# 1. Four replicas were accepted and one failed. Which requirement of the conformance checklist does this concern?
# <details><summary>Answer</summary>Two of them: the sharing requirement (a well-defined sharing mechanism) is met; the secure access requirement (isolation between workloads) is not met by this kind of sharing. Sharing between tenants needs partitions or separate devices.</details>
#
# 2. Why did the driver's taint move nobody?
# <details><summary>Answer</summary>Its effect was None. Only NoExecute evicts running pods; NoSchedule keeps new pods away. A driver reports; whether to evict is the platform's decision, taken here with a DeviceTaintRule.</details>
#
# 3. Why did the new pods land on gpu-3 and not again on gpu-2?
# <details><summary>Answer</summary>When its last pod was gone the claim was deallocated. The new pods needed a new allocation, and a device with a NoExecute taint is not offered.</details>
#
# ## Carry forward
#
# Lab 1.4 reads the metrics of a day on which `gpu-3` shows the same kind of fault.
