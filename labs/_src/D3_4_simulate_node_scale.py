# %% [markdown]
# # Lab 3.4 · Node scale-up by accelerator type
#
# Day 3 · Session 4 (Node scaling by accelerator type) · 25 min.
#
# Replicas need devices, and devices come with nodes that take minutes to arrive. The platform's
# sovereign provider offers two node groups: four large devices, or two small ones. You size a
# fixed fleet for the peak and count what stands idle, let an autoscaler grow the groups with an
# expander that ignores the device type, write one that respects it, and choose the scale-down
# delay from two numbers: pending time and idle accelerator-hours.
#
# AI policy: an assistant may explain a manifest or an error; it does not write the configuration.
#
# **Tasks**
# - [ ] Read the day's demand by type and the node groups · 4 min
# - [ ] Size a fixed fleet for the peak and compute idle accelerator-hours · 5 min
# - [ ] Autoscale with an expander that ignores accelerator type · 5 min
# - [ ] Autoscale by type and compare pending time and idle hours · 6 min
# - [ ] Choose a scale-down delay from the two numbers · 5 min
# - [ ] ✱ Stretch · A warm minimum of one large node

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

import math
import labcluster as M

N = M.nodes

# %% [markdown]
# ## 1 · Demand and node groups
#
# One row every five minutes: how many devices of each type the day's pods ask for. The letter assistant's
# replicas need the large device (L48); the nightly indexing run uses small ones (S24).

# %%
demand = M.load_jsonl("node_demand_day.jsonl")
groups = M.load_json("node_groups.json")["groups"]
M.table(groups)
print()
M.table([{"time": f"{d['minute'] // 60:02d}:00", "L48 asked": d["L48"], "S24 asked": d["S24"]} for d in demand[::24]])
peak = {t: max(d[t] for d in demand) for t in ("L48", "S24")}
print("\npeak demand:", peak)

# %% [markdown]
# ## 2 · A fixed fleet for the peak
#
# ✏️ **Exercise** · Return `{group name: nodes}`: for each group, the smallest number of nodes
# whose devices cover the peak demand of the group's accelerator type.

# %%
def fleet_for_peak(peak: dict, groups: list) -> dict:
    # BEGIN SOLUTION
    return {g["name"]: math.ceil(peak[g["accelerator"]] / g["devices_per_node"]) for g in groups}
    # END SOLUTION

# %%
fleet = M.attempt("d3_4_fleet", fleet_for_peak, peak, groups)
print("fixed fleet:", fleet)
assert fleet == {"l48-x4": 3, "s24-x2": 3}
fixed = N.simulate(demand, groups, fixed=fleet)

# %% [markdown]
# ✏️ **Exercise** · Compute the idle accelerator-hours of that fleet over the day yourself:
# for every row of `demand`, the devices of each type the fleet has minus the devices asked
# for, times five minutes; summed and converted to hours. Round to one decimal.

# %%
def idle_hours(demand: list, fleet: dict, groups: list) -> float:
    # BEGIN SOLUTION
    have = {g["accelerator"]: fleet[g["name"]] * g["devices_per_node"] for g in groups}
    return round(sum((have[t] - d[t]) * 5 / 60 for d in demand for t in have), 1)
    # END SOLUTION

# %%
idle = M.attempt("d3_4_idle", idle_hours, demand, fleet, groups)
print(f"{idle} idle accelerator-hours of {fixed['accelerator_hours_paid']} paid: {M.pct(idle / fixed['accelerator_hours_paid'])} of the fleet's day")
assert M.close(idle, fixed["idle_accelerator_hours"], 0.01)

# %% [markdown]
# **Look at** the share. Nothing ever waits on this fleet, and two thirds of it is idle.

# %% [markdown]
# ## 3 · An expander that ignores the type
#
# A node autoscaler adds a node when pods are pending. With several groups, an *expander* picks
# the group. `N.ignore_type` counts pending devices and grows the group with the smallest node,
# which is what a least-cost rule does when every pod asks for "one device" and says no more.

# %%
blind = N.simulate(demand, groups, expander=N.ignore_type)
M.table([{"policy": "fixed fleet", **N.headline(fixed)}, {"policy": "autoscaled, type ignored", **N.headline(blind)}])
print("\npending device-minutes by type:", blind["pending_by_type"])
print("the first events after 07:00 (minute 420):")
M.table([e for e in blind["events"] if e["minute"] >= 420][:8])
assert blind["nodes_of_the_wrong_type"] > 10 and blind["pending_by_type"]["L48"] > 1000

# %% [markdown]
# **Look at** the first events. The letter assistant needed large devices at 07:00; the autoscaler bought
# small nodes until that group was full. The replicas stayed pending the whole time: a small
# device cannot hold them.

# %% [markdown]
# ## 4 · Scale by type
#
# ✏️ **Exercise** · Write the expander. `pending` maps an accelerator type to the devices asked
# for and not covered; `groups` is the list above. Return `{group name: nodes to add}`: for each
# type with pending devices, enough nodes of the group that carries *that* type.

# %%
def by_type(pending: dict, groups: list) -> dict:
    # BEGIN SOLUTION
    return {g["name"]: math.ceil(pending[g["accelerator"]] / g["devices_per_node"]) for g in groups if pending.get(g["accelerator"], 0) > 0}
    # END SOLUTION

# %%
def _expander(pending, groups):
    try:
        return by_type(pending, groups)
    except NotImplementedError:
        if M.STRICT:
            raise
        return {g["name"]: math.ceil(pending[g["accelerator"]] / g["devices_per_node"]) for g in groups if pending.get(g["accelerator"], 0) > 0}

assert _expander({"L48": 5, "S24": 0}, groups) == {"l48-x4": 2}
assert _expander({"L48": 1, "S24": 3}, groups) == {"l48-x4": 1, "s24-x2": 2}
typed = N.simulate(demand, groups, expander=_expander)
M.table([{"policy": "fixed fleet", **N.headline(fixed)}, {"policy": "autoscaled, type ignored", **N.headline(blind)}, {"policy": "autoscaled by type", **N.headline(typed)}])
assert typed["nodes_of_the_wrong_type"] == 0 and typed["pending_device_minutes"] < 100 and typed["idle_accelerator_hours"] < 60
print(f"\n✅ by type: {typed['idle_accelerator_hours']} idle accelerator-hours against {fixed['idle_accelerator_hours']}, and {typed['pending_device_minutes']} device-minutes of waiting for nodes")

# %% [markdown]
# **Look at** the last column. The waiting is the price of not owning the peak: a large node
# takes seven minutes to arrive, and pods wait while it does.

# %% [markdown]
# ## 5 · The scale-down delay
#
# A node that is no longer needed is removed after a delay. Short delays return nodes quickly
# and buy them again at the next rise.

# %%
sweep = []
for delay in (0, 5, 10, 20, 30, 60, 120):
    r = N.simulate(demand, groups, expander=_expander, scale_down_delay_min=delay)
    sweep.append({"delay min": delay, "idle accelerator-hours": r["idle_accelerator_hours"], "pending device-minutes": r["pending_device_minutes"], "scale-ups": r["scale_ups"]})
M.table(sweep)

# %% [markdown]
# ✏️ **Exercise** · Return the shortest delay of the sweep after which a longer delay no longer
# reduces pending device-minutes by more than 10 (use the rows of `sweep` in order).

# %%
def choose_delay(sweep: list) -> int:
    # BEGIN SOLUTION
    for row, nxt in zip(sweep, sweep[1:]):
        if row["pending device-minutes"] - nxt["pending device-minutes"] <= 10:
            return row["delay min"]
    return sweep[-1]["delay min"]
    # END SOLUTION

# %%
delay = M.attempt("d3_4_delay", choose_delay, sweep)
row = next(r for r in sweep if r["delay min"] == delay)
print(f"scale-down delay: {delay} minutes -> {row['idle accelerator-hours']} idle accelerator-hours, {row['pending device-minutes']} pending device-minutes")
assert delay == 20
print("Beyond that, more delay buys idle hours and hardly shorter waits: what is left is the start of the night run and the rises of the day.")

# %% [markdown]
# ## ✱ Stretch
#
# The pending minutes that remain come from the start of the night run and the rises of the day. Raise
# `min_nodes` of `l48-x4` to 2 (copy `groups` first) and replay with your delay. What happens
# to pending time and to idle hours, and who should decide whether that is worth it?

# %% [markdown]
# ## Check yourself
#
# 1. The type-blind expander is not a bug in the autoscaler. Where is the fault?
# <details><summary>Answer</summary>In the request. A pod that asks for "one device" gives the autoscaler nothing to choose by. A claim that selects on memory (Day 1), or a node selector on the group, lets the autoscaler simulate the placement and pick a group that fits.</details>
#
# 2. Why are pending device-minutes not zero with the right expander?
# <details><summary>Answer</summary>Provisioning takes four to seven minutes. Demand that rises faster than that waits, whatever the policy. Headroom in the replica autoscaler's target and a warm minimum are the two answers.</details>
#
# 3. Idle accelerator-hours fell from 288 to under 50. What did that cost?
# <details><summary>Answer</summary>Some waiting at each rise, and dependence on the provider having nodes when asked. A fixed fleet has neither problem and pays for it every hour.</details>
#
# ## Carry forward
#
# Idle accelerator-hours are the other side of utilisation. Lab 4.4 starts from utilisation: it
# decides between owning and renting.
