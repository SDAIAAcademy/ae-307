# %% [markdown]
# # Lab 4.1 · Round robin against an aware picker
#
# Day 4 · Session 1 (Load-aware inference gateways) · 25 min.
#
# One recorded hour of mixed traffic: clinicians drafting letters (interactive) and the records
# office re-summarising files in bulk (batch), 5,066 requests against six replicas of the letter assistant.
# You replay it through round robin, write a picker that reads each replica's queue, add
# affinity for the replica that already holds a request's prompt prefix, and build the goodput
# table that carries the routing recommendation. The table is the evidence of outcome 4.
#
# AI policy: an assistant may explain an idea or an error; it does not write the picker.
#
# **Tasks**
# - [ ] Replay the trace through round robin on six replicas · 5 min
# - [ ] Write a picker that scores queue depth · 6 min
# - [ ] Add prefix-cache affinity to the score · 7 min
# - [ ] Build the goodput table for the three pickers · 4 min
# - [ ] Write the routing recommendation · 3 min
# - [ ] ✱ Stretch · A picker that follows the prefix and ignores the queue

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
trace = M.load_jsonl("trace_mixed.jsonl.gz")
REPLICAS = 6
print(len(trace), "requests in one hour; two of them:")
print(trace[0])
print(next(r for r in trace if r["kind"] == "batch"))

def row(name: str, result) -> dict:
    s, kinds = result.summary(), result.summary(by="kind")
    hits = sum(1 for r in result.requests if r.get("prefix_hit")) / len(result.requests)
    return {"picker": name, "goodput req/s": s["goodput_per_s"], "within objective": M.pct(s["good_share"]), "interactive": M.pct(kinds["interactive"]["good_share"]),
            "batch": M.pct(kinds["batch"]["good_share"]), "TTFT p50 s": s["ttft_p50_s"], "TTFT p95 s": s["ttft_p95_s"], "prefix hits": M.pct(hits)}

# %% [markdown]
# A request has a `prefix_id`: the letter template and instructions it starts with, about 1,650
# of its 2,000 prompt tokens. A replica that has just served the same prefix skips that part of
# the prefill. **Goodput** is the rate of requests whose first token arrived within the
# objective of 2 seconds; a request served late counts as nothing.
#
# ## 1 · Round robin

# %%
rr = S.simulate(trace, replicas=REPLICAS, picker=S.round_robin())
table = [row("round robin", rr)]
M.table(table)
per_replica = {}
for r in rr.requests:
    per_replica.setdefault(r["replica"], []).append(r["ttft_s"])
M.table([{"replica": k, "requests": len(v), "waited over 2 s": sum(1 for t in v if t > 2)} for k, v in sorted(per_replica.items())], title="\nround robin, per replica")
assert rr.summary()["good_share"] < 0.90

# %% [markdown]
# **Look at** the two tables. Every replica got the same number of requests, and about one
# request in seven was late. Requests are not equal: a batch summary decodes half as long again
# as a letter, so equal counts are unequal work, and round robin cannot see it.

# %% [markdown]
# ## 2 · A picker that reads the queue
#
# A picker is a function `picker(replicas, request) -> replica`. Each replica shows what an
# endpoint picker reads from an engine's metrics: `n_queued` (requests waiting), `n_running`
# (sequences in progress), `slots` (sequences it serves at once), and `has_prefix(prefix_id)`.
#
# ✏️ **Exercise** · Return the replica with the lowest load, where
# `load = n_queued + n_running / slots`. Break ties by the lower `id`.

# %%
def least_loaded(replicas, request):
    # BEGIN SOLUTION
    return min(replicas, key=lambda r: (r.n_queued + r.n_running / r.slots, r.id))
    # END SOLUTION

# %%
def safe(picker, fallback):
    """The picker, or the reference one while the exercise is not written."""
    def pick(replicas, request):
        try:
            return picker(replicas, request)
        except NotImplementedError:
            if M.STRICT:
                raise
            return fallback(replicas, request)
    return pick

lq = S.simulate(trace, replicas=REPLICAS, picker=safe(least_loaded, S.least_queue))
table.append(row("queue-aware", lq))
M.table(table)
assert lq.summary()["good_share"] > rr.summary()["good_share"] + 0.05
print("\n✅ the same six replicas, the same hour, one request in twenty late where it was one in seven")

# %% [markdown]
# ## 3 · Add prefix affinity
#
# ✏️ **Exercise** · Return the replica with the lowest *score*, where the score is the load of
# step 2 minus `weight` if the replica holds the request's prefix
# (`replica.has_prefix(request["prefix_id"])`). Break ties by the lower `id`.

# %%
def aware(replicas, request, weight: float = 0.1):
    # BEGIN SOLUTION
    def score(r):
        return r.n_queued + r.n_running / r.slots - (weight if r.has_prefix(request["prefix_id"]) else 0.0)
    return min(replicas, key=lambda r: (score(r), r.id))
    # END SOLUTION

# %%
def _reference_aware(weight):
    def pick(replicas, request):
        return min(replicas, key=lambda r: (r.n_queued + r.n_running / r.slots - (weight if r.has_prefix(request["prefix_id"]) else 0.0), r.id))
    return pick

def aware_with(weight):
    return safe(lambda replicas, request: aware(replicas, request, weight), _reference_aware(weight))

pa = S.simulate(trace, replicas=REPLICAS, picker=aware_with(0.1))
table.append(row("queue- and prefix-aware", pa))
M.table(table)
hits = sum(1 for r in pa.requests if r["prefix_hit"]) / len(pa.requests)
assert hits > 0.85 and pa.summary()["ttft_p50_s"] < lq.summary()["ttft_p50_s"] / 2

# %% [markdown]
# **Look at** the median time to first token and the prefix hits. Then see what the weight does:

# %%
sweep = []
for w in (0.0, 0.05, 0.1, 0.3, 1.0, 3.0):
    r = S.simulate(trace, replicas=REPLICAS, picker=aware_with(w))
    sweep.append({"weight": w, **{k: v for k, v in row("", r).items() if k in ("within objective", "TTFT p50 s", "TTFT p95 s", "prefix hits")}})
M.table(sweep, title="affinity weight")

# %% [markdown]
# A small weight uses the cache when the queues are about level. A large weight sends requests
# to a replica that holds the prefix even when it is busier: more hits, and a longer tail.

# %% [markdown]
# ## 4 · The goodput table
#
# ✏️ **Exercise** · Return a list with one dict per picker, in the order round robin,
# queue-aware, queue- and prefix-aware. Each dict has `picker` (those three names),
# `goodput_per_s`, `good_share` and `ttft_p95_s` from `result.summary()`, and
# `interactive_good_share` from `result.summary(by="kind")`.

# %%
def goodput_table(rr, lq, pa) -> list:
    # BEGIN SOLUTION
    out = []
    for name, r in (("round robin", rr), ("queue-aware", lq), ("queue- and prefix-aware", pa)):
        s = r.summary()
        out.append({"picker": name, "goodput_per_s": s["goodput_per_s"], "good_share": s["good_share"], "ttft_p95_s": s["ttft_p95_s"],
                    "interactive_good_share": r.summary(by="kind")["interactive"]["good_share"]})
    return out
    # END SOLUTION

# %%
goodput = M.attempt("d4_1_goodput", goodput_table, rr, lq, pa)
M.table(goodput)
assert [g["picker"] for g in goodput] == ["round robin", "queue-aware", "queue- and prefix-aware"]
assert goodput[0]["good_share"] == rr.summary()["good_share"] and goodput[2]["goodput_per_s"] > goodput[0]["goodput_per_s"]
gain = goodput[2]["goodput_per_s"] / goodput[0]["goodput_per_s"] - 1
print(f"\n✅ goodput rises by {M.pct(gain)} on the same replicas")

# %% [markdown]
# ## 5 · The recommendation
#
# ✏️ **Exercise** · Return a dict for the patient communications lead with `picker` (the name of your choice
# from the table), `goodput_gain` (its goodput over round robin's, minus 1, rounded to 3
# decimals) and `caveat`: one sentence on what this replay did not test.

# %%
def recommendation(goodput: list) -> dict:
    # BEGIN SOLUTION
    best = max(goodput, key=lambda g: g["goodput_per_s"])
    return {"picker": best["picker"], "goodput_gain": round(best["goodput_per_s"] / goodput[0]["goodput_per_s"] - 1, 3),
            "caveat": "One recorded hour on a synthetic engine profile with nine prefixes: repeat on the letter assistant's own traffic before fixing the weight."}
    # END SOLUTION

# %%
rec = M.attempt("d4_1_recommendation", recommendation, goodput)
print(rec)
assert rec["picker"] == "queue- and prefix-aware" and M.close(rec["goodput_gain"], gain, 0.02) and len(rec["caveat"]) > 20

# %% [markdown]
# ## ✱ Stretch
#
# Write a picker that always chooses a replica that holds the prefix, whatever its queue (and
# the first replica when none holds it). Replay and read goodput and prefix hits. What does a
# cache-only rule do to the replicas that hold a popular prefix?

# %% [markdown]
# ## Check yourself
#
# 1. Round robin gave every replica the same number of requests. Why were some overloaded?
# <details><summary>Answer</summary>Requests differ in length by a factor of several. Equal counts are unequal work, and a replica that drew long requests queues while its neighbour has free slots.</details>
#
# 2. What does the picker need from the engine that a load balancer does not ask for?
# <details><summary>Answer</summary>Its state: waiting and running requests, and which prefixes it holds. That is why inference-aware routing reads engine metrics and why Day 1's metrics are a requirement, not decoration.</details>
#
# 3. Prefix hits rose from about half to nine in ten. Why did goodput barely move from step 2 to step 3?
# <details><summary>Answer</summary>The objective is 2 seconds and a prefill without cache takes about half a second here: the cache shortens the typical wait a lot and rescues few late requests. It pays where prompts are long or the objective is tight.</details>
#
# ## Carry forward
#
# The goodput table and the recommendation go into the capstone under "routing". Lab 4.2 leaves the
# gateway: when a replica has no device at all, the cluster decides who gets one.
