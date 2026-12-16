---
course: "Container Orchestration and Cloud Infrastructure for AI Workloads"
code: "AE-307"
version: "2027.2.1"
deck: "day4"
day: 4
language: "en"
view: "trainee"
source: "https://sdaiaacademy.github.io/ae-307/slides/day4.html"
---

# Container Orchestration and Cloud Infrastructure for AI Workloads

## Day 4: Route, size and cost

Load-aware routing, priority and preemption, accelerator capacity and three hosting options

#### [day4#title] Route, size and cost

*SDAIA Academy · Container Orchestration and Cloud Infrastructure for AI Workloads*

Day 4: Load-aware routing, priority and preemption, accelerator capacity and three hosting options

AI Engineering Track · 4 teaching days + capstone day · 4 sessions · 4 labs · AE-307

#### [day4#agenda] Route, size and cost

*Today*

- **Session 1 · Load-aware inference gateways**: A gateway that reads each replica's queue and cached prefixes sends a request where it starts soonest
- **Session 2 · Priority and preemption between tenants**: When serving needs a device that batch work holds, priority classes decide who is evicted and the grace period what it costs
- **Session 3 · Accelerator capacity per device**: Weights and the cache per sequence fill a device; the engine's limit and a forecast give the devices to buy
- **Session 4 · Cloud, on-premises or sovereign**: Owned, rented and sovereign capacity cost differently with utilisation; classification removes options before price does

#### [day4#review-day-3] The pool that shrank at the peak

*Review of day 3*

**Question:** A service is autoscaled on waiting requests, target 1 per replica. In the middle of the peak the pool drops from eight replicas to two, and users wait. Why?

- A. The maximum replica count was too low for the peak
- B. With eight replicas nothing waited, so the metric was 0 and the rule asked for the minimum
- C. New replicas took too long to become ready
- D. The scale-down window was too short

### Session 1: Load-aware inference gateways

#### [day4#s1] Load-aware inference gateways

*Session 1*

- Explain what an endpoint picker reads that a load balancer does not
- Write a picker that scores queue depth and prefix-cache state
- Compare routing policies by goodput against an objective

Course map: Day 4 of 4, session 1 of 4

#### [day4#equal-counts-are-unequal-work] Every replica got the same number of requests, and one in seven was late

*Round robin, one mixed hour, six replicas*

| Replica | Requests | Waited over 2 s |
| --- | --- | --- |
| 0 | 845 | 107 |
| 2 | 844 | 99 |
| 3 | 844 | 145 |
| 5 | 844 | 171 |

- A letter is about 800 output tokens; a batch summary about 1,150.
- A request holds a slot for **20 to 45 seconds**.
- A replica that drew long requests queues while its neighbour has free slots.

> **A web request takes milliseconds and they average out.** An inference request does not, and round robin cannot see it.

#### [day4#an-endpoint-picker-reads-the-engines-state] An endpoint picker reads each engine's state before it routes

*The inference extension of the gateway*

```yaml
# file: InferencePool
apiVersion: inference.networking.k8s.io/v1
kind: InferencePool
metadata:
  name: letters
spec:
  selector:
    matchLabels:
      app: letters-predictor
  targetPorts:
  - number: 8000
  endpointPickerRef:
    name: letters-epp
    port:
      number: 9002
```

- The pool is the route's **backend**, in place of a service.
- The picker scrapes each replica: **waiting**, **running**, **cached prefixes**.
- For each request it **scores** the replicas and names one.

#### [day4#goodput-counts-what-arrived-in-time] Goodput counts only what arrived within the objective

*The measure*

- **Throughput.** Requests completed per second. Rises with load until the queue is full of late answers.
- **Goodput.** Requests per second whose first token came within **2 seconds**. A late answer counts as nothing.
- **Fairness.** How evenly that share is spread over tenants. Jain's index: 1 when equal, 1/n when one takes all.

> **Compare routing policies on the same trace, the same replicas, the same objective.** Anything else compares hardware.

#### [day4#reading-the-queue-recovers-one-request-in-ten] Reading the queue recovers one request in ten; the cache shortens the typical wait

*The same hour, the same six replicas*

| Picker | Goodput, req/s | Within objective | TTFT, median | TTFT, 95th | Prefix hits |
| --- | --- | --- | --- | --- | --- |
| round robin | 1.194 | 84.9% | 0.50 s | 6.39 s | 52.3% |
| queue-aware | 1.336 | 95.0% | 0.43 s | 2.06 s | 51.1% |
| queue- and prefix-aware | 1.339 | 95.2% | 0.10 s | 1.78 s | 90.7% |

> **12.1% more goodput from the same hardware.** The queue gives the goodput; the prefix cache cuts the median wait to a fifth.

#### [day4#affinity-is-a-weight-not-a-rule] Affinity is a weight, not a rule

*How much to favour the replica that holds the prefix*

| Affinity weight | Within objective | TTFT, median | TTFT, 95th | Prefix hits |
| --- | --- | --- | --- | --- |
| 0 | 95.0% | 0.43 s | 2.06 s | 51.1% |
| 0.05 | 95.6% | 0.11 s | 1.50 s | 72.1% |
| 0.1 | 95.2% | 0.10 s | 1.78 s | 90.7% |
| 1 | 93.8% | 0.10 s | 2.76 s | 98.2% |
| 3 | 90.3% | 0.10 s | 4.65 s | 99.6% |

> **What goes wrong.** A heavy weight sends requests to a busy replica because it holds the prefix: more hits, and a longer tail. Follow the cache only, and goodput collapses.

#### [day4#check-inference-aware-routing] Two routing policies, one claim

*Checkpoint*

**Question:** A vendor shows that its gateway completes 9% more requests per second than round robin. The letter assistant's objective is a first token within 2 seconds. Which evidence would let you recommend it?

- A. The same result on a longer run of the vendor's test
- B. A higher share of prefix-cache hits than round robin
- C. The same throughput on fewer replicas of a faster device
- D. Goodput against the 2-second objective, on the letter assistant's own trace and replicas, for both policies

#### [day4#lab-4-1] Round robin against an aware picker

Lab 4.1 · 25 min

Replay a mixed trace through round robin, a queue-aware picker and a queue- and prefix-aware picker on six replicas, and compare goodput, latency and prefix hits.

[Open in Colab](https://colab.research.google.com/github/SDAIAAcademy/ae-307/blob/main/labs/D4_1_replay_trace_through.ipynb)

- [ ] Replay the trace through round robin on six replicas (5 min)
- [ ] Write a picker that scores queue depth (6 min)
- [ ] Add prefix-cache affinity to the score (7 min)
- [ ] Build the goodput table for the three pickers (4 min)
- [ ] Write the routing recommendation (3 min)
- [ ] ✱ Stretch: A picker that follows the prefix and ignores the queue

### Session 2: Priority and preemption between tenants

#### [day4#s2] Priority and preemption between tenants

*Session 2*

- Write priority classes that rank serving, deadline batch and training work
- Replay a morning peak and read who was evicted and what work was lost
- Choose a grace period from the work lost and the serving replicas kept waiting

Course map: Day 4 of 4, session 2 of 4

#### [day4#every-device-is-held-when-the-clinics-open] Every device is held when the clinics open; the assistant will want four more

*Five 48 GiB devices, minute 0 of the morning*

| Devices | Held by | State |
| --- | --- | --- |
| 1 | letter assistant, one replica | serving |
| 2 | nightly run, last job | 28 min left, deadline minute 45 |
| 2 | imaging training | about 5 h left, checkpoint every 30 min |
| 0 | imaging training, a second job | waiting, wants 2 |

- The autoscaler wants **2** replicas at minute 10 and **5** from minute 50.
- A replica needs one whole device and is ready **45 s** after it gets one.
- A replica with no device serves nobody.

> **The service decides which requests to refuse; the cluster decides which pod gets a device.** This session is the second.

#### [day4#a-priority-class-is-a-number-and-a-policy] A priority class is a number and a policy, and pods name it

*scheduling.k8s.io/v1*

```yaml
# file: priority-classes.yaml
apiVersion: scheduling.k8s.io/v1
kind: PriorityClass
metadata:
  name: serving
value: 100000
preemptionPolicy: PreemptLowerPriority
globalDefault: false
---
# in the pod template of each letter-assistant replica
spec:
  priorityClassName: serving
```

- **value**: pending pods are tried highest first. At most one billion; higher values belong to the system's own classes.
- **preemptionPolicy**: `PreemptLowerPriority` may evict pods of a lower value; `Never` only moves ahead in the queue.
- A pod that names no class gets the **global default**, or 0 when there is none.

#### [day4#ordering-the-queue-frees-no-device] Ordering the queue frees no device: the letter assistant needs the right to evict

*The same morning, replayed three ways*

| Policy | Letter-assistant replica-minutes short | Evictions | Batch work lost, device-min |
| --- | --- | --- | --- |
| no classes | 497 | 0 | 0 |
| serving first, `Never` evicts | 317 | 0 | 0 |
| serving over batch, may evict | 4 | 2 | 74 |

> **With no classes, the waiting training job took the nightly run's devices at minute 28.** It was first in line; the letter assistant ran on one replica until that job ended at minute 118.

#### [day4#preemption-evicted-the-job-with-a-deadline] Preemption took the job with a deadline, because the classes did not know it had one

*Two classes: serving 100000, batch 1000*

| Minute | Victim | Devices | Work lost, device-min |
| --- | --- | --- | --- |
| 10 | nightly run, last job | 2 | 44 |
| 35 | imaging training | 2 | 30 |

- The scheduler evicts pods of the **lowest** value that frees enough room.
- Both jobs had value 1000; among equals the replay takes the job that **started last**.
- The nightly run went back in the queue behind training and missed its deadline by hours.

> **Do not design around an order among equals.** Write the difference into the classes.

#### [day4#a-class-for-work-with-a-deadline] A class for work with a deadline puts the loss where the owners agreed

*serving 100000 · batch-deadline 10000 · batch 1000*

| Policy | Letter-assistant replica-minutes short | Nightly run late, min | Batch work lost, device-min |
| --- | --- | --- | --- |
| serving over batch | 4 | over 195 | 74 |
| serving, deadline batch, training | 4 | 0 | 54 |

- **Serving.** Users are waiting now. Evicts anything below it.
- **Batch with a deadline.** Finishes by a stated time. Evicts training when it must restart.
- **Training.** Checkpoints and resumes. Pays for the morning peak.

#### [day4#the-grace-period-decides-what-eviction-costs] The grace period decides what an eviction costs, and the replica pays for it

*terminationGracePeriodSeconds on the training pods; a checkpoint takes 75 s*

| Grace period, s | Letter-assistant replica-minutes short | Training work lost, device-min |
| --- | --- | --- |
| 0 | 3.2 | 54.3 |
| 30, the default | 4.0 | 54.3 |
| 90 | 6.0 | 0 |
| 300 | 13.0 | 0 |

> **Set it from the checkpoint write, with a margin, on the pods that are evicted.** Two replica-minutes buy back 54 device-minutes.

#### [day4#who-may-use-the-top-class] If any team may name the top class, every team will

*A ResourceQuota scoped by priority class*

```yaml
# file: serving-pods.yaml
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
```

- The API server lists `serving` as a **limited** class in its admission configuration.
- A pod naming it is admitted only where a quota with this scope exists.
- The quota also caps the class: six pods, one above today's peak.

#### [day4#check-priority-and-preemption] The wrong job evicted

*Checkpoint*

**Question:** Serving pods have priority 100000 and all batch pods 1000. At the morning peak a serving replica evicts the nightly indexing job, which then misses its deadline, while a long training job keeps running. What do you change?

- A. Set the serving class's preemption policy to Never
- B. Raise the nightly job's grace period to five minutes
- C. Give the deadline job its own class, valued between serving and training
- D. Let the nightly job use the serving class

#### [day4#lab-4-2] Priority classes and a morning of preemption

Lab 4.2 · 25 min

Replay the morning ramp on five held devices with no classes, with two and with three priority classes, sweep the victims' grace period, and limit the top class to the letter assistant's namespace with a scoped quota.

[Open in Colab](https://colab.research.google.com/github/SDAIAAcademy/ae-307/blob/main/labs/D4_2_priority_preemption.ipynb)

- [ ] Replay the morning with no priority classes (4 min)
- [ ] Write two priority classes and replay with preemption (6 min)
- [ ] Add a class for the job with a deadline (5 min)
- [ ] Sweep the grace period and choose it (6 min)
- [ ] Limit the top class to the letter assistant's namespace (4 min)
- [ ] ✱ Stretch: One replica more than the pool holds

### Session 3: Accelerator capacity per device

#### [day4#s3] Accelerator capacity per device

*Session 3*

- Compute memory for weights and for the key-value cache of one sequence
- Derive sequences per accelerator from memory and from the engine's limit
- Compute the devices a forecast peak needs, one replica per device, with headroom

Course map: Day 4 of 4, session 3 of 4

#### [day4#capacity-starts-from-four-facts] Accelerator capacity starts from four facts and a few lines of arithmetic

*Before any quotation or load test*

- **The model.** Parameters, bytes each, layers, heads.
- **The context.** Tokens a sequence may hold.
- **The engine.** Sequences it serves within the objective; seconds a request stays.
- **The forecast.** Peak requests a second, now and in a year.

Each fact has a source: the model card, the product's requirement, a benchmark of the engine and the business forecast.

> **This lab is done without AI assistance.** In the design review you will be asked to redo one line of it.

#### [day4#weights-once-cache-per-sequence] The weights are paid once; the key-value cache is paid per sequence

*What fills the device · the cache formula of AE-206*

- **Weights.** parameters × bytes per parameter 8 billion × 2 bytes = **14.9 GiB**
- **Key-value cache.** 2 × layers × key-value heads × head dimension × bytes, per token
  2 × 32 × 8 × 128 × 2 = 131,072 bytes a token
  × 8,192 tokens = **1.0 GiB a sequence**

> **On a busy replica the cache, not the model, fills the device.** Doubling the context doubles it.

#### [day4#memory-allows-26-the-objective-allows-12] Memory would allow 26 sequences; the objective allows 12

*Sequences per accelerator*

| Item | Value |
| --- | --- |
| usable memory, 48 GiB × 0.9 | 43.2 GiB |
| weights | 14.9 GiB |
| engine overhead | 2.0 GiB |
| left for sequences | 26.3 GiB |

- By memory: 26.3 ÷ 1.0 = **26**, rounded down.
- By the engine: beyond **12** at once, time to first token leaves the objective.
- Plan with the smaller: **12**.

> **Know which limit binds.** Here a larger device serves nobody more; a faster one would.

#### [day4#replicas-follow-from-requests-in-flight] Replicas follow from requests in flight at the peak

*From a rate to a fleet*

```text
# file: Little's law, then headroom
in flight  = peak requests a second × seconds a request stays
replicas   = ceil( in flight ÷ (concurrency × target utilisation) )
```

|  | Peak, req/s | In flight | Per replica, 12 × 0.75 | Replicas | Device power |
| --- | --- | --- | --- | --- | --- |
| now | 1.3 | 42.9 | 9 | 5 | 1.75 kW |
| in twelve months | 2.1 | 69.3 | 9 | 8 | 2.80 kW |

- **In flight** means inside the service at once: 1.3 requests a second, each staying 33 s, keep about 43 inside.
- Planning at 75% of the engine's 12 leaves a quarter free for a cold start, forecast error and a lost replica.

#### [day4#check-capacity] A longer context, the same device

*Checkpoint*

**Question:** Weights take 15 GiB of a device with 43 GiB usable; the engine needs 2 GiB. The cache is 1 GiB per sequence at 8,192 tokens, and the engine serves 12 sequences within its objective. The context rises to 32,768 tokens. How many sequences per device?

- A. 6, because memory now allows fewer than the engine does
- B. 12, because the engine's limit has not changed
- C. 3, a quarter of 12
- D. 26, because memory is the larger limit

#### [day4#lab-4-3] Memory, sequences per device and devices for the forecast

Lab 4.3 · 25 min

Without AI assistance, compute weights and key-value cache memory, sequences per accelerator and the replicas the letter assistant needs now and in twelve months, within 10% of the reference figures.

[Open in Colab](https://colab.research.google.com/github/SDAIAAcademy/ae-307/blob/main/labs/D4_3_compute_memory_concurrency.ipynb)

- [ ] Compute the memory of the weights (4 min)
- [ ] Compute the key-value cache per token and per sequence (6 min)
- [ ] Derive sequences per accelerator by memory and by the engine's limit (5 min)
- [ ] Compute replicas for the peak now and in twelve months (6 min)
- [ ] Check every figure against the reference within 10% (4 min)
- [ ] ✱ Stretch: The same arithmetic at twice the context length

### Session 4: Cloud, on-premises or sovereign

#### [day4#s4] Cloud, on-premises or sovereign

*Session 4*

- Compute monthly cost per accelerator for owned, cloud and sovereign capacity
- Find the break-even utilisation between renting and owning
- Compute the fleet's energy per thousand tokens and choose a hosting option under the placement rules

Course map: Day 4 of 4, session 4 of 4

#### [day4#classification-removes-options-before-price-does] Classification removes options before price compares them

*Recall · FN-106 and Lab 2.4: three places the letter assistant could run*

| Hosting option | Zone in the register | Patient letters (Restricted) | Public benchmark sets |
| --- | --- | --- | --- |
| the authority's data centre, owned | `authority-dc` | permitted | permitted |
| a licensed provider inside the Kingdom | `sovereign-cloud` | permitted | permitted |
| a global cloud region outside it | `global-cloud` | **not permitted** | permitted |

> **The register decides, and the cluster enforces it.** The policy of lab 2.4 is the same rule, stated to the API server.

#### [day4#an-owned-accelerator-costs-the-same-idle-or-busy] An owned accelerator costs almost the same idle as busy

*On-premises, per accelerator and month, synthetic prices in SAR*

| Item | Value |
| --- | --- |
| amortisation, 48 months | 2,708 |
| maintenance, 12% a year | 1,300 |
| staff | 875 |
| electricity at 60% use | 147 |

**4,952 → 5,083** SAR a month, from idle all month to full all month

> **The price sheets are synthetic.** The shape is the lesson: fixed costs dominate, so utilisation decides.

#### [day4#utilisation-decides-between-owning-and-renting] Utilisation decides between owning and renting

*SAR per accelerator-month, by utilisation*

| Option | at 15% | at 30% | at 60% | at 90% |
| --- | --- | --- | --- | --- |
| authority data centre, owned | 4,972 | 4,991 | 5,031 | 5,070 |
| sovereign provider, committed | 7,900 | 7,900 | 7,900 | 7,900 |
| sovereign provider, on demand | 1,588 | 3,176 | 6,351 | 9,526 |
| global cloud, on demand | 1,073 | 2,146 | 4,292 | 6,439 |

- **47.4%** above it, owning beats the sovereign provider on demand
- **70.5%** above it, owning beats the global cloud on demand

#### [day4#idle-accelerators-still-draw-power] An idle accelerator still draws power, so energy per token falls as utilisation rises

*One day of the letter assistant on five owned accelerators*

|  | Today, 23% use | Fully used |
| --- | --- | --- |
| draw per device | 128 W | 350 W |
| energy for the day, site included | 21.5 kWh | 58.8 kWh |
| output tokens | 29.7 M | 127 M |
| Wh per 1,000 output tokens | 0.72 | 0.46 |

- A device draws **60 W** when idle and **350 W** at full use.
- The site multiplies that draw by **1.4** for cooling and power conversion.
- At 23% use, every token carries a share of the idle hours.

> **Utilisation is an energy figure as much as a cost figure.** The fleet's total draw is what the site must supply and cool.

#### [day4#check-hosting-options] The cheapest row

*Checkpoint*

**Question:** A service that drafts patient letters uses its accelerators 20% of the time. At that utilisation the global cloud on demand is cheapest, the sovereign provider on demand second, owning dearest. The register permits Restricted data in the authority's data centre and at the sovereign provider. What do you recommend?

- A. The global cloud on demand, with the letters encrypted in transit
- B. Owning, because it is the safest place for patient data
- C. The sovereign provider on demand, to be revisited when utilisation nears the break-even
- D. The sovereign provider with a monthly commitment

#### [day4#lab-4-4] Three hosting options and the bill

Lab 4.4 · 25 min

Fill a cost model for on-premises, cloud and sovereign capacity from synthetic price sheets, find the break-even utilisation, compute the fleet's energy per thousand tokens, and choose the capstone scenario.

[Open in Colab](https://colab.research.google.com/github/SDAIAAcademy/ae-307/blob/main/labs/D4_4_fill_cost_model.ipynb)

- [ ] Compute the on-premises cost per accelerator-month (6 min)
- [ ] Price the same fleet in the cloud and at the sovereign provider (4 min)
- [ ] Find the break-even utilisation (5 min)
- [ ] Compute the fleet's energy per thousand tokens (6 min)
- [ ] Remove the options the register forbids and choose the capstone scenario (4 min)
- [ ] ✱ Stretch: A one-year reservation in the cloud price

#### [day4#day-4-recap] Three things to keep

*Day 4 recap*

- **Count what arrived in time.** Goodput on the same trace, replicas and objective. Queue first, cache second.
- **Choose who is evicted.** Values that the owners sign, a class for deadlines, a grace period set from the checkpoint.
- **Arithmetic, then price.** Memory, concurrency, replicas; the register before the price sheet; utilisation decides.

#### [day4#tomorrow-capstone] A hardened cluster and its design review

*Tomorrow · Capstone*

In pairs you receive a cluster with a training tenant and an inference tenant, and with gaps. You find and close them, audit the result against ten conformance requirements with tests as evidence, measure scaling and routing, write the capacity and cost plan, and defend it in 15 minutes.
