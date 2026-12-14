# %% [markdown]
# # Lab 3.2 · Three autoscaling signals, one morning
#
# Day 3 · Session 2 (Why processor load is the wrong signal) · 25 min.
#
# The letter assistant's recorded morning, 06:00 to 12:00, climbs from a handful of requests to 1.3 a second.
# You replay it against a fixed pool, then against the same pool autoscaled on processor load,
# on queue depth and on requests in flight, and compare each policy by two numbers: minutes over
# the time-to-first-token objective of 2 seconds, and replica-hours paid. Those two numbers per
# policy are the evidence of outcome 3.
#
# AI policy: an assistant may explain a manifest or an error; it does not write the configuration.
#
# **Tasks**
# - [ ] Replay the morning on a fixed pool of two replicas · 4 min
# - [ ] Autoscale on processor load and read what the signal saw · 6 min
# - [ ] Autoscale on queue depth against the same trace · 5 min
# - [ ] Read the minutes still lost and say why · 4 min
# - [ ] Scale on requests in flight and compare the policies · 6 min
# - [ ] ✱ Stretch · A longer scale-down window for the queue policy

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
MORNING = dict(start_s=6 * 3600, end_s=12 * 3600)
COLD_START_S = 45.0          # a new replica on a node that already holds the weights (lab 3.3 measures it)
results = {}

def replay(name: str, **kw):
    r = S.simulate(day, **MORNING, cold_start_s=COLD_START_S, **kw)
    s = r.summary()
    results[name] = {"policy": name, "minutes over objective": s["minutes_over_objective"], "replica-hours": s["replica_hours"],
                     "requests within objective": M.pct(s["good_share"]), "p95 TTFT s": s["ttft_p95_s"],
                     "scale-ups": sum(1 for e in r.events if e["event"] == "scale up")}
    return r

def every(result, step=30):
    M.table([{"time": f"{6 + m['minute'] // 60:02d}:{m['minute'] % 60:02d}", "requests": m["requests"], "replicas": m["replicas"], "processor load": M.pct(m["cpu_utilisation"]),
              "waiting": m["queue_total"], "p95 TTFT s": m["ttft_p95_s"]} for m in result.minutes[::step]])

# %% [markdown]
# ## 1 · Two replicas, all morning

# %%
fixed = replay("fixed pool of 2", replicas=2)
every(fixed)
print()
M.table([results["fixed pool of 2"]])
assert results["fixed pool of 2"]["minutes over objective"] > 200

# %% [markdown]
# **Look at** the two middle columns from 08:00 on. Processor load stops at 55%. The number of
# waiting requests does not stop.

# %% [markdown]
# ## 2 · Autoscale on processor load
#
# The horizontal autoscaler has one rule: `desired = ceil(current x metric / target)`, and no
# change while the ratio `metric / target` is within 10% of 1.
#
# ✏️ **Exercise** · Write that rule.

# %%
import math

def desired_replicas(current: int, metric: float, target: float, tolerance: float = 0.1) -> int:
    # BEGIN SOLUTION
    ratio = metric / target
    if abs(ratio - 1) <= tolerance:
        return current
    return math.ceil(current * ratio)
    # END SOLUTION

# %%
cases = [(2, 0.55, 0.60), (2, 0.55, 0.40), (4, 3.0, 1.0), (6, 2.0, 9.0)]
mine = M.attempt("d3_2_desired", lambda: [desired_replicas(*c) for c in cases])
for c, d in zip(cases, mine):
    print(f"current {c[0]}, metric {c[1]}, target {c[2]} -> desired {d}")
assert mine == [S.desired_replicas(*c) for c in cases] == [2, 3, 12, 2]
print("✅ the autoscaler's rule")

# %% [markdown]
# The platform's default for every deployment is processor load at 60%. As a KEDA `ScaledObject`:

# %%
def scaled_object(trigger: str, min_replicas: int = 2, max_replicas: int = 8, window_s: int = 300) -> str:
    return f"""
apiVersion: keda.sh/v1alpha1
kind: ScaledObject
metadata:
  name: letters
  namespace: letters
spec:
  scaleTargetRef:
    name: letters-predictor
  minReplicaCount: {min_replicas}
  maxReplicaCount: {max_replicas}
  advanced:
    horizontalPodAutoscalerConfig:
      behavior:
        scaleDown:
          stabilizationWindowSeconds: {window_s}
  triggers:
{trigger}
"""

CPU_60 = """  - type: cpu
    metricType: Utilization
    metadata:
      value: "60"
"""
print(scaled_object(CPU_60))
on_cpu = replay("processor load, target 60%", replicas=2, autoscaler=S.autoscaler_from(scaled_object(CPU_60)))
every(on_cpu, 45)
assert results["processor load, target 60%"]["scale-ups"] == 0

# %% [markdown]
# **Look at** the replicas column: two, all morning. The signal never passed 55%, so the ratio
# never passed 0.92 and the rule said "no change" 1,440 times. The engine's work is on the
# accelerator; its processor load is one busy loop that is as busy at half load as at ten times
# the load. Lowering the target does not repair the signal:

# %%
CPU_40 = CPU_60.replace('"60"', '"40"')
on_cpu_40 = replay("processor load, target 40%", replicas=2, autoscaler=S.autoscaler_from(scaled_object(CPU_40)))
M.table([results["processor load, target 60%"], results["processor load, target 40%"]])
assert results["processor load, target 40%"]["replica-hours"] > 40

# %% [markdown]
# At 40% the pool reaches its maximum of eight soon after 08:00 and stays there: the signal says
# "busy" from a third of capacity upwards and cannot say how busy.

# %% [markdown]
# ## 3 · Autoscale on queue depth
#
# The engine publishes two gauges: `engine_requests_waiting` and `engine_requests_running`.
#
# ✏️ **Exercise** · Return the trigger block (the YAML under `triggers:`, indented as `CPU_60`
# is) of a `prometheus` trigger. Its `metadata` has `serverAddress`
# `http://prometheus.monitoring:9090`, the `query`
# `sum(engine_requests_waiting{namespace="letters"})` and the `threshold` `"1"`: one waiting
# request per replica.

# %%
def queue_trigger() -> str:
    # BEGIN SOLUTION
    return """  - type: prometheus
    metadata:
      serverAddress: http://prometheus.monitoring:9090
      query: sum(engine_requests_waiting{namespace="letters"})
      threshold: "1"
"""
    # END SOLUTION

# %%
QUEUE = M.attempt("d3_2_queue_trigger", queue_trigger)
scaler = S.autoscaler_from(scaled_object(QUEUE))
print(scaler)
assert scaler.metric == "queue_per_replica" and scaler.target == 1
on_queue = replay("queue depth, target 1", replicas=2, autoscaler=scaler)
every(on_queue)
print()
M.table([results[k] for k in ("processor load, target 60%", "processor load, target 40%", "queue depth, target 1")])

# %% [markdown]
# ## 4 · The minutes still lost
#
# The queue saw the overload that processor load could not see. It still lost many minutes.

# %%
bad = [m for m in on_queue.minutes if m["over"]]
M.table([{"time": f"{6 + m['minute'] // 60:02d}:{m['minute'] % 60:02d}", "replicas": m["replicas"], "waiting": m["queue_total"], "p95 TTFT s": m["ttft_p95_s"]} for m in bad[10:34]],
        title="24 of the minutes over objective")
downs = [e for e in on_queue.events if e["event"] == "scale down"]
print(f"\n{len(bad)} minutes over objective; {len(downs)} scale-downs, {sum(1 for e in downs if e['replicas'] == 2)} of them straight to the minimum of two")
assert len(bad) > 60 and len(downs) > 10

# %% [markdown]
# **Look at** the replicas column: eight, eight, eight, then two. With eight replicas nothing
# waits, so the metric is 0, the rule says "the minimum will do", and five minutes later the
# pool drops to two in the middle of the peak. Then requests pile up, the pool grows again,
# and every new replica needs 45 seconds. An empty queue is true at 30% load and at 95% load:
# the signal sees overload and is blind to headroom.

# %% [markdown]
# ## 5 · Requests in flight
#
# Waiting plus running requests per replica measures how full a replica is, in both directions.
# A replica serves 12 sequences at once; a target of 9 leaves a quarter free for the time a new
# replica needs.
#
# ✏️ **Exercise** · Return the trigger block as in step 3, with a query that adds the two gauges
# (`sum(engine_requests_waiting{namespace="letters"}) + sum(engine_requests_running{namespace="letters"})`)
# and the threshold `"9"`.

# %%
def in_flight_trigger() -> str:
    # BEGIN SOLUTION
    return """  - type: prometheus
    metadata:
      serverAddress: http://prometheus.monitoring:9090
      query: sum(engine_requests_waiting{namespace="letters"}) + sum(engine_requests_running{namespace="letters"})
      threshold: "9"
"""
    # END SOLUTION

# %%
IN_FLIGHT = M.attempt("d3_2_in_flight_trigger", in_flight_trigger)
scaler = S.autoscaler_from(scaled_object(IN_FLIGHT))
assert scaler.metric == "in_flight_per_replica" and scaler.target == 9
on_in_flight = replay("requests in flight, target 9", replicas=2, autoscaler=scaler)
every(on_in_flight)
print()
M.table(list(results.values()), title="the morning, five ways")
best = results["requests in flight, target 9"]
assert best["minutes over objective"] <= 10 and best["replica-hours"] < results["processor load, target 40%"]["replica-hours"] - 8
print(f"\nRequests in flight: {best['minutes over objective']} minutes over objective for {best['replica-hours']} replica-hours.")
print(f"Processor load at 40% buys the last minutes with {round(results['processor load, target 40%']['replica-hours'] - best['replica-hours'], 1)} more replica-hours, every morning.")

# %% [markdown]
# **Look at** the minutes the best policy still loses (`[m for m in on_in_flight.minutes if m["over"]]`).
# They sit where the load climbs fastest: the signal is right, and a replica still takes 45
# seconds to arrive. Lab 3.3 is about those seconds.

# %% [markdown]
# ## ✱ Stretch
#
# Give the queue policy a scale-down window of 1,800 seconds
# (`scaled_object(QUEUE, window_s=1800)`) and replay. How many minutes over objective are left,
# and what did the window cost in replica-hours? Why is a long window a patch and not a signal?

# %% [markdown]
# ## Check yourself
#
# 1. Processor load at 40% lost no minute. Why not keep it?
# <details><summary>Answer</summary>It reached the maximum at a third of capacity and stayed there, so it is a fixed pool of eight with extra steps: about 14 replica-hours more every morning than the in-flight policy. And it holds only while the maximum is enough.</details>
#
# 2. Why does an empty queue not mean "scale down"?
# <details><summary>Answer</summary>The queue is empty whenever capacity covers demand, by a little or by a lot. It carries no information about headroom, so scaling down on it is a guess.</details>
#
# 3. The target is 9 of 12 slots. What does a target of 12 do?
# <details><summary>Answer</summary>It adds a replica only when every slot is full, so requests already wait while the new replica starts. The gap between target and capacity pays for the cold start.</details>
#
# ## Carry forward
#
# The table of step 5 goes into the capstone under "autoscaling", and the in-flight
# `ScaledObject` is the one you re-run in the design review.
