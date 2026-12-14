# %% [markdown]
# # Lab 3.3 · Cold start and the minimum replica count
#
# Day 3 · Session 3 (Scale to zero and cold start) · 25 min.
#
# The finance and capacity analyst asks why the letter assistant keeps replicas through the night. You measure what
# a cold start is made of, with the weights pulled from the registry and with the weights
# already on the node, replay the night with scale to zero and with one warm replica, and choose
# the minimum replica count with a reason he can read.
#
# AI policy: an assistant may explain a manifest or an error; it does not write the configuration.
#
# **Tasks**
# - [ ] Measure the cold start phase by phase, weights not cached · 5 min
# - [ ] Measure again with weights cached on the node · 4 min
# - [ ] Replay the night with scale to zero · 6 min
# - [ ] Replay with one warm replica and compare · 5 min
# - [ ] Choose the minimum replica count and write the reason · 5 min
# - [ ] ✱ Stretch · A longer cool-down before scaling to zero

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

S = M.serving
day = M.load_jsonl("traffic_day.jsonl.gz")
NIGHT = dict(start_s=0, end_s=6 * 3600)          # midnight to 06:00
OBJECTIVE_S = 2.0

# %% [markdown]
# ## 1 · A cold start, phase by phase
#
# The event log of one new replica on a node with a free device. The weights are not on the node.

# %%
cold = S.cold_start_events(weights_gb=15.2, weights_cached=False)
M.table(cold)

# %% [markdown]
# ✏️ **Exercise** · Return a dict that maps each event's `reason` (all but the first) to the
# seconds between it and the event before it, rounded to one decimal.

# %%
def phases(events: list) -> dict:
    # BEGIN SOLUTION
    return {b["reason"]: round(b["t"] - a["t"], 1) for a, b in zip(events, events[1:])}
    # END SOLUTION

# %%
cold_phases = M.attempt("d3_3_cold_phases", phases, cold)
total_cold = round(sum(cold_phases.values()), 1)
M.table([{"phase": k, "seconds": v, "share": M.pct(v / total_cold)} for k, v in cold_phases.items()])
print(f"\ncold start, weights not cached: {total_cold} s")
assert list(cold_phases) == ["Scheduled", "Pulled", "WeightsReady", "Loaded", "Ready"] and M.close(total_cold, cold[-1]["t"], 0.001)
assert max(cold_phases, key=cold_phases.get) == "WeightsReady"

# %% [markdown]
# **Look at** the largest phase. Nearly three minutes, and three quarters of it is 15 GB
# crossing the network.

# %% [markdown]
# ## 2 · Weights already on the node
#
# The weights travel as an image (lab 3.1), so a node that has served the model keeps them in its
# image store, and a platform can pull them to every accelerator node in advance.

# %%
warm_node = S.cold_start_events(weights_gb=15.2, weights_cached=True)
warm_phases = M.attempt("d3_3_warm_phases", phases, warm_node)
total_warm = round(sum(warm_phases.values()), 1)
M.table([{"phase": k, "not cached s": cold_phases[k], "cached s": warm_phases[k]} for k in cold_phases])
print(f"\ncold start, weights cached: {total_warm} s (was {total_cold} s)")
assert total_warm < total_cold / 3 and warm_phases["Loaded"] == cold_phases["Loaded"]

# %% [markdown]
# **Look at** what did not change: loading 15 GB into device memory and the warm-up. No cache
# on the node removes those. 45 seconds is the floor for this model on this device, and it is
# more than twenty times the objective.

# %% [markdown]
# ## 3 · The night with scale to zero
#
# At night the letter assistant gets a request every minute or two. With `minReplicaCount: 0` the last replica
# goes after a cool-down with no request in flight, and the next request waits a cold start.
#
# ✏️ **Exercise** · Return an autoscaler for the night: `S.Autoscaler` on the metric
# `"in_flight_per_replica"` with target 9, `min_replicas` as given, `max_replicas=8` and
# `cooldown_s` as given.

# %%
def night_autoscaler(min_replicas: int, cooldown_s: int = 300):
    # BEGIN SOLUTION
    return S.Autoscaler("in_flight_per_replica", 9, min_replicas=min_replicas, max_replicas=8, cooldown_s=cooldown_s)
    # END SOLUTION

# %%
def _scaler(min_replicas, cooldown_s=300):
    try:
        return night_autoscaler(min_replicas, cooldown_s)
    except NotImplementedError:
        if M.STRICT:
            raise
        print("[safety net] night_autoscaler is not written yet: using the reference autoscaler")
        return S.Autoscaler("in_flight_per_replica", 9, min_replicas=min_replicas, max_replicas=8, cooldown_s=cooldown_s)

def night(name: str, min_replicas: int, cold_start_s: float, cooldown_s: int = 300) -> dict:
    r = S.simulate(day, **NIGHT, replicas=min_replicas, autoscaler=_scaler(min_replicas, cooldown_s), cold_start_s=cold_start_s)
    waited = [x["ttft_s"] for x in r.requests if x["ttft_s"] > OBJECTIVE_S]
    return {"policy": name, "requests": len(r.requests), "waited over 2 s": len(waited), "longest wait s": round(max(x["ttft_s"] for x in r.requests), 1),
            "replica-hours": r.summary()["replica_hours"], "cold starts": sum(1 for e in r.events if e["event"] == "scale up")}

zero_cached = night("scale to zero, weights cached", 0, total_warm)
zero_cold = night("scale to zero, weights not cached", 0, total_cold)
M.table([zero_cached, zero_cold])
assert zero_cached["waited over 2 s"] > 0 and zero_cached["replica-hours"] < 6

# %% [markdown]
# **Look at** the replica-hours. The night has six hours. How much did scale to zero save?

# %% [markdown]
# ## 4 · One warm replica

# %%
one_warm = night("one warm replica", 1, total_warm)
M.table([zero_cached, one_warm])
saved = round(one_warm["replica-hours"] - zero_cached["replica-hours"], 2)
print(f"\nScale to zero saved {saved} replica-hours in the night and made {zero_cached['waited over 2 s']} clinicians wait up to {zero_cached['longest wait s']} s.")
assert one_warm["waited over 2 s"] == 0 and saved < 0.5

# %% [markdown]
# The service is almost never idle for five minutes, so the replica almost never goes. A
# shorter cool-down makes it go more often:

# %%
eager = night("scale to zero, cool-down 60 s", 0, total_warm, cooldown_s=60)
M.table([eager, zero_cached, one_warm])
assert eager["waited over 2 s"] > 50

# %% [markdown]
# ## 5 · Choose the floor
#
# ✏️ **Exercise** · Return a dict for the finance analyst with three keys: `min_replicas` (your choice, 0 or
# 1), `replica_hours_saved_by_zero` (the best saving of the two scale-to-zero rows against one
# warm replica, rounded to 2 decimals) and `clinicians_who_wait` (the number in that same row).

# %%
def decision(zero_default: dict, zero_eager: dict, warm: dict) -> dict:
    # BEGIN SOLUTION
    best = min((zero_default, zero_eager), key=lambda r: r["replica-hours"])
    return {"min_replicas": 1, "replica_hours_saved_by_zero": round(warm["replica-hours"] - best["replica-hours"], 2), "clinicians_who_wait": best["waited over 2 s"]}
    # END SOLUTION

# %%
choice = M.attempt("d3_3_decision", decision, zero_cached, eager, one_warm)
print(choice)
assert choice["min_replicas"] == 1 and choice["clinicians_who_wait"] == eager["waited over 2 s"]
assert M.close(choice["replica_hours_saved_by_zero"], one_warm["replica-hours"] - eager["replica-hours"], 0.01)
print(f"\nFor the finance analyst: at best scale to zero saves {choice['replica_hours_saved_by_zero']} of 6 replica-hours a night, and "
      f"{choice['clinicians_who_wait']} of {eager['requests']} requests wait about {round(total_warm)} s for a draft. The letter assistant keeps one warm replica.")
print("Scale to zero suits a service with hours between requests and a user who can wait: the nightly indexing engine, not a clinician.")

# %% [markdown]
# ## ✱ Stretch
#
# Replay with `cooldown_s=900` and `1800`. At which cool-down does scale to zero stop costing
# any clinician a wait this night, and what does it save then? What would you need to know
# about the traffic of another service before you set its floor to zero?

# %% [markdown]
# ## Check yourself
#
# 1. Which phases does a pre-pulled image remove, and which stay?
# <details><summary>Answer</summary>It removes the pull of the weights (and of the engine image). Loading the weights into device memory and the warm-up stay; they depend on the size of the model and the device.</details>
#
# 2. Scale to zero saved almost nothing with a cool-down of five minutes. Why?
# <details><summary>Answer</summary>A request arrives every minute or two, so five idle minutes are rare. The replica stayed up nearly all night and still exposed a few users to a cold start.</details>
#
# 3. Is the minimum replica count a cost setting or a service-level setting?
# <details><summary>Answer</summary>Both, which is why it needs the two numbers side by side: replica-hours saved and users delayed. The owner of the objective decides, with the cost in view.</details>
#
# ## Carry forward
#
# The capstone's autoscaling test uses the cached cold start you measured here (about 45 s) and
# a minimum of one replica by night, two by day.
