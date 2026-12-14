# %% [markdown]
# # Lab 4.3 · Memory, sequences per device and devices for the forecast
#
# Day 4 · Session 3 (Accelerator capacity per device) · 25 min.
#
# Before any quotation, a platform engineer should be able to say how many accelerators a
# service needs from four facts: the size of the model, the context length, the engine's
# measured concurrency and the traffic forecast. You compute the letter assistant's memory, its concurrency
# per accelerator and its replica count now and in twelve months, and check every figure
# against the reference within 10%. The checked figures are the evidence of outcome 5.
#
# **AI policy: this lab is done without AI assistance.** Paper, a calculator or plain Python.
# The arithmetic is the skill; in the design review you will be asked to redo one line of it.
#
# **Tasks**
# - [ ] Compute the memory of the weights · 4 min
# - [ ] Compute the key-value cache per token and per sequence · 6 min
# - [ ] Derive sequences per accelerator by memory and by the engine's limit · 5 min
# - [ ] Compute replicas for the peak now and in twelve months · 6 min
# - [ ] Check every figure against the reference within 10% · 4 min
# - [ ] ✱ Stretch · The same arithmetic at twice the context length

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

import json, math
import labcluster as M

inputs = M.load_json("sizing_inputs.json")
model, device, engine, forecast = inputs["model"], inputs["device"], inputs["engine"], inputs["forecast"]
CONTEXT = inputs["context_tokens"]
print(json.dumps({k: v for k, v in inputs.items() if k != "_note"}, indent=1))
GIB = 2**30

# %% [markdown]
# ## 1 · The weights
#
# ✏️ **Exercise** · Return the memory of the weights in GiB (1 GiB = 2^30 bytes): parameters
# times bytes per parameter. Do not round.

# %%
def weights_gib(model: dict) -> float:
    # BEGIN SOLUTION
    return model["parameters"] * model["bytes_per_parameter"] / GIB
    # END SOLUTION

# %%
w = M.attempt("d4_3_weights_gib", weights_gib, model)
print(f"weights: {w:.1f} GiB")

# %% [markdown]
# ## 2 · The key-value cache
#
# For every token it has read or written, the engine keeps one key and one value vector per
# key-value head, in every layer (with grouped-query attention there are fewer key-value heads
# than query heads; only the key-value heads count). Per token that is
# `2 x layers x key-value heads x head dimension x bytes per value`. A sequence may fill the
# whole context.
#
# ✏️ **Exercise** · Return a pair: the bytes per token, and the GiB for one sequence of
# `context_tokens` tokens.

# %%
def kv_cache(model: dict, context_tokens: int) -> tuple:
    # BEGIN SOLUTION
    per_token = 2 * model["layers"] * model["kv_heads"] * model["head_dim"] * model["kv_bytes_per_value"]
    return per_token, per_token * context_tokens / GIB
    # END SOLUTION

# %%
kv_per_token, kv_per_sequence = M.attempt("d4_3_kv_cache", kv_cache, model, CONTEXT)
print(f"key-value cache: {kv_per_token:,} bytes per token, {kv_per_sequence:.2f} GiB per sequence of {CONTEXT:,} tokens")

# %% [markdown]
# **Look at** the two numbers side by side: 15 GiB of weights, once; 1 GiB for every sequence
# in progress. On a busy replica the cache, not the model, fills the device.

# %% [markdown]
# ## 3 · Sequences per accelerator
#
# Memory gives one limit: the usable device memory, minus the weights and the engine's own
# overhead, divided by the cache of one sequence. The engine gives another: beyond a measured
# number of concurrent sequences, time to first token leaves the objective.
#
# ✏️ **Exercise** · Return a pair of whole numbers: sequences that fit by memory (round down),
# and the concurrency you will plan with (the smaller of the two limits).

# %%
def sequences(device: dict, engine: dict, weights: float, kv_sequence: float) -> tuple:
    # BEGIN SOLUTION
    free = device["memory_gib"] * device["usable_fraction"] - weights - device["engine_overhead_gib"]
    by_memory = int(free // kv_sequence)
    return by_memory, min(by_memory, engine["max_concurrency_within_objective"])
    # END SOLUTION

# %%
by_memory, concurrency = M.attempt("d4_3_sequences", sequences, device, engine, w, kv_per_sequence)
print(f"by memory: {by_memory} sequences; by the engine's limit: {engine['max_concurrency_within_objective']}; plan with {concurrency}")

# %% [markdown]
# **Look at** which limit binds. Memory would allow more than twice what the objective allows.
# A larger device would not serve one more clinician within 2 seconds; a faster one would.

# %% [markdown]
# ## 4 · Replicas for the peak
#
# Requests in flight at the peak = arrival rate x seconds a request stays (Little's law). Each
# replica carries `concurrency` of them at most; plan to fill it to the target utilisation only,
# and round up.
#
# ✏️ **Exercise** · Return the replicas needed for a peak of `peak_rps` requests a second.

# %%
def replicas_for(peak_rps: float, engine: dict, concurrency: int, target_utilisation: float) -> int:
    # BEGIN SOLUTION
    in_flight = peak_rps * engine["mean_request_seconds_at_that_concurrency"]
    return math.ceil(in_flight / (concurrency * target_utilisation))
    # END SOLUTION

# %%
now = M.attempt("d4_3_replicas_now", replicas_for, forecast["peak_requests_per_second_now"], engine, concurrency, forecast["target_utilisation"])
later = M.attempt("d4_3_replicas_later", replicas_for, forecast["peak_requests_per_second_in_12_months"], engine, concurrency, forecast["target_utilisation"])
print(f"replicas at the peak: {now} now, {later} in twelve months")
print(f"power at the peak now: {now * device['power_watts_full'] / 1000:.2f} kW of devices, before cooling")

# %% [markdown]
# ## 5 · Against the reference

# %%
reference = M.load_json("reference/sizing.json")
mine = {"weights_gib": w, "kv_bytes_per_token": kv_per_token, "kv_gib_per_sequence": kv_per_sequence, "sequences_by_memory": by_memory,
        "concurrency_per_accelerator": concurrency, "replicas_now": now, "replicas_in_12_months": later}
rows = [{"figure": k, "yours": round(v, 2), "reference": reference[k], "within 10%": M.close(v, reference[k])} for k, v in mine.items()]
M.table(rows)
assert all(r["within 10%"] for r in rows), "one figure is more than 10% from the reference: redo that line"
print("\n✅ seven figures within 10% of the reference")
print(f"Cross-check with Day 3: the autoscaler's target was 9 in flight per replica, which is {concurrency} x {forecast['target_utilisation']}.")

# %% [markdown]
# ## ✱ Stretch
#
# The clinical lead asks for whole patient files in the prompt: twice the context, then four
# times. Redo steps 2 and 3 for 16,384 and 32,768 tokens. At which context does memory become
# the binding limit, and what happens to the replica count then?

# %% [markdown]
# ## Check yourself
#
# 1. Why is the cache counted per sequence and the weights once?
# <details><summary>Answer</summary>All sequences on a replica share the same weights. Each sequence has its own history of tokens, and the cache stores that history.</details>
#
# 2. The plan uses 75% of each replica at the peak. What is the other quarter for?
# <details><summary>Answer</summary>The seconds a new replica needs to arrive (Day 3), the minute-to-minute variation around the forecast peak, and the loss of one replica.</details>
#
# 3. Which input would you measure again before signing a purchase?
# <details><summary>Answer</summary>The engine's concurrency within the objective and the seconds a request stays: both came from one benchmark and both move with prompt and output length. The forecast is the other.</details>
#
# ## Carry forward
#
# Five replicas now and eight in twelve months are the fleet you price in lab 4.4.
