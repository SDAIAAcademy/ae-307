# %% [markdown]
# # Lab 2.1 · Three queues and a week of jobs
#
# Day 2 · Session 1 (Admission before scheduling) · 25 min.
#
# The platform leaves six of its eight devices to batch work; two serve the letter assistant. The recorded week has
# 420 jobs from three teams. You replay it once with no governance, then under one cluster queue
# per team with a nominal quota, and read what the quotas gave each team and what they cost.
# The replay report is the evidence of outcome 2: wait time per team, and no distributed job
# left partly placed.
#
# AI policy: an assistant may explain a manifest or an error; it does not write the configuration.
#
# **Tasks**
# - [ ] Replay the week without queues and read the wait per team · 5 min
# - [ ] Write three cluster queues with nominal quotas that add up to six devices · 8 min
# - [ ] Replay under the quotas and compare waits and the nightly deadline · 6 min
# - [ ] Read utilisation: what fairness cost · 3 min
# - [ ] Change one quota and predict the effect before the replay · 3 min
# - [ ] ✱ Stretch · Strict or best-effort order inside the imaging queue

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

jobs = M.load_jsonl("jobs_week.jsonl")
print(len(jobs), "jobs; the first of a nightly run, and the first distributed training job:")
print(jobs[0])
print(next(j for j in jobs if j["workers"] == 4))

# %% [markdown]
# Times are minutes from the start of the working week. A job needs `workers x gpus_per_worker`
# devices for `run_min` minutes. The records team's nightly run is four jobs of two devices,
# submitted an hour after midnight, with a deadline three and a half hours later.
#
# ## 1 · The week nobody governed
#
# With no queue, a job starts when enough devices are free, in order of arrival.

# %%
ungoverned = M.queues.replay(jobs, capacity=6)
base = ungoverned.table("no queues: first come, first served")

# %% [markdown]
# **Look at** `letters-dev`: its jobs run 5 to 20 minutes. How long do they wait, and behind whom?

# %% [markdown]
# ## 2 · One cluster queue per team
#
# A `ClusterQueue` holds a quota. A job is *admitted* only when its whole request fits the
# unused quota of its queue; until then it is suspended and holds nothing. The local queues
# (one per team namespace) and the resource flavour are supplied in `data/queues_local.yaml`.
#
# ✏️ **Exercise** · Return the manifests of three cluster queues named `imaging`, `letters-dev`
# and `records` (API `kueue.x-k8s.io/v1beta2`), separated by `---`. Each has
# `namespaceSelector: {}` and one resource group covering `sim.platform.example/gpu` with one
# flavour named `default` whose `nominalQuota` is the argument for that team. The defaults are
# the platform lead's first proposal: 3, 1 and 2.

# %%
def cluster_queues(imaging: int = 3, letters_dev: int = 1, records: int = 2) -> str:
    # BEGIN SOLUTION
    one = """
apiVersion: kueue.x-k8s.io/v1beta2
kind: ClusterQueue
metadata:
  name: {name}
spec:
  namespaceSelector: {{}}
  resourceGroups:
  - coveredResources: ["sim.platform.example/gpu"]
    flavors:
    - name: default
      resources:
      - name: sim.platform.example/gpu
        nominalQuota: {quota}
"""
    return "---".join(one.format(name=n, quota=q) for n, q in (("imaging", imaging), ("letters-dev", letters_dev), ("records", records)))
    # END SOLUTION

# %%
local_queues = M.read_text("queues_local.yaml")
manifests = M.attempt("d2_1_cluster_queues", cluster_queues)
parsed = M.queues.parse_queues([manifests, local_queues])
quotas = {name: q["nominal"] for name, q in parsed["cluster_queues"].items()}
print("nominal quotas:", quotas)
assert quotas == {"imaging": 3, "letters-dev": 1, "records": 2} and sum(quotas.values()) == 6
print("✅ three queues; the quotas add up to the six devices")

# %% [markdown]
# ## 3 · The same week under quotas

# %%
governed = M.queues.replay(jobs, queues=[manifests, local_queues], capacity=6)
q = governed.table("quotas 3 / 1 / 2")
print()
M.table([{"team": t, "median wait before": base["wait"][t]["wait_median_min"], "after": q["wait"][t]["wait_median_min"],
          "p90 before": base["wait"][t]["wait_p90_min"], "after ": q["wait"][t]["wait_p90_min"]} for t in base["wait"]])
assert q["wait"]["letters-dev"]["wait_median_min"] < base["wait"]["letters-dev"]["wait_median_min"] / 5
assert q["deadline"]["missed"] == 7 and q["jobs_never_admitted"] == 21 and q["jobs_partly_placed"] == 0

# %% [markdown]
# **Look at** three things. The short jobs of `letters-dev` no longer wait behind long ones. The
# nightly run is now late every night: its four jobs need two devices each and the queue admits
# one at a time, while one to four devices stand idle. And 21 imaging jobs were never admitted: they
# need four devices and their queue will never have more than three.

# %% [markdown]
# ## 4 · What fairness cost
#
# ✏️ **Exercise** · Return the device-hours that stood idle because of the quotas: the drop in
# utilisation between the two summaries (`base` and `q`, key `"utilisation"`), times six devices,
# times the 168 hours of the week. Round to a whole number.

# %%
def idle_hours_added(base: dict, governed: dict) -> int:
    # BEGIN SOLUTION
    return round((base["utilisation"] - governed["utilisation"]) * 6 * 168)
    # END SOLUTION

# %%
added = M.attempt("d2_1_idle_added", idle_hours_added, base, q)
print(f"utilisation {M.pct(base['utilisation'])} -> {M.pct(q['utilisation'])}: {added} more device-hours idle in the week")
assert added == round((base["utilisation"] - q["utilisation"]) * 1008) and added > 100
print("part of that drop is the 21 jobs that never ran; the rest is quota nobody could use")

# %% [markdown]
# ## 5 · Change one quota
#
# The records data engineer asks for the nightly run to be safe: give `records` four devices and take
# them from `imaging`. Write your prediction for the imaging team before you run the cell.

# %%
alternative = M.attempt("d2_1_alternative", cluster_queues, 1, 1, 4)
alt = M.queues.replay(jobs, queues=[alternative, local_queues], capacity=6).table("quotas 1 / 1 / 4")
assert alt["deadline"]["missed"] == 0 and alt["jobs_never_admitted"] > q["jobs_never_admitted"]
print("\nThe nightly run is on time, and every imaging job that needs more than one device is now banned.")
print("No fixed split of six devices serves a team that needs four at night and none by day.")

# %% [markdown]
# ## ✱ Stretch
#
# Add `queueingStrategy: StrictFIFO` to the `imaging` queue (quotas 3, 1, 2) and replay. With
# strict order a job that cannot be admitted blocks the jobs behind it. What happens to the
# imaging team's waits behind a four-device job that can never be admitted?

# %% [markdown]
# ## Check yourself
#
# 1. A job is suspended by its queue. How many devices does it hold?
# <details><summary>Answer</summary>None. Admission happens before any pod exists, which is why no job is ever partly placed in this replay.</details>
#
# 2. Why did the quotas help the team with the smallest quota most?
# <details><summary>Answer</summary>Its jobs are short and were stuck behind long ones. A quota of one device that nobody else may take is worth more to it than a share of six that it rarely reaches.</details>
#
# 3. What would you tell the imaging team about its 21 jobs?
# <details><summary>Answer</summary>That a quota smaller than the largest job is a ban, and that the platform must either raise the quota or let the queue borrow. Lab 2.2 does the second.</details>
#
# ## Carry forward
#
# Lab 2.2 starts from these three queues (supplied as `data/queues_three_teams.yaml`) and lets
# them lend to each other.
