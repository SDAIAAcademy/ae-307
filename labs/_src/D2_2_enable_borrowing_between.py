# %% [markdown]
# # Lab 2.2 · Borrowing, then reclaiming
#
# Day 2 · Session 2 (Borrowing and preemption) · 25 min.
#
# Fixed quotas protected the small team and left devices idle. You now put the three queues in
# one cohort so that unused quota is lent, find out what lending alone gives back, add reclaim
# so that a lender gets its quota back by eviction, and count what the evictions cost.
#
# AI policy: an assistant may explain a manifest or an error; it does not write the configuration.
#
# **Tasks**
# - [ ] Put the three queues in one cohort · 5 min
# - [ ] Replay with borrowing and compare each team's wait with the baseline · 6 min
# - [ ] Find who lost what the quota had given them · 4 min
# - [ ] Add reclaim within the cohort and replay · 6 min
# - [ ] Count the work lost to eviction and decide · 4 min
# - [ ] ✱ Stretch · A borrowing limit for the imaging queue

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

jobs = M.load_jsonl("jobs_week.jsonl")
supplied = [d for d in yaml.safe_load_all(M.read_text("queues_three_teams.yaml")) if d]   # lab 2.1, finished
print("supplied:", [(d["kind"], d["metadata"]["name"]) for d in supplied])

ungoverned = M.queues.replay(jobs).summary()
fixed = M.queues.replay(jobs, queues=supplied).table("the baseline: fixed quotas 3 / 1 / 2")

# %% [markdown]
# ## 1 · One cohort
#
# Cluster queues that name the same cohort lend each other the quota they are not using.
#
# ✏️ **Exercise** · Return a copy of `docs` in which every `ClusterQueue` has
# `spec.cohortName` set to `cohort`. Leave the other documents as they are.

# %%
def in_cohort(docs: list, cohort: str) -> list:
    docs = copy.deepcopy(docs)
    # BEGIN SOLUTION
    for d in docs:
        if d["kind"] == "ClusterQueue":
            d["spec"]["cohortName"] = cohort
    # END SOLUTION
    return docs

# %%
def _cohort_check():
    docs = in_cohort(supplied, "platform")
    if not any(d["spec"].get("cohortName") for d in docs if d["kind"] == "ClusterQueue"):
        raise NotImplementedError
    return docs

lending = M.attempt("d2_2_in_cohort", _cohort_check)
names = {q["name"]: q["cohort"] for q in M.queues.parse_queues(lending)["cluster_queues"].values()}
assert names == {"imaging": "platform", "letters-dev": "platform", "records": "platform"}, names
print("✅ three queues, one cohort:", names)

# %% [markdown]
# A manifest from an older guide writes `cohort:` in place of `cohortName:`. The API refuses it:

# %%
old = copy.deepcopy(supplied)
old[0]["spec"]["cohort"] = "platform"
M.expect_refused(M.queues.parse_queues, old)

# %% [markdown]
# ## 2 · The week with borrowing

# %%
borrowed = M.queues.replay(jobs, queues=lending).table("one cohort, borrowing, no reclaim")
print()
M.table([{"team": t, "fixed quotas": fixed["wait"][t]["wait_median_min"], "borrowing": borrowed["wait"][t]["wait_median_min"], "no queues at all": ungoverned["wait"][t]["wait_median_min"]} for t in fixed["wait"]],
        title="median wait in minutes")
assert borrowed["jobs_never_admitted"] == 0 and borrowed["deadline"]["missed"] == 0

# %% [markdown]
# **Look at** the gains first: the 21 four-device jobs run, the nightly run is on time, and
# utilisation is back. Then compare the last two columns.

# %% [markdown]
# ## 3 · Who lost what the quota had given them
#
# ✏️ **Exercise** · Return the sorted names of the teams whose median wait under `borrowed` is
# more than twice their median wait under `fixed` (both are summaries; use
# `summary["wait"][team]["wait_median_min"]`).

# %%
def losers(fixed: dict, borrowed: dict) -> list:
    # BEGIN SOLUTION
    return sorted(t for t in fixed["wait"] if borrowed["wait"][t]["wait_median_min"] > 2 * fixed["wait"][t]["wait_median_min"])
    # END SOLUTION

# %%
lost_out = M.attempt("d2_2_losers", losers, fixed, borrowed)
print("lost what the quota gave them:", lost_out)
assert lost_out == ["letters-dev", "records"]
same = all(borrowed["wait"][t] == ungoverned["wait"][t] for t in fixed["wait"])
print("identical to the week with no queues at all:", same)
assert same
print("A lender that cannot take its quota back has lent it for as long as the borrower likes.")

# %% [markdown]
# ## 4 · Reclaim
#
# `preemption.reclaimWithinCohort` lets a queue that is inside its nominal quota evict jobs of
# queues that are above theirs. `Any` reclaims from any borrower; `LowerPriority` only from jobs
# of lower priority.
#
# ✏️ **Exercise** · Return a copy of `docs` in which every `ClusterQueue` has
# `spec.preemption.reclaimWithinCohort` set to `"Any"`.

# %%
def with_reclaim(docs: list) -> list:
    docs = copy.deepcopy(docs)
    # BEGIN SOLUTION
    for d in docs:
        if d["kind"] == "ClusterQueue":
            d["spec"]["preemption"] = {"reclaimWithinCohort": "Any"}
    # END SOLUTION
    return docs

# %%
def _reclaim_check():
    docs = with_reclaim(lending)
    if not any(d["spec"].get("preemption") for d in docs if d["kind"] == "ClusterQueue"):
        raise NotImplementedError
    return docs

reclaiming = M.attempt("d2_2_with_reclaim", _reclaim_check)
reclaimed = M.queues.replay(jobs, queues=reclaiming).table("one cohort, borrowing, reclaim")
print()
M.table([{"team": t, "fixed": fixed["wait"][t]["wait_median_min"], "borrowing": borrowed["wait"][t]["wait_median_min"], "with reclaim": reclaimed["wait"][t]["wait_median_min"]} for t in fixed["wait"]],
        title="median wait in minutes")
assert reclaimed["wait"]["letters-dev"]["wait_median_min"] <= fixed["wait"]["letters-dev"]["wait_median_min"]
assert reclaimed["deadline"]["missed"] == 0 and reclaimed["evictions"] > 100

# %% [markdown]
# ## 5 · What the evictions cost
#
# An evicted job starts again from zero. The work it had done is lost.
#
# ✏️ **Exercise** · Return a dict with `evictions`, `lost_device_hours` (both from the summary)
# and `lost_share`: lost device-hours divided by all device-hours the week's jobs need
# (`workers x gpus_per_worker x run_min / 60`, summed over `jobs`), rounded to 3 decimals.

# %%
def eviction_cost(summary: dict, jobs: list) -> dict:
    # BEGIN SOLUTION
    needed = sum(j["workers"] * j["gpus_per_worker"] * j["run_min"] / 60 for j in jobs)
    return {"evictions": summary["evictions"], "lost_device_hours": summary["lost_device_hours"], "lost_share": round(summary["lost_device_hours"] / needed, 3)}
    # END SOLUTION

# %%
cost = M.attempt("d2_2_cost", eviction_cost, reclaimed, jobs)
print(cost)
assert cost["evictions"] == reclaimed["evictions"] and 0.01 < cost["lost_share"] < 0.10
M.table([
    {"policy": "no queues", "letters-dev median wait": ungoverned["wait"]["letters-dev"]["wait_median_min"], "imaging median wait": ungoverned["wait"]["imaging"]["wait_median_min"], "nights late": ungoverned["deadline"]["missed"], "utilisation": M.pct(ungoverned["utilisation"]), "work lost (device-h)": 0.0},
    {"policy": "fixed quotas", "letters-dev median wait": fixed["wait"]["letters-dev"]["wait_median_min"], "imaging median wait": fixed["wait"]["imaging"]["wait_median_min"], "nights late": fixed["deadline"]["missed"], "utilisation": M.pct(fixed["utilisation"]), "work lost (device-h)": 0.0},
    {"policy": "borrowing + reclaim", "letters-dev median wait": reclaimed["wait"]["letters-dev"]["wait_median_min"], "imaging median wait": reclaimed["wait"]["imaging"]["wait_median_min"], "nights late": reclaimed["deadline"]["missed"], "utilisation": M.pct(reclaimed["utilisation"]), "work lost (device-h)": reclaimed["lost_device_hours"]},
])
print(f"\nDecision for the platform lead: borrowing with reclaim. It costs {M.pct(cost['lost_share'])} of the week's work in restarts,")
print("paid by the borrower, and the imaging team should checkpoint its jobs to pay less.")

# %% [markdown]
# ## ✱ Stretch
#
# Give the `imaging` queue a `borrowingLimit` of 1 beside its `nominalQuota` and replay with
# reclaim. Fewer devices borrowed means fewer evictions and longer imaging waits. Where would
# you set it, and what happens to the four-device jobs?

# %% [markdown]
# ## Check yourself
#
# 1. Borrowing without reclaim gave exactly the ungoverned week. Why?
# <details><summary>Answer</summary>With unlimited borrowing every queue may take any free device, and nothing is ever taken back: that is first come, first served. Quotas only bind when a lender can reclaim or a borrower is limited.</details>
#
# 2. Who pays for reclaim?
# <details><summary>Answer</summary>The borrower: its job is evicted and restarts. That is fair in principle (it was using someone else's quota) and expensive in practice for long jobs without checkpoints.</details>
#
# 3. The nightly run has priority 100. What did that change here?
# <details><summary>Answer</summary>Inside the cohort, little: its queue reclaims its nominal quota from any borrower because the policy is Any. With LowerPriority, priority would decide whose job may be evicted.</details>
#
# ## Carry forward
#
# The comparison table of step 5 is the kind of replay report the capstone asks for under
# "scheduling and quotas".
