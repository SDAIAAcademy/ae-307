# %% [markdown]
# # Lab 3.1 · Weights from a registry, through an operator
#
# Day 3 · Session 1 (Serving operators and weights as artefacts) · 25 min.
#
# The letter assistant moves from a hand-written deployment to a serving operator. You write one
# `InferenceService` whose weights come from the artefact registry, read what the operator made
# of it, watch a moved tag change what clinicians are served without anyone applying anything,
# and pin the weights by digest. No model runs: the engine is a stand-in, the objects are real.
#
# AI policy: an assistant may explain a manifest or an error; it does not write the configuration.
#
# **Tasks**
# - [ ] Read the registry: tags, digests, what was evaluated · 4 min
# - [ ] Write the inference service with weights by tag · 7 min
# - [ ] Read what the operator created · 4 min
# - [ ] Move the tag and watch the service change · 4 min
# - [ ] Pin the weights by digest and prove the tag no longer matters · 6 min
# - [ ] ✱ Stretch · An admission policy that refuses weights by tag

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

REPO = "registry.platform.example/models/letters-s"

# %% [markdown]
# ## 1 · The registry
#
# The weights of the letter assistant's model are stored as an artefact in the same registry as the container
# images. A *tag* is a name somebody chose; a *digest* is the hash of the content.

# %%
K = M.Cluster.load("3.1")
tags = K.registry.tags(REPO)
M.table([{"tag": t["tag"], "digest": t["digest"][:19], "size GB": t["size_gb"], "signed": t["signed"], "evaluated": t["evaluated"], "note": t["note"]} for t in tags])

# %% [markdown]
# **Look at** the two tags. The patient communications team evaluated release 1.2 on the Arabic and
# English letter sets. `latest` is last night's build; nobody has evaluated it.

# %% [markdown]
# ## 2 · One resource for the whole service
#
# ✏️ **Exercise** · Return the manifest of an `InferenceService` (API `serving.kserve.io/v1beta1`)
# named `letters` in the namespace `letters`. Under `spec.predictor`: `minReplicas: 2`; a
# `resourceClaims` entry named `accelerator` that uses the supplied template
# `large-accelerator`; and a `model` with `modelFormat.name: huggingface`, the `storageUri`
# `oci://registry.platform.example/models/letters-s:1.2`, and `resources` that request 4 CPUs and
# 24Gi of memory and name the claim (`claims: [{name: accelerator}]`).

# %%
def inference_service(storage_uri: str = "oci://registry.platform.example/models/letters-s:1.2") -> str:
    # BEGIN SOLUTION
    return f"""
apiVersion: serving.kserve.io/v1beta1
kind: InferenceService
metadata:
  name: letters
  namespace: letters
spec:
  predictor:
    minReplicas: 2
    resourceClaims:
    - name: accelerator
      resourceClaimTemplateName: large-accelerator
    model:
      modelFormat:
        name: huggingface
      storageUri: {storage_uri}
      resources:
        requests:
          cpu: "4"
          memory: 24Gi
        claims:
        - name: accelerator
"""
    # END SOLUTION

# %%
manifest = M.attempt("d3_1_isvc", inference_service)
K.apply(manifest)
print()
isvc = K.get("inferenceservices", ns="letters")[0]
assert isvc["ready"] == "True" and isvc["pinned"].startswith("tag")
print("\n✅ one resource applied; the service is ready")

# %% [markdown]
# ## 3 · What the operator created
#
# You applied one object. Read what exists now.

# %%
status = K.raw("inferenceservice", "letters", "letters")["status"]
print("created by the operator:", *status["created"], sep="\n  ")
print()
pods = K.get("pods", ns="letters")
print()
deployment = K.raw("deployment", "letters-predictor", "letters")
tpl = deployment["spec"]["template"]["spec"]
print("init container :", tpl["initContainers"][0]["name"], "->", tpl["initContainers"][0]["image"][:70] + "…")
print("engine         :", tpl["containers"][0]["image"], tpl["containers"][0]["args"])
print()
K.get("devices")
served_first = status["digest"]
assert len(pods) == 2 and all(p["status"] == "Running" for p in pods)
assert "@sha256:" in tpl["initContainers"][0]["image"]

# %% [markdown]
# **Look at** the init container. The operator resolved the tag to a digest *when it built the
# deployment* and mounted the weights from that image beside the engine. The weights were never
# copied into the engine's image: a new model is a new artefact, and the engine image stays.
# Each replica holds one large device through the claim template.

# %% [markdown]
# ## 4 · Somebody moves the tag
#
# A pipeline rebuilds the model after a tokenizer fix and pushes it under the same tag, `1.2`.
# Nobody touches the cluster. Later a node is drained and a replica restarts, as happens any week.

# %%
nightly = next(t["digest"] for t in tags if t["tag"] == "latest")
K.registry.retag(REPO, "1.2", nightly)                    # the pipeline's push
K.delete("pod", pods[0]["name"], "letters")                # an ordinary restart
print()
K.events(7)
print()
now = K.get("inferenceservices", ns="letters")[0]
served_second = K.raw("inferenceservice", "letters", "letters")["status"]["digest"]
assert served_second == nightly and served_second != served_first
print("\nClinicians are now served weights that nobody evaluated. No manifest changed; no review saw it.")

# %% [markdown]
# ## 5 · Pin by digest
#
# ✏️ **Exercise** · Return the storage address of the weights that were evaluated *and* signed
# as release 1.2, by digest: `oci://<repository>@<digest>`. Find the digest in
# `K.registry.repos[REPO]["manifests"]` (a dict of digest to properties); do not copy it by hand.

# %%
def pinned_uri(K) -> str:
    # BEGIN SOLUTION
    manifests = K.registry.repos[REPO]["manifests"]
    digest = next(d for d, m in manifests.items() if m["evaluated"] and m["signed"] and "1.2" in m["note"])
    return f"oci://{REPO}@{digest}"
    # END SOLUTION

# %%
uri = M.attempt("d3_1_pinned_uri", pinned_uri, K)
print(uri)
assert uri == f"oci://{REPO}@{served_first}", "that is not the evaluated release 1.2"
doc = yaml.safe_load(manifest)
doc["spec"]["predictor"]["model"]["storageUri"] = uri
K.apply(doc)
print()
K.get("inferenceservices", ns="letters")

# the proof: move the tag again, restart a replica, and nothing changes
K.registry.retag(REPO, "1.2", nightly)
K.delete("pod", K.get("pods", ns="letters", show=False)[0]["name"], "letters")
after = K.raw("inferenceservice", "letters", "letters")["status"]
assert after["digest"] == served_first and after["pinned"] == "digest"
print("\n✅ pinned: the tag moved again, a replica restarted, and the service still serves the evaluated weights")

# %% [markdown]
# ## ✱ Stretch
#
# Pinning is a habit until something enforces it. Write a `ValidatingAdmissionPolicy` for
# `inferenceservices` (API group `serving.kserve.io`) whose expression requires
# `object.spec.predictor.model.storageUri.contains("@sha256:")`, bind it with `Deny`, and test it
# with the manifest of step 2.

# %% [markdown]
# ## Check yourself
#
# 1. Which objects would you have written by hand without the operator?
# <details><summary>Answer</summary>The deployment with its init container and claim, the service, and the route: three objects that must agree on names, labels and ports. The operator derives them from one.</details>
#
# 2. Why did the restart, and not the push, change what was served?
# <details><summary>Answer</summary>A tag is resolved when something asks the registry for it. The running replicas held the old content; the first new pod resolved the tag again and got the new one.</details>
#
# 3. What does a digest give the audit that a tag cannot?
# <details><summary>Answer</summary>Identity: the manifest in the repository names exactly the bytes that were evaluated and signed. The evaluation report, the signature and the running service can be tied together.</details>
#
# ## Carry forward
#
# The capstone's provided cluster serves the letter assistant from a tag. Your pinned manifest is the fix, and
# the two listings of this lab (before and after) are the evidence.
