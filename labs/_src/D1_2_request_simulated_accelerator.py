# %% [markdown]
# # Lab 1.2 · A device through a resource claim
#
# Day 1 · Session 2 (Requesting devices through resource claims) · 25 min.
#
# The imaging team's 30 GiB job landed on a 24 GiB device because it could only count. You now
# ask for the device by what it is: a device class for the driver, a claim template with a
# selector on device memory, and a job that references the claim. Then you read the allocation
# back from the claim's status.
#
# AI policy: an assistant may explain a manifest or an error; it does not write the configuration.
#
# **Tasks**
# - [ ] Read what the driver publishes: attributes and capacity · 4 min
# - [ ] Write a device class for the driver · 4 min
# - [ ] Repair a claim template from an old guide and select on memory · 7 min
# - [ ] Run the job with the claim and read back the allocation · 6 min
# - [ ] Ask for six large devices and read the pending message · 4 min
# - [ ] ✱ Stretch · One claim, two devices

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

# %% [markdown]
# ## 1 · What the driver publishes
#
# With dynamic resource allocation the driver describes every device in a `ResourceSlice`: a
# name, attributes and capacity. This is the text a selector can use.

# %%
K = M.Cluster.load("1.2")
slice_ = K.raw("resourceslice", "platform-lab-0-gpu.sim.platform.example")
print("driver:", slice_["spec"]["driver"], "· pool:", slice_["spec"]["pool"]["name"])
for d in slice_["spec"]["devices"][:3]:
    print(yaml.safe_dump(d, sort_keys=False).rstrip(), "\n")

# %% [markdown]
# **Look at** one device: `attributes.model`, `attributes.index`, `capacity.memory`. In a selector
# they are read as `device.attributes["gpu.sim.platform.example"].model` and
# `device.capacity["gpu.sim.platform.example"].memory`: the driver name is the domain.

# %% [markdown]
# ## 2 · A device class
#
# ✏️ **Exercise** · Return the manifest of a `DeviceClass` named `accelerator.platform.example`
# (API `resource.k8s.io/v1`) that selects every device of the driver `gpu.sim.platform.example`
# with one CEL selector on `device.driver`.

# %%
def device_class() -> str:
    # BEGIN SOLUTION
    return """
apiVersion: resource.k8s.io/v1
kind: DeviceClass
metadata:
  name: accelerator.platform.example
spec:
  selectors:
  - cel:
      expression: device.driver == "gpu.sim.platform.example"
"""
    # END SOLUTION

# %%
K.apply(M.attempt("d1_2_device_class", device_class))
assert [c["name"] for c in K.get("deviceclasses")] == ["accelerator.platform.example"]
print("✅ the class exists; it allocates nothing by itself")

# %% [markdown]
# ## 3 · A claim template, repaired
#
# The imaging training team copied this template from an old guide. Apply it and read the error.

# %%
from_an_old_guide = """
apiVersion: resource.k8s.io/v1
kind: ResourceClaimTemplate
metadata:
  name: large-accelerator
  namespace: imaging-train
spec:
  spec:
    devices:
      requests:
      - name: accelerator
        deviceClassName: accelerator.platform.example
"""
refusal = M.expect_refused(K.apply, from_an_old_guide)

# %% [markdown]
# ✏️ **Exercise** · Return the repaired template. In `resource.k8s.io/v1` the class name sits
# under `exactly`. Add a selector so that only a device with at least 40Gi of memory matches:
# `device.capacity["gpu.sim.platform.example"].memory.compareTo(quantity("40Gi")) >= 0`.

# %%
def claim_template() -> str:
    # BEGIN SOLUTION
    return """
apiVersion: resource.k8s.io/v1
kind: ResourceClaimTemplate
metadata:
  name: large-accelerator
  namespace: imaging-train
spec:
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
K.apply(M.attempt("d1_2_claim_template", claim_template))
request = K.raw("resourceclaimtemplate", "large-accelerator", "imaging-train")["spec"]["spec"]["devices"]["requests"][0]
assert request["exactly"]["deviceClassName"] == "accelerator.platform.example"
assert "40Gi" in request["exactly"]["selectors"][0]["cel"]["expression"], "the selector must ask for at least 40Gi"
print("✅ the template is accepted: a request for one device of the class with at least 40Gi")

# %% [markdown]
# ## 4 · The job, and the allocation read back
#
# The job references the template in `spec.resourceClaims`; the container names the claim in
# `resources.claims`. For each pod the cluster creates one `ResourceClaim` from the template.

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
        sim.platform.example/device-memory: 30Gi
    spec:
      restartPolicy: Never
      resourceClaims:
      - name: accelerator
        resourceClaimTemplateName: large-accelerator
      containers:
      - name: trainer
        image: registry.platform.example/imaging/trainer:3.2
        resources:
          requests: {cpu: "4", memory: 8Gi}
          claims:
          - name: accelerator
"""
K.apply(finetune)
K.get("pods", ns="imaging-train")
print()
claims = K.get("resourceclaims", ns="imaging-train")

# %% [markdown]
# ✏️ **Exercise** · Read the allocation back as data. Return the name of the device the claim
# `claim_name` holds, from `K.raw("resourceclaim", claim_name, namespace)`: the allocation is the
# list `status.allocation`, each entry with `request`, `driver`, `pool` and `device`.

# %%
def allocated_device(K, claim_name: str, namespace: str) -> str:
    # BEGIN SOLUTION
    claim = K.raw("resourceclaim", claim_name, namespace)
    return claim["status"]["allocation"][0]["device"]
    # END SOLUTION

# %%
device = M.attempt("d1_2_allocated", allocated_device, K, claims[0]["name"], "imaging-train")
pod = K.get("pods", ns="imaging-train", show=False)[0]
print("the claim", claims[0]["name"], "holds", device, "· pod status:", pod["status"])
assert device == "gpu-2" and pod["status"] == "Running", (device, pod)
print("✅ the 30 GiB job runs on a 48 GiB device, and the claim's status says which one")

# %% [markdown]
# ## 5 · More than there is
#
# Five devices have 48 GiB and one is taken. Ask for six more and read the scheduler's message.

# %%
sweep = yaml.safe_load(finetune)
sweep["metadata"]["name"] = "sweep"
sweep["spec"]["parallelism"] = 6
K.apply(sweep)
rows = K.get("pods", ns="imaging-train")
pending = [r for r in rows if r["status"] == "Pending"]
assert len(pending) == 2 and "cannot allocate all claims" in pending[0]["message"]
print(f"\n{len(pending)} pods wait: the three 24 GiB devices are free, and the selector refuses them")

# %% [markdown]
# **Look at** the device table below: every 48 GiB device is allocated to a claim, the 24 GiB
# devices are free. A pending pod here is the policy working, not a fault.

# %%
K.get("devices")

# %% [markdown]
# ## ✱ Stretch
#
# Delete the sweep (`K.delete("job", "sweep", "imaging-train")`), then write a second template
# whose request has `count: 2`, and a job that uses it. Read both devices from one claim.

# %% [markdown]
# ## Check yourself
#
# 1. What is the difference between a `ResourceClaimTemplate` and a `ResourceClaim`?
# <details><summary>Answer</summary>The template is a recipe: each pod that references it gets its own claim, deleted with the pod. A claim written by hand exists once and can be referenced by several pods, which is how lab 1.3 shares a device.</details>
#
# 2. Where is the selector evaluated, and against what?
# <details><summary>Answer</summary>By the scheduler, against the attributes and capacity the driver published in its ResourceSlices. Nothing is asked of the node at that moment.</details>
#
# 3. The old template was refused with "unknown field". Why is that better than accepting it?
# <details><summary>Answer</summary>An accepted but ignored field gives a request that means something else than you wrote. A strict refusal at apply time costs a minute; a silent default costs a failed job.</details>
#
# ## Carry forward
#
# The device class and the selector reappear in lab 1.3 (supplied in its starting state).
