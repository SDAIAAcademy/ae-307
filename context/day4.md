---
course: "Container Orchestration and Cloud Infrastructure for AI Workloads"
code: "AE-307"
version: "2027.1.0"
deck: "day4"
day: 4
language: "en"
view: "trainee"
source: "https://sdaiaacademy.github.io/ae-307/slides/day4.html"
---

# Container Orchestration and Cloud Infrastructure for AI Workloads

## Day 4: Route, size and cost

Inference-aware routing, shedding, capacity arithmetic and three hosting options

#### [day4#title] Route, size and cost

*SDAIA Academy · Container Orchestration and Cloud Infrastructure for AI Workloads*

Day 4: Inference-aware routing, shedding, capacity arithmetic and three hosting options

AI Engineering Track · 4 teaching days + capstone day · 4 sessions · 4 labs · AE-307

#### [day4#agenda] Route, size and cost

*Today*

- **Session 1 · Inference-aware gateways**: A gateway that knows each replica's queue and cached prefixes sends a request where it will start soonest
- **Session 2 · Priority and load shedding**: When demand exceeds capacity the platform chooses who waits and who is refused; goodput and fairness measure the choice
- **Session 3 · Capacity from first principles**: Weights, the key-value cache per sequence, sequences per accelerator and replicas for a rate: arithmetic before any quote
- **Session 4 · Cloud, on-premises or sovereign**: Owned, rented and sovereign capacity cost differently with utilisation; classification removes options before price does

#### [day4#review-day-3] The pool that shrank at the peak

*Review of day 3*

**Question:** A service is autoscaled on waiting requests, target 1 per replica. In the middle of the peak the pool drops from eight replicas to two, and users wait. Why?

- A. The maximum replica count was too low for the peak
- B. With eight replicas nothing waited, so the metric was 0 and the rule asked for the minimum
- C. New replicas took too long to become ready
- D. The scale-down window was too short

### Session 1: Inference-aware gateways

#### [day4#s1] Inference-aware gateways

*Session 1*

- Explain what an endpoint picker reads that a load balancer does not
- Write a picker that scores queue depth and prefix-cache state
- Compare routing policies by goodput against an objective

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
  name: khitab
spec:
  selector:
    matchLabels:
      app: khitab-predictor
  targetPorts:
  - number: 8000
  endpointPickerRef:
    name: khitab-epp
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
- **Fairness.** How evenly that share is spread over tenants. Session 2 measures it.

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

**Question:** A vendor shows that its gateway completes 9% more requests per second than round robin. Khitab's objective is a first token within 2 seconds. Which evidence would let you recommend it?

- A. The same result on a longer run of the vendor's test
- B. A higher share of prefix-cache hits than round robin
- C. The same throughput on fewer replicas of a faster device
- D. Goodput against the 2-second objective, on Khitab's own trace and replicas, for both policies

#### [day4#lab-4-1] Round robin against an aware picker

Lab 4.1 · 25 min

Replay a mixed trace through round robin, a queue-aware picker and a queue- and prefix-aware picker on six replicas, and compare goodput, latency and prefix hits.

[D4_1_replay_trace_through.ipynb](https://colab.research.google.com/github/SDAIAAcademy/ae-307/blob/main/labs/D4_1_replay_trace_through.ipynb)

- [ ] Replay the trace through round robin on six replicas (5 min)
- [ ] Write a picker that scores queue depth (6 min)
- [ ] Add prefix-cache affinity to the score (7 min)
- [ ] Build the goodput table for the three pickers (4 min)
- [ ] Write the routing recommendation (3 min)
- [ ] ✱ Stretch: A picker that follows the prefix and ignores the queue

### Session 2: Priority and load shedding

#### [day4#s2] Priority and load shedding

*Session 2*

- Give interactive requests priority over batch at the gateway
- Shed load at a threshold chosen from a goodput sweep
- Measure fairness between tenants before and after

#### [day4#routing-cannot-create-capacity] Routing cannot create capacity: one replica fewer, and three in four clinicians wait

*The same hour with five replicas*

- **23.4%** of interactive requests within 2 seconds, with the best picker of session 1
- **200 s** 95th percentile, time to first token

- Demand is a little above what five replicas can serve.
- The excess does not disappear: it **queues**, and the queue delays everyone.
- A clinician waits behind bulk summaries nobody reads before tomorrow.

> **When demand exceeds capacity, somebody waits or is refused.** If the platform does not choose who, order of arrival does.

#### [day4#priority-orders-the-queue-and-frees-no-slot] Priority orders the queue; it does not free a slot

*Interactive requests leave the queue first*

| Policy | Goodput, req/s | Interactive in time | Interactive, 95th | Batch in time |
| --- | --- | --- | --- | --- |
| first come, first served | 0.230 | 23.4% | 200 s | 4.1% |
| interactive first | 0.410 | 43.4% | 12 s | 4.1% |

> **Better, and still failing.** A request that jumps the queue waits for a slot, and every slot is held for half a minute by a sequence already decoding.

#### [day4#refusing-early-serves-more] The earlier batch is refused, the more batch is served in time

*Refuse batch requests when requests are waiting*

| Shed batch above, waiting per replica | Goodput, req/s | Interactive in time | Batch in time | Batch refused |
| --- | --- | --- | --- | --- |
| 0 | 1.229 | 96.2% | 72.0% | 469 |
| 1 | 0.987 | 76.9% | 58.4% | 326 |
| 4 | 0.558 | 56.0% | 11.1% | 260 |
| 16 | 0.488 | 52.2% | 4.1% | 198 |

> **Refusing a request costs one request. Admitting it to a long queue costs several.** 469 refused of 1,842, and the hour is served.

#### [day4#fairness-between-tenants-is-a-number] Priority alone made the hour less fair; shedding made it fairer

*Share of each tenant's requests served in time*

| Policy | discharge | outpatient | records-batch | Jain's index |
| --- | --- | --- | --- | --- |
| first come, first served | 23.5% | 23.2% | 4.1% | 0.777 |
| interactive first | 42.4% | 44.0% | 4.1% | 0.728 |
| interactive first, shed batch | 96.1% | 96.2% | 72.0% | 0.984 |

> **Jain's index:** 1.0 when all shares are equal, 1/n when one tenant takes everything. Report it beside the refusals: the index does not show them.

#### [day4#check-priority-and-shedding] Interactive first, and still late

*Checkpoint*

**Question:** A gateway gives interactive requests priority over batch. During overload, interactive time to first token falls from minutes to about 12 seconds and stays there; the objective is 2. All replicas are full. What do you add?

- A. A second, higher priority class for urgent interactive requests
- B. A heavier prefix-affinity weight in the picker
- C. Shedding of batch requests at a queue threshold chosen from a goodput sweep
- D. A longer request timeout at the gateway

#### [day4#lab-4-2] Priority and shedding at the gateway

Lab 4.2 · 25 min

Replay an overloaded hour, give interactive traffic priority over batch, shed batch at a queue threshold chosen by a sweep, and measure goodput per kind and fairness between tenants.

[D4_2_give_interactive_traffic.ipynb](https://colab.research.google.com/github/SDAIAAcademy/ae-307/blob/main/labs/D4_2_give_interactive_traffic.ipynb)

- [ ] Replay the overloaded hour and read goodput per kind (4 min)
- [ ] Give interactive requests priority in the queues (5 min)
- [ ] Shed batch requests above a queue threshold (6 min)
- [ ] Sweep the threshold and choose it by goodput (6 min)
- [ ] Measure fairness between the tenants (4 min)
- [ ] ✱ Stretch: A retry-after answer for the batch client

### Session 3: Capacity from first principles

#### [day4#s3] Capacity from first principles

*Session 3*

- Compute memory for weights and for the key-value cache of one sequence
- Derive concurrency per accelerator from memory and from the engine's limit
- Compute replicas for a target request rate with headroom

#### [day4#capacity-starts-from-four-facts] Capacity starts from four facts and a few lines of arithmetic

*Before any quotation*

- **The model.** Parameters, bytes each, layers, heads.
- **The context.** Tokens a sequence may hold.
- **The engine.** Sequences it serves within the objective; seconds a request stays.
- **The forecast.** Peak requests a second, now and in a year.

> **This lab is done without AI assistance.** In the design review you will be asked to redo one line of it.

#### [day4#weights-once-cache-per-sequence] The weights are paid once; the key-value cache is paid per sequence

*What fills the device*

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

#### [day4#check-capacity] A longer context, the same device

*Checkpoint*

**Question:** Weights take 15 GiB of a device with 43 GiB usable; the engine needs 2 GiB. The cache is 1 GiB per sequence at 8,192 tokens, and the engine serves 12 sequences within its objective. The context rises to 32,768 tokens. How many sequences per device?

- A. 6, because memory now allows fewer than the engine does
- B. 12, because the engine's limit has not changed
- C. 3, a quarter of 12
- D. 26, because memory is the larger limit

#### [day4#lab-4-3] Memory, concurrency and replicas

Lab 4.3 · 25 min

Without AI assistance, compute weights and key-value cache memory, sequences per accelerator and the replicas Khitab needs now and in twelve months, within 10% of the reference figures.

[D4_3_compute_memory_concurrency.ipynb](https://colab.research.google.com/github/SDAIAAcademy/ae-307/blob/main/labs/D4_3_compute_memory_concurrency.ipynb)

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
- Allocate cost and energy to tenants and choose a hosting option under the placement rules

#### [day4#classification-removes-options-before-price-does] Classification removes options before price compares them

*Three places Khitab could run*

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

#### [day4#showback-and-energy-per-thousand-tokens] Showback gives each tenant its share; idle hours ride on every token

*One day of Khitab on five owned accelerators*

| Tenant | Output tokens | SAR for the day |
| --- | --- | --- |
| outpatient | 16.1 M | 443.05 |
| discharge | 9.3 M | 256.60 |
| referrals | 4.3 M | 119.45 |

- **0.72 Wh** per 1,000 output tokens at 23% utilisation, cooling included
- **0.46 Wh** the same fleet fully used

> **Utilisation is an energy figure as much as a cost figure.** An idle accelerator still draws power.

#### [day4#check-hosting-options] The cheapest row

*Checkpoint*

**Question:** A service that drafts patient letters uses its accelerators 20% of the time. At that utilisation the global cloud on demand is cheapest, the sovereign provider on demand second, owning dearest. The register permits Restricted data in the authority's data centre and at the sovereign provider. What do you recommend?

- A. The global cloud on demand, with the letters encrypted in transit
- B. Owning, because it is the safest place for patient data
- C. The sovereign provider on demand, to be revisited when utilisation nears the break-even
- D. The sovereign provider with a monthly commitment

#### [day4#lab-4-4] Three hosting options and the bill

Lab 4.4 · 25 min

Fill a cost model for on-premises, cloud and sovereign capacity from synthetic price sheets, find the break-even utilisation, write showback per tenant with energy per thousand tokens, and choose the capstone scenario.

[D4_4_fill_cost_model.ipynb](https://colab.research.google.com/github/SDAIAAcademy/ae-307/blob/main/labs/D4_4_fill_cost_model.ipynb)

- [ ] Compute the on-premises cost per accelerator-month (6 min)
- [ ] Price the same fleet in the cloud and at the sovereign provider (4 min)
- [ ] Find the break-even utilisation (5 min)
- [ ] Write showback per tenant with energy per thousand tokens (6 min)
- [ ] Remove the options the register forbids and choose the capstone scenario (4 min)
- [ ] ✱ Stretch: A one-year reservation in the cloud price

#### [day4#day-4-recap] Three things to keep

*Day 4 recap*

- **Count what arrived in time.** Goodput on the same trace, replicas and objective. Queue first, cache second.
- **Choose who waits.** Priority orders the queue; shedding protects it. Report fairness beside the refusals.
- **Arithmetic, then price.** Memory, concurrency, replicas; the register before the price sheet; utilisation decides.

#### [day4#tomorrow-capstone] A hardened cluster and its design review

*Tomorrow · Capstone*

In pairs you receive a cluster with a training tenant and an inference tenant, and with gaps. You find and close them, audit the result against ten conformance requirements with tests as evidence, measure scaling and routing, write the capacity and cost plan, and defend it in 15 minutes.
