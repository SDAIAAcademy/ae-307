# %% [markdown]
# # Lab 4.2 · Priority classes and a morning of preemption
#
# Day 4 · Session 2 (Priority and preemption between tenants) · 25 min.
#
# The clinics open. The letter assistant's autoscaler asks for a second replica after ten minutes and a fifth
# after fifty, and every one of the five 48 GiB devices is held: one by the letter assistant, two by the last
# job of the nightly run, two by an imaging training job, with a second training job waiting.
# Routing cannot help and the service's own admission limit cannot help: a replica that has no
# device serves nobody. You decide, with priority classes, which pod may take a device from
# which, and with a grace period, what an eviction costs.
#
# The replay is a model of the scheduler (`labcluster.priority`), not a cluster: it keeps the rules
# of the real scheduler that matter here and states the ones it leaves out.
#
# AI policy: an assistant may explain an idea or an error; it does not write the classes.
#
# **Tasks**
# - [ ] Replay the morning with no priority classes · 4 min
# - [ ] Write two priority classes and replay with preemption · 6 min
# - [ ] Add a class for the job with a deadline · 5 min
# - [ ] Sweep the grace period and choose it · 6 min
# - [ ] Limit the top class to the letter assistant's namespace · 4 min
# - [ ] ✱ Stretch · One replica more than the pool holds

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

P = M.priority
morning = M.load_json("morning_devices.json")
M.table([{k: j.get(k, "") for k in ("name", "tenant", "devices", "work_min", "done_min", "checkpoint_every_min", "deadline_min")} for j in morning["jobs"]],
        title="jobs at minute 0 (work in device-minutes per device; the last one is waiting)")
print(f"\nThe letter assistant wants 1 replica at minute 0, {morning['letters_desired'][10]} at minute 10 and {max(morning['letters_desired'])} from minute 50;"
      f" a new replica is ready {morning['cold_start_s']} s after it gets a device. Writing a checkpoint takes {morning['checkpoint_write_s']} s.")

# %% [markdown]
# ## 1 · The morning with no priority classes
#
# With no class, every pod has priority 0. Pending pods are tried in order of submission, and
# nobody may evict anybody.

# %%
table = []
none = P.simulate(morning)
table.append({"policy": "no classes", **P.headline(none)})
M.table(table)
assert none["letters"]["replica_minutes_short"] > 400

# %% [markdown]
# **Look at** where the nightly run's two devices went when it finished at minute 28: to the
# training job that had been waiting since before the clinics opened. It was first in the
# queue. The letter assistant ran on one replica until that job finished, for most of the morning.

# %% [markdown]
# ## 2 · Two priority classes
#
# A PriorityClass is a cluster object with a name and a value; a pod names it in
# `priorityClassName`. Pending pods are tried in order of value, and a pod may evict pods of a
# lower value when nothing is free.
#
# ✏️ **Exercise** · Return the YAML text of two PriorityClass objects (`scheduling.k8s.io/v1`):
# `serving` with value 100000 and `batch` with value 1000. Neither is the global default. The
# simulator refuses what the API server would refuse; read its message if it does.

# %%
def two_classes() -> str:
    # BEGIN SOLUTION
    return """
apiVersion: scheduling.k8s.io/v1
kind: PriorityClass
metadata:
  name: serving
value: 100000
globalDefault: false
description: "Replicas of interactive services. May evict batch pods."
---
apiVersion: scheduling.k8s.io/v1
kind: PriorityClass
metadata:
  name: batch
value: 1000
globalDefault: false
description: "Batch and training jobs."
"""
    # END SOLUTION

# %%
two = P.priority_classes(M.attempt("d4_2_two_classes", two_classes))
assert two["serving"]["value"] > two["batch"]["value"] and two["serving"]["preemptionPolicy"] == "PreemptLowerPriority"
ASSIGN_TWO = {"letters": "serving", "records": "batch", "imaging": "batch"}
two_run = P.simulate(morning, two, assign=ASSIGN_TWO)
table.append({"policy": "serving over batch", **P.headline(two_run)})

never = {k: dict(v) for k, v in two.items()}
never["serving"]["preemptionPolicy"] = "Never"            # the same order, and no eviction
never_run = P.simulate(morning, never, assign=ASSIGN_TWO)
table.insert(1, {"policy": "serving first, never evicts", **P.headline(never_run)})
M.table(table)
M.table(two_run["evictions"], title="\nevictions with two classes")
assert two_run["jobs"]["indexer-night-4"]["evicted"] == 1

# %% [markdown]
# **Look at** three rows. Without eviction (`preemptionPolicy: Never`), the letter assistant goes first in the
# queue and still waits for a device to come free: the nightly run's two at minute 28, nothing
# else all morning. With eviction, the letter assistant is short for a few replica-minutes only. And the first
# victim was the nightly run: both batch jobs had the same value, and the one that started last
# went first. Its index is now hours late.

# %% [markdown]
# ## 3 · A class for the job with a deadline
#
# ✏️ **Exercise** · Return a dict with two keys. `classes`: the YAML text of three classes, your
# two and `batch-deadline` with a value between them. `assign`: which class each tenant's pods
# name (`letters`, `records`, `imaging`).

# %%
def three_classes() -> dict:
    # BEGIN SOLUTION
    text = two_classes() + """
---
apiVersion: scheduling.k8s.io/v1
kind: PriorityClass
metadata:
  name: batch-deadline
value: 10000
globalDefault: false
description: "Batch work that must finish by a stated time, such as the nightly run."
"""
    return {"classes": text, "assign": {"letters": "serving", "records": "batch-deadline", "imaging": "batch"}}
    # END SOLUTION

# %%
answer = M.attempt("d4_2_three_classes", three_classes)
three, ASSIGN_THREE = P.priority_classes(answer["classes"]), answer["assign"]
three_run = P.simulate(morning, three, assign=ASSIGN_THREE)
table.append({"policy": "serving, deadline batch, training", **P.headline(three_run)})
M.table(table)
M.table(three_run["evictions"], title="\nevictions with three classes")
assert three_run["jobs"]["indexer-night-4"]["late by, min"] == 0 and three_run["letters"]["replica_minutes_short"] < 10

# %% [markdown]
# **Look at** who pays now: the training job, twice, and nobody else. The nightly run finishes at
# minute 28, inside its deadline. A value is a statement about whose work may be lost; the
# owners of the three workloads should sign it, and the platform enforces it.

# %% [markdown]
# ## 4 · The grace period decides what an eviction costs
#
# A victim keeps its device for its grace period (`terminationGracePeriodSeconds`, 30 s by
# default), then it is killed. If the period is long enough to write a checkpoint, the job loses
# nothing; the replica that evicted it waits that much longer.
#
# ✏️ **Exercise** · From the sweep, return the shortest grace period (seconds) at which no batch
# work is lost (the rows are dicts with `grace_s` and `batch work lost, device-min`).

# %%
sweep = []
for g in (0, 30, 60, 90, 120, 300):
    r = P.simulate(morning, three, assign=ASSIGN_THREE, grace_s=g)
    sweep.append({"grace_s": g, **P.headline(r)})
M.table(sweep)

def shortest_safe_grace(sweep: list) -> int:
    # BEGIN SOLUTION
    return min(r["grace_s"] for r in sweep if r["batch work lost, device-min"] == 0)
    # END SOLUTION

# %%
grace = M.attempt("d4_2_grace", shortest_safe_grace, sweep)
row = next(r for r in sweep if r["grace_s"] == grace)
base = next(r for r in sweep if r["grace_s"] == 30)
assert grace == 90
print(f"\nAt {grace} s the training job keeps all its work ({base['batch work lost, device-min']} device-minutes saved);"
      f" the letter assistant is short {row['letter-assistant replica-minutes short']} replica-minutes instead of {base['letter-assistant replica-minutes short']}.")

# %% [markdown]
# **Look at** the price of the longer grace period: two replica-minutes of the letter assistant over the whole
# morning, against 54 device-minutes of training. The period belongs on the batch pods, not the
# serving ones, and it is set from the time a checkpoint takes, with a margin.

# %% [markdown]
# ## 5 · Who may use the top class
#
# If every team could name `serving`, every pod would and the classes would mean nothing. The
# API server can limit a class: a pod that names it is admitted only in a namespace whose
# ResourceQuota has a matching `scopeSelector`.
#
# ✏️ **Exercise** · Return the YAML text of a ResourceQuota (`v1`) named `serving-pods` in the
# namespace `letters`, with `hard: {pods: "6"}` and a `scopeSelector` whose one match expression
# has `scopeName: PriorityClass`, `operator: In` and `values: ["serving"]`.

# %%
def serving_quota() -> str:
    # BEGIN SOLUTION
    return """
apiVersion: v1
kind: ResourceQuota
metadata:
  name: serving-pods
  namespace: letters
spec:
  hard:
    pods: "6"
  scopeSelector:
    matchExpressions:
    - scopeName: PriorityClass
      operator: In
      values: ["serving"]
"""
    # END SOLUTION

# %%
quotas = [d for d in yaml.safe_load_all(M.attempt("d4_2_quota", serving_quota)) if d]
for ns, cls in (("letters", "serving"), ("imaging-train", "serving"), ("imaging-train", "batch")):
    ok, why = P.admit(ns, cls, quotas)
    print(f"{ns:14} {cls:8} -> {why}")
assert P.admit("letters", "serving", quotas)[0] and not P.admit("imaging-train", "serving", quotas)[0]

# %% [markdown]
# On a real cluster the limit is switched on in the API server's admission configuration
# (`limitedResources` for pods with the `PriorityClass` scope); the quota then decides where the
# class may be used. The pod count of 6 is a ceiling on how much the top class can take: one
# replica above today's peak.

# %% [markdown]
# ## ✱ Stretch · One replica more than the pool holds
#
# Replay `three` with the letter assistant wanting one replica more from minute 50
# (`dict(morning, letters_desired=[d + 1 if 50 <= m < 180 else d for m, d in enumerate(morning["letters_desired"])])`).
# Read who is evicted and what the letter assistant is short. What does priority do when the top class alone
# needs more devices than the pool has?

# %% [markdown]
# ## Check yourself
#
# 1. Why did `preemptionPolicy: Never` leave the letter assistant short for most of the morning?
# <details><summary>Answer</summary>It orders the queue and evicts nobody. The letter assistant went first when two devices came free at minute 28, and no other device came free until the training job ended.</details>
#
# 2. With two classes, why was the nightly run evicted and not the training job?
# <details><summary>Answer</summary>Both had the same value, and among equals the job that started last went first. A deadline that is not written into the classes does not exist for the scheduler.</details>
#
# 3. Who chooses the grace period, and from what?
# <details><summary>Answer</summary>The platform, with the owners of the batch jobs, from the time a checkpoint takes plus a margin. A longer period costs the serving replica that much delay at each eviction.</details>
#
# ## Carry forward
#
# The three classes, the grace period and the quota go into the capstone under "scheduling and
# quotas", beside the queues of Day 2.
