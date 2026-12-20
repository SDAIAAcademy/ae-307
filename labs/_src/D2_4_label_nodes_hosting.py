# %% [markdown]
# # Lab 2.4 · Restricted workloads on permitted nodes
#
# Day 2 · Session 4 (Placement under data rules) · 25 min.
#
# The platform is about to span three places: the authority's own data centre, a licensed provider
# inside the Kingdom, and a global cloud region outside it. Patient letters are Restricted.
# You turn the classification register into node labels, see where the letter assistant lands when nobody
# says anything, then write an admission policy that refuses a Restricted workload without a
# permitted hosting zone, and test it both ways. The tests are evidence for outcome 6.
#
# AI policy: an assistant may explain a manifest or an error; it does not write the configuration.
#
# **Tasks**
# - [ ] Read the classification register and the three nodes · 4 min
# - [ ] Label the nodes by hosting zone · 3 min
# - [ ] Deploy the letter assistant with no placement rule and see where it lands · 3 min
# - [ ] Write the admission policy and find why it does not block · 8 min
# - [ ] Test the policy: reject, admit, leave public alone · 7 min
# - [ ] ✱ Stretch · Cover jobs as well as deployments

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

import csv, io
import yaml
import labcluster as M

ZONE = "platform.example/hosting-zone"

# %% [markdown]
# ## 1 · The register and the nodes
#
# The data protection officer owns the classification register. It names,
# for each data asset, its classification and the hosting zones where it may be processed.

# %%
register = list(csv.DictReader(io.StringIO(M.read_text("classification_register.csv"))))
M.table([{k: r[k] for k in ("asset", "classification", "namespace", "permitted_zones")} for r in register])
print()
K = M.Cluster.load("2.4")
K.get("nodes")
print()
K.get("namespaces")
print("\nnamespace labels:", {n["metadata"]["name"]: n["metadata"]["labels"]["platform.example/data-classification"] for n in (K.raw("namespace", x) for x in ("letters", "imaging-public"))})

# %% [markdown]
# **Look at** the nodes: each has a `site` label that says where the machine is. Nothing says
# which hosting zone of the register that is. The zones are `authority-dc` (the authority's data
# centre), `sovereign-cloud` (the provider inside the Kingdom) and `global-cloud`.

# %% [markdown]
# ## 2 · Label the nodes
#
# ✏️ **Exercise** · Return a dict that maps each of the three node names to its hosting zone.

# %%
def hosting_zones() -> dict:
    # BEGIN SOLUTION
    return {"gc-node-1": "global-cloud", "sov-node-1": "sovereign-cloud", "dc-node-1": "authority-dc"}
    # END SOLUTION

# %%
zones = M.attempt("d2_4_zones", hosting_zones)
for node, zone in zones.items():
    K.label("node", node, {ZONE: zone})
assert zones == {"gc-node-1": "global-cloud", "sov-node-1": "sovereign-cloud", "dc-node-1": "authority-dc"}
K.get("nodes")

# %% [markdown]
# ## 3 · The letter assistant, with no rule
#
# The letter assistant's deployment says nothing about where it may run.

# %%
def letters(name="letters", zone=None, namespace="letters") -> dict:
    d = yaml.safe_load(f"""
apiVersion: apps/v1
kind: Deployment
metadata:
  name: {name}
  namespace: {namespace}
spec:
  replicas: 1
  selector:
    matchLabels: {{app: {name}}}
  template:
    metadata:
      labels: {{app: {name}}}
    spec:
      containers:
      - name: engine
        image: registry.platform.example/runtimes/sim-engine:1.4
        resources:
          requests: {{cpu: "2", memory: 8Gi}}
          limits: {{sim.platform.example/gpu: 1}}
""")
    if zone:
        d["spec"]["template"]["spec"]["nodeSelector"] = {ZONE: zone}
    return d

K.apply(letters())
pod = K.get("pods", ns="letters")[0]
assert pod["node"] == "gc-node-1"
print(f"\nPatient letters are being drafted on {pod['node']}, outside the Kingdom. Nothing failed, and nothing warned.")

# %% [markdown]
# **Look at** why: the scheduler looks for a node with room. `gc-node-1` had room. Where a
# workload *may* run is not the scheduler's question unless the workload or a policy says so.

# %% [markdown]
# ## 4 · An admission policy
#
# A `ValidatingAdmissionPolicy` is checked by the API server before an object is stored. A
# binding says where it applies and what a failure does. The binding is already on the cluster
# (the platform team prepared it); the policy is yours.
#
# ✏️ **Exercise** · Return the manifest of a `ValidatingAdmissionPolicy` named
# `restricted-placement` (API `admissionregistration.k8s.io/v1`). It matches `deployments` of
# the API group `apps` on CREATE and UPDATE and has one validation: the pod template's
# `nodeSelector` contains the key `platform.example/hosting-zone` and its value is `authority-dc`
# or `sovereign-cloud`. Give it a message a tenant can act on.

# %%
def placement_policy() -> str:
    # BEGIN SOLUTION
    return """
apiVersion: admissionregistration.k8s.io/v1
kind: ValidatingAdmissionPolicy
metadata:
  name: restricted-placement
spec:
  failurePolicy: Fail
  matchConstraints:
    resourceRules:
    - apiGroups: ["apps"]
      apiVersions: ["v1"]
      operations: ["CREATE", "UPDATE"]
      resources: ["deployments"]
  validations:
  - expression: >-
      has(object.spec.template.spec.nodeSelector) &&
      "platform.example/hosting-zone" in object.spec.template.spec.nodeSelector &&
      object.spec.template.spec.nodeSelector["platform.example/hosting-zone"] in ["authority-dc", "sovereign-cloud"]
    message: "Restricted data: set nodeSelector platform.example/hosting-zone to authority-dc or sovereign-cloud"
"""
    # END SOLUTION

# %%
K.apply(M.attempt("d2_4_policy", placement_policy))
K.apply(letters("letters-second"))          # the same violation, after the policy
print()
K.events(3)
second = K.get("pods", ns="letters", show=False)
assert len(second) == 2, "the policy should not block yet: the supplied binding only audits"
print("\nThe violating deployment was accepted again. Read the binding:")
print(yaml.safe_dump(K.raw("validatingadmissionpolicybinding", "restricted-placement")["spec"], sort_keys=False))

# %% [markdown]
# The binding's `validationActions` is `[Audit]`: a violation is recorded and allowed. That is a
# sensible first week for a new policy and a finding if it stays.
#
# ✏️ **Exercise** · Return the manifest of the binding `restricted-placement` with the same
# `policyName` and `matchResources` (namespaces labelled
# `platform.example/data-classification: restricted`) and the action that refuses the request.

# %%
def enforcing_binding() -> str:
    # BEGIN SOLUTION
    return """
apiVersion: admissionregistration.k8s.io/v1
kind: ValidatingAdmissionPolicyBinding
metadata:
  name: restricted-placement
spec:
  policyName: restricted-placement
  validationActions: ["Deny"]
  matchResources:
    namespaceSelector:
      matchLabels:
        platform.example/data-classification: restricted
"""
    # END SOLUTION

# %%
K.apply(M.attempt("d2_4_binding", enforcing_binding))
assert K.raw("validatingadmissionpolicybinding", "restricted-placement")["spec"]["validationActions"] == ["Deny"]

# %% [markdown]
# ## 5 · Test the policy
#
# A policy is finished when its tests pass: one request it must refuse, one it must admit, one
# it must leave alone.

# %%
def run_policy_tests(K) -> list:
    results = []
    # 1 a Restricted workload with no zone is refused
    msg = M.expect_refused(K.apply, letters("letters-no-zone"))
    results.append({"test": "no zone, restricted namespace", "expected": "refused", "passed": "forbidden" in msg})
    # 2 a Restricted workload aimed at the global cloud is refused
    msg = M.expect_refused(K.apply, letters("letters-global", zone="global-cloud"))
    results.append({"test": "global-cloud, restricted namespace", "expected": "refused", "passed": "forbidden" in msg})
    # 3 a Restricted workload in a permitted zone is admitted and lands there
    K.apply(letters("letters-sovereign", zone="sovereign-cloud"))
    node = [p["node"] for p in K.get("pods", ns="letters", show=False) if p["name"].startswith("letters-sovereign")]
    results.append({"test": "sovereign-cloud, restricted namespace", "expected": "admitted on sov-node-1", "passed": node == ["sov-node-1"]})
    # 4 a public workload is left alone
    K.apply(letters("benchmark", namespace="imaging-public"))
    node = [p["node"] for p in K.get("pods", ns="imaging-public", show=False)]
    results.append({"test": "no zone, public namespace", "expected": "admitted anywhere", "passed": len(node) == 1})
    return results

print("--- test run ---")
results = run_policy_tests(K)
print()
M.table(results)
assert all(r["passed"] for r in results)
print("\n✅ four tests pass: two refusals, one admission in the right zone, one public workload untouched")

# %% [markdown]
# One thing the policy did not do. Look at the pods of the namespace:

# %%
pods = K.get("pods", ns="letters")
still_outside = [p["name"] for p in pods if p["node"] == "gc-node-1"]
assert len(still_outside) == 2
print(f"\n{len(still_outside)} pods admitted before enforcement still run outside the Kingdom.")
print("Admission checks requests, not what already runs. Remove them and audit what exists:")
for name in ("letters", "letters-second"):
    K.delete("deployment", name, "letters")
assert not [p for p in K.get("pods", ns="letters", show=False) if p["node"] == "gc-node-1"]
print("✅ no Restricted pod on a node outside the permitted zones")

# %% [markdown]
# ## ✱ Stretch
#
# The policy matches deployments. Apply a `Job` in the `letters` namespace with no node selector
# and see where it runs. Extend `resourceRules` (group `batch`, resource `jobs`) and add the
# test. Which other kinds create pods?

# %% [markdown]
# ## Check yourself
#
# 1. Why enforce placement at admission and not with a taint on the global node?
# <details><summary>Answer</summary>A taint keeps everything off the node unless it tolerates the taint, and any tenant can write a toleration. The policy states the rule where the data rule lives (the namespace's classification) and refuses the request with a message that says what to do.</details>
#
# 2. The policy and the labels are both needed. What breaks if a node is mislabelled?
# <details><summary>Answer</summary>Everything: the policy trusts the label. Who may label nodes, and a check of labels against the provider's inventory, are part of the control.</details>
#
# 3. What is the evidence that this control works?
# <details><summary>Answer</summary>The test run: a violating deployment refused with the policy's message, a compliant one admitted on a permitted node, and a listing that shows no Restricted pod elsewhere.</details>
#
# ## Carry forward
#
# The capstone's provided cluster has a node without a zone label and no enforcing policy. The
# policy, the binding and `run_policy_tests` are your starting point there.
