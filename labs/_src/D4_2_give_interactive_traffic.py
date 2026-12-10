# %% [markdown]
# # Lab 4.2 · Priority and shedding at the gateway
#
# Day 4 · Session 2 (Priority and load shedding) · 25 min.
#
# The same hour as lab 4.1, with one replica fewer: five replicas, and more demand than they
# can serve. Good routing cannot create capacity. You decide who waits and who is refused: first
# by giving interactive requests priority, then by shedding batch requests at a queue threshold
# that you choose from a sweep, and you measure what each choice does to goodput per kind and
# to fairness between the three tenants.
#
# AI policy: an assistant may explain an idea or an error; it does not write the policy.
#
# **Tasks**
# - [ ] Replay the overloaded hour and read goodput per kind · 4 min
# - [ ] Give interactive requests priority in the queues · 5 min
# - [ ] Shed batch requests above a queue threshold · 6 min
# - [ ] Sweep the threshold and choose it by goodput · 6 min
# - [ ] Measure fairness between the tenants · 4 min
# - [ ] ✱ Stretch · A retry-after answer for the batch client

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

import mihwar as M

S = M.serving
trace = M.load_jsonl("trace_mixed.jsonl.gz")
REPLICAS = 5

def aware(replicas, request):                      # the picker of lab 4.1, finished
    return min(replicas, key=lambda r: (r.n_queued + r.n_running / r.slots - (0.1 if r.has_prefix(request["prefix_id"]) else 0.0), r.id))

def replay(**kw):
    return S.simulate(trace, replicas=REPLICAS, picker=aware, **kw)

def row(name: str, result) -> dict:
    s, kinds = result.summary(), result.summary(by="kind")
    return {"policy": name, "goodput req/s": s["goodput_per_s"], "interactive within objective": M.pct(kinds["interactive"]["good_share"]),
            "interactive p95 s": kinds["interactive"]["ttft_p95_s"], "batch within objective": M.pct(kinds["batch"]["good_share"]), "batch refused": kinds["batch"]["shed"]}

# %% [markdown]
# ## 1 · The overloaded hour

# %%
base = replay()
table = [row("first come, first served", base)]
M.table(table)
assert base.summary(by="kind")["interactive"]["good_share"] < 0.5

# %% [markdown]
# **Look at** the interactive column. A clinician with a patient in the room waits minutes,
# behind bulk summaries that nobody will read before tomorrow.

# %% [markdown]
# ## 2 · Priority
#
# With `priority=True` an interactive request leaves a replica's queue before any batch request.
# Every request still carries its `kind`; nothing is refused.

# %%
prio = replay(priority=True)
table.append(row("interactive first", prio))
M.table(table)
assert prio.summary(by="kind")["interactive"]["good_share"] > base.summary(by="kind")["interactive"]["good_share"]

# %% [markdown]
# **Look at** what priority did and did not do. Interactive requests improved and most are still
# late: a request that jumps the queue still waits for a slot, and every slot is held for half
# a minute by a sequence already decoding. The batch requests all stayed, and nearly all were
# served late.

# %% [markdown]
# ## 3 · Shed batch above a threshold
#
# A gateway may refuse a request before it takes a slot. The simulator calls
# `shed(request, state)` for each arrival; `state["queue_per_replica"]` is the number of
# waiting requests per replica at that moment.
#
# ✏️ **Exercise** · Write `shed_batch(threshold)`: it returns a function of `(request, state)`
# that is true when the request's `kind` is `"batch"` and `state["queue_per_replica"]` is above
# `threshold`. Interactive requests are never refused.

# %%
def shed_batch(threshold: float):
    # BEGIN SOLUTION
    def shed(request, state):
        return request["kind"] == "batch" and state["queue_per_replica"] > threshold
    return shed
    # END SOLUTION

# %%
def shed_or_reference(threshold):
    try:
        return shed_batch(threshold)
    except NotImplementedError:
        if M.STRICT:
            raise
        print("[safety net] shed_batch is not written yet: using the reference rule")
        return lambda request, state: request["kind"] == "batch" and state["queue_per_replica"] > threshold

rule = shed_or_reference(4)
assert rule({"kind": "batch"}, {"queue_per_replica": 5}) and not rule({"kind": "batch"}, {"queue_per_replica": 4})
assert not rule({"kind": "interactive"}, {"queue_per_replica": 50})
shed4 = replay(priority=True, shed=rule)
table.append(row("interactive first, shed batch above 4 waiting", shed4))
M.table(table)

# %% [markdown]
# ## 4 · Choose the threshold
#
# ✏️ **Exercise** · Return the threshold of the sweep with the highest `goodput_per_s`
# (the rows are dicts with `threshold` and `goodput_per_s`).

# %%
sweep = []
for th in (0, 1, 2, 4, 8, 16):
    r = replay(priority=True, shed=shed_or_reference(th)) if th != 4 else shed4
    k = r.summary(by="kind")
    sweep.append({"threshold": th, "goodput_per_s": r.summary()["goodput_per_s"], "interactive within objective": M.pct(k["interactive"]["good_share"]),
                  "batch within objective": M.pct(k["batch"]["good_share"]), "batch refused": k["batch"]["shed"]})
M.table(sweep)

def best_threshold(sweep: list) -> float:
    # BEGIN SOLUTION
    return max(sweep, key=lambda r: r["goodput_per_s"])["threshold"]
    # END SOLUTION

# %%
threshold = M.attempt("d4_2_threshold", best_threshold, sweep)
chosen = replay(priority=True, shed=shed_or_reference(threshold))
table[-1] = row(f"interactive first, shed batch above {threshold} waiting", chosen)
M.table(table)
assert threshold == 0 and chosen.summary()["goodput_per_s"] > 2 * prio.summary()["goodput_per_s"]
refused = chosen.summary(by="kind")["batch"]["shed"]
print(f"\nRefusing {refused} batch requests at the door let the other {len(trace) - refused} be served; most of them on time.")

# %% [markdown]
# **Look at** the paradox in the batch column: the more batch requests are refused early, the
# more batch requests are served within the objective. A request admitted to a queue that is
# already long is served late and delays everyone behind it. Refusing it costs one request;
# admitting it costs several.

# %% [markdown]
# ## 5 · Fairness between tenants
#
# Jain's index of a list of shares is 1.0 when all are equal and 1/n when one takes everything.
#
# ✏️ **Exercise** · Return Jain's index of the three tenants' `good_share` (from
# `result.summary(by="tenant")`), rounded to 3 decimals: `sum(x)**2 / (n * sum(x*x))`.

# %%
def fairness(result) -> float:
    # BEGIN SOLUTION
    x = [v["good_share"] for v in result.summary(by="tenant").values()]
    return round(sum(x) ** 2 / (len(x) * sum(v * v for v in x)), 3)
    # END SOLUTION

# %%
names = ["first come, first served", "interactive first", f"interactive first, shed batch above {threshold} waiting"]
index = M.attempt("d4_2_fairness", lambda: [fairness(r) for r in (base, prio, chosen)])
M.table([{"policy": n, **{t: M.pct(v["good_share"]) for t, v in r.summary(by="tenant").items()}, "Jain's index": j} for n, r, j in zip(names, (base, prio, chosen), index)],
        title="requests within objective, per tenant")
assert M.close(index[2], S.jain_index([v["good_share"] for v in chosen.summary(by="tenant").values()]), 0.01) and index[1] < index[0] < index[2]
print("\nPriority alone made the hour less fair: it moved the lateness onto one tenant. Shedding made it fairer than doing nothing.")

# %% [markdown]
# ## ✱ Stretch
#
# A refused batch request is not lost if the client is told when to come back. Collect the
# refused requests of `chosen` (`[r for r in chosen.requests if r.get("shed")]`), move each
# `t` forward by 1,800 seconds, replay the merged trace, and read how many of the returning
# requests are served within the objective in the quieter last third of the hour.

# %% [markdown]
# ## Check yourself
#
# 1. Why did priority alone leave most interactive requests late?
# <details><summary>Answer</summary>Priority orders the queue. It does not free a slot: every slot is held by a sequence that decodes for half a minute. Only less admitted work shortens that.</details>
#
# 2. Who should choose the threshold?
# <details><summary>Answer</summary>The owners of the two workloads, with this sweep in front of them. It is a statement about whose time matters when capacity is short; the platform measures and enforces it.</details>
#
# 3. The fairness index rose with shedding. What does it not show?
# <details><summary>Answer</summary>That one tenant's requests were refused. A share of requests served on time says nothing about the refused ones; report both, and give the refused client a way back (the stretch).</details>
#
# ## Carry forward
#
# The sweep and the fairness table go into the capstone beside the goodput table of lab 4.1.
