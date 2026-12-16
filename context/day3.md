---
course: "Container Orchestration and Cloud Infrastructure for AI Workloads"
code: "AE-307"
version: "2027.2.1"
deck: "day3"
day: 3
language: "en"
view: "trainee"
source: "https://sdaiaacademy.github.io/ae-307/slides/day3.html"
---

# Container Orchestration and Cloud Infrastructure for AI Workloads

## Day 3: Serve and scale on the right signal

Operators, autoscaling signals, cold starts and nodes by accelerator type

#### [day3#title] Serve and scale on the right signal

*SDAIA Academy · Container Orchestration and Cloud Infrastructure for AI Workloads*

Day 3: Operators, autoscaling signals, cold starts and nodes by accelerator type

AI Engineering Track · 4 teaching days + capstone day · 4 sessions · 4 labs · AE-307

#### [day3#agenda] Serve and scale on the right signal

*Today*

- **Session 1 · Serving operators and weights as artefacts**: A serving operator turns one resource into a running service; weights travel as registry artefacts pinned by digest
- **Session 2 · Why processor load is the wrong signal**: An engine bound to its accelerator shows flat processor load while its queue grows; scale on the requests it holds
- **Session 3 · Scale to zero and cold start**: Scale to zero saves replica-hours and charges the next user the cold start; measure, then choose the floor
- **Session 4 · Node scaling by accelerator type**: Pending pods ask for a kind of accelerator; node groups must grow by that kind and shrink in time

#### [day3#review-day-2] Borrowing gave back the ungoverned week

*Review of day 2*

**Question:** Three cluster queues share a cohort, with no borrowing limit and no preemption setting. The team with the smallest quota waits as long as it did with no queues at all. What is missing?

- A. A larger nominal quota for the small team
- B. Strict first-in, first-out order in the small team's queue
- C. Reclaim within the cohort, so that a lender can take its quota back
- D. A required topology on the borrowers' jobs

### Session 1: Serving operators and weights as artefacts

#### [day3#s1] Serving operators and weights as artefacts

*Session 1*

- Describe what a serving operator creates from one resource
- Deploy a model whose weights are pulled from an artefact registry
- Pin weights by digest so that every replica loads the evaluated bytes

Course map: Day 3 of 4, session 1 of 4

#### [day3#a-served-model-is-several-objects-that-must-agree] A served model is several objects that must agree

*Before the operator*

- **Deployment.** The engine, its device claim, the weights, probes, replicas.
- **Service.** A stable name in front of the replicas, selected by label.
- **Route.** The address clients call, attached to the gateway.

> **What goes wrong.** Names, labels and ports are repeated in three files. One edit in one file, and the route points at nothing.

#### [day3#an-operator-derives-them-from-one-resource] An operator derives them from one resource and keeps them in step

*The serving operator*

```yaml
# file: InferenceService
apiVersion: serving.kserve.io/v1beta1
kind: InferenceService
metadata:
  name: letters
  namespace: letters
spec:
  predictor:
    minReplicas: 2
    resourceClaims:
    - name: accelerator
      resourceClaimTemplateName: large-accelerator
    model:
      modelFormat: {name: huggingface}
      storageUri: oci://…/models/letters-s:1.2
```

- A **custom resource** states intent: this model, these replicas, this device.
- A **controller** creates the deployment, service and route, and repairs them when they drift.
- Tenants write one object; the platform owns the template.

#### [day3#one-resource-two-sets-of-children] The same resource becomes different objects in the operator's two modes

*What the operator creates*

| Mode | Creates | Scales with | Fits |
| --- | --- | --- | --- |
| Standard | a Deployment, a Service, a route on the gateway | the horizontal autoscaler, or KEDA for engine metrics | language models on accelerators |
| Knative | a Knative Service and its revisions | Knative's autoscaler, down to zero | models that start in seconds |

The course uses the standard mode: every child is an object you can read with the tools of Days 1 and 2.

#### [day3#the-controller-puts-hand-edits-back] The controller compares what the resource asks for with what runs, and puts hand edits back

*Asked for, and running*

1. **Watch** the resource and its children
2. **Compare** asked for against running
3. **Act** create, update or delete a child
4. **Report** readiness and the URL, in its status

> **Change the resource, not its children.** An engine argument edited on the deployment is gone at the next reconcile.

#### [day3#the-platform-owns-the-runtime] The tenant names a model format; the platform's runtime decides the engine

*Who owns the engine*

```yaml
# file: ClusterServingRuntime (part)
kind: ClusterServingRuntime
metadata:
  name: platform-llm
spec:
  supportedModelFormats:
  - name: huggingface
    autoSelect: true
    priority: 2
  containers:
  - name: kserve-container
    image: registry…/engine@sha256:…
```

- With `autoSelect`, the operator picks this runtime for `modelFormat: huggingface`.
- Two runtimes for one format: the higher priority wins.
- An engine upgrade is one tested change, for every tenant.

#### [day3#tenants-get-the-resource-not-its-children] Give tenants the inference service, and only read access to what it creates

*Rights that match the design*

| Object | Tenant | Platform |
| --- | --- | --- |
| InferenceService, in the team's namespace | create, update, delete | all |
| Deployments, Services, pods, routes | read, and logs | through the operator |
| Runtimes, the gateway | none | all |

> **One way to write.** If tenants can edit the children, they and the operator undo each other's changes.

#### [day3#weights-travel-as-registry-artefacts] Weights travel as registry artefacts, beside the engine and not inside it

*Where the weights come from*

1. **Registry** weights pushed as an image, signed
2. **Node** pulls and caches the layers once
3. **Pod** a side container exposes the weights
4. **Engine** reads them from a mounted path

- **One supply chain.** The same registry, signatures, scanning and access rules as for container images.
- **Two lifecycles.** A new model is a new artefact. The engine image does not change.

#### [day3#three-ways-weights-reach-a-pod] Weights reach a pod in three ways, and only one uses the node's cache

*Download, mount or pull*

| Way | On each start | Watch for |
| --- | --- | --- |
| Download: an init container copies from object storage or a model hub | all 15 GB, every time | traffic out, and the hub's limits |
| Mount: a shared volume holds the weights | read over the network while loading | a volume per zone, and who may write it |
| Pull: an OCI artefact from the registry | nothing, if the node has it | disk on every node |

#### [day3#a-tag-is-a-name-a-digest-is-the-content] The operator resolves a weights tag for each new pod, so replicas can drift

*Recall · AE-205: a tag can move; a digest names the content*

```text
# file: the registry, lab 3.1
TAG      DIGEST                SIGNED   EVALUATED   NOTE
1.2      sha256:7b8f160a707f   True     True        release 1.2, evaluated on the letter sets
latest   sha256:29f5af727354   False    False       nightly build, not evaluated
```

- **Storage address by tag.** `…/letters-s:1.2`: a replica started after a push loads other weights.
- **Storage address by digest.** `…/letters-s@sha256:7b8f…`: the evaluated, signed row, on every replica.

#### [day3#check-serving-operators] Two replicas, two answers

*Checkpoint*

**Question:** The letter assistant runs two replicas from an inference service whose weights are given by tag. After a node drain, clinicians report that the same letter is drafted in two different styles. Nobody applied a change. What is the most likely cause?

- A. The tag was moved, and the restarted replica resolved it to new weights
- B. The restarted replica was placed on a different device
- C. The operator created the new pod from an older template
- D. The route sends some clinicians to another service

#### [day3#lab-3-1] Weights from a registry, through an operator

Lab 3.1 · 25 min

Deploy the letter assistant through a serving operator with weights from the artefact registry, see a moved tag change what is served, and pin the weights by digest.

[Open in Colab](https://colab.research.google.com/github/SDAIAAcademy/ae-307/blob/main/labs/D3_1_deploy_small_open.ipynb)

- [ ] Read the registry: tags, digests, what was evaluated (4 min)
- [ ] Write the inference service with weights by tag (7 min)
- [ ] Read what the operator created (4 min)
- [ ] Move the tag and watch the service change (4 min)
- [ ] Pin the weights by digest and prove the tag no longer matters (6 min)
- [ ] ✱ Stretch: An admission policy that refuses weights by tag

### Session 2: Why processor load is the wrong signal

#### [day3#s2] Why processor load is the wrong signal

*Session 2*

- Explain why processor load does not track the load of an inference engine
- Configure autoscaling on an engine metric with the autoscaler's own formula
- Compare policies by minutes over objective and replica-hours

Course map: Day 3 of 4, session 2 of 4

#### [day3#the-autoscaler-has-one-rule] The autoscaler has one rule, and it believes its metric

*Horizontal autoscaling*

```text
# file: every 15 seconds
desired replicas = ceil( current replicas × metric / target )
```

- **Tolerance.** No change while metric / target is within 10% of 1.
- **Scale-down window.** The highest recommendation of the last 5 minutes wins.
- **Bounds.** A minimum and a maximum replica count.

> **Everything else is the metric.** A metric that does not move with the load gives a rule that does not move with the load.

#### [day3#processor-load-stops-at-55-percent] Processor load stops at 55% while 5,000 requests wait

*The letter assistant's morning on two replicas*

| Through the morning | Requests a minute | Processor load | Waiting | 95th percentile, time to first token |
| --- | --- | --- | --- | --- |
| start | 10 | 22% | 0 | 0.5 s |
| first rise | 26 | 55% | 0 | 0.6 s |
| mid-morning | 76 | 55% | 1,046 | 27 min |
| late morning | 55 | 55% | 5,447 | 2 h 20 min |

> **Why.** The engine's work is on the accelerator. Its processor load is one busy loop, as busy at half load as at ten times the load.

#### [day3#scaling-on-processor-load-fails-both-ways] Scaling on processor load fails in both directions

*The platform default, and the usual repair*

- **Target 60%.** The signal never passes 55%, so the ratio never passes 0.92. The rule says "no change" all morning. **251** minutes over objective · **12** replica-hours
- **Target 40%.** The signal says "busy" from a third of capacity. The pool climbs to its maximum of eight and stays. **0** minutes over objective · **42.2** replica-hours

> **Lowering the target does not repair a signal.** It turns the autoscaler into a fixed pool at the maximum.

#### [day3#an-empty-queue-says-nothing-about-headroom] The queue sees overload and is blind to headroom

*Scaling on waiting requests*

```text
# file: queue depth, target 1 per replica
REPLICAS   WAITING   P95 TTFT S
8          0         0.6
8          0         0.6
2          0         42.4
8          27        33.0
8          5         0.7
8          0         0.6
```

- Eight replicas, nothing waits: the metric is **0**.
- The rule answers "the minimum will do".
- Five minutes later the pool drops to two, **in the middle of the peak**.
- Requests wait half a minute or more; each new replica needs 45 seconds.

Lab 3.2: 108 minutes over objective, 35.8 replica-hours, 60 scale-downs.

#### [day3#requests-in-flight-measure-how-full-a-replica-is] Requests in flight measure how full a replica is

*Waiting plus running, per replica*

| Policy, same morning | Minutes over objective | Replica-hours | Requests within objective |
| --- | --- | --- | --- |
| fixed pool of 2 | 251 | 12.0 | 12.0% |
| processor load, target 60% | 251 | 12.0 | 12.0% |
| processor load, target 40% | 0 | 42.2 | 100% |
| queue depth, target 1 | 108 | 35.8 | 84.5% |
| requests in flight, target 9 of 12 | 5 | 28.1 | 99.8% |

> **The gap pays for the cold start.** A target of 9 on a replica that serves 12 leaves a quarter free while a new replica arrives.

#### [day3#thirty-in-flight-on-two-replicas] 30 requests in flight on 2 replicas: the rule asks for 4, then holds

*The rule with the right metric*

```text
# file: target 9 in flight per replica
2 replicas, 30 in flight: 15 each    ceil(2 × 15 ÷ 9)  = ceil(3.33) = 4
4 replicas, 30 in flight: 7.5 each   ratio 0.83, outside 10%: ceil(3.33) = 4
4 replicas, 34 in flight: 8.5 each   ratio 0.94, inside 10%: no change
```

The pool settles where each replica holds a little under 9, and moves again only when the load moves by more than a tenth.

#### [day3#give-keda-the-total] Give KEDA the total in flight; it divides by the threshold

*Writing the trigger*

```yaml
# file: ScaledObject trigger (part)
- type: prometheus
  metadata:
    serverAddress: http://prometheus.monitoring:9090
    query: sum(engine_requests_waiting{namespace="letters"}) + sum(engine_requests_running{namespace="letters"})
    threshold: "9"
```

- The default metric type is an average value: replicas = total ÷ threshold.
- A query that returns the **average** per replica gives ceil(average ÷ 9): one or two replicas, whatever the load.

#### [day3#scale-up-fast-and-down-slowly] Scale up fast and down slowly: the behaviour block sets both rates

*Rates of change*

```yaml
# file: the defaults
behavior:
  scaleUp:
    stabilizationWindowSeconds: 0
    policies:
    - {type: Percent, value: 100, periodSeconds: 15}
    - {type: Pods, value: 4, periodSeconds: 15}
    selectPolicy: Max
  scaleDown:
    stabilizationWindowSeconds: 300
    policies:
    - {type: Percent, value: 100, periodSeconds: 15}
```

- Up: double, or add 4, every 15 seconds, whichever is more.
- Down: after 5 minutes of lower advice, as far as it says.
- A down policy of one replica a minute would turn the queue-depth run's fall from 8 to 2 into a slope.

#### [day3#the-autoscaler-sees-the-load-late] From a rise in load to a new replica answering takes up to a minute and a half

*Delays in the loop*

| Item | Value |
| --- | --- |
| gauge scraped | up to 30 s |
| autoscaler's period | up to 15 s |
| new replica, weights cached | 45 s |

> **The headroom in the target** must carry the rise for that long.

#### [day3#check-autoscaling-signal] A scaler that never scales

*Checkpoint*

**Question:** An inference service is autoscaled on processor utilisation with a target of 70%. At the daily peak, time to first token passes 30 seconds and the replica count has not changed. What do you look at first?

- A. The scale-down window, in case it holds the count
- B. The maximum replica count
- C. Whether the node group can add accelerator nodes
- D. The metric's value at the peak, against its target

#### [day3#lab-3-2] Three autoscaling signals, one morning

Lab 3.2 · 25 min

Replay the recorded morning against the letter assistant autoscaled on processor load, on queue depth and on requests in flight, and compare minutes over the time-to-first-token objective and replica-hours.

[Open in Colab](https://colab.research.google.com/github/SDAIAAcademy/ae-307/blob/main/labs/D3_2_autoscale_processor_load.ipynb)

- [ ] Replay the morning on a fixed pool of two replicas (4 min)
- [ ] Autoscale on processor load and read what the signal saw (6 min)
- [ ] Autoscale on queue depth against the same trace (5 min)
- [ ] Read the minutes still lost and say why (4 min)
- [ ] Scale on requests in flight and compare the policies (6 min)
- [ ] ✱ Stretch: A longer scale-down window for the queue policy

### Session 3: Scale to zero and cold start

#### [day3#s3] Scale to zero and cold start

*Session 3*

- Break a cold start into its phases and measure each
- Show what cached weights change and what they do not
- Choose a minimum replica count from measured cost and delay

Course map: Day 3 of 4, session 3 of 4

#### [day3#a-cold-start-has-five-phases] A cold start is mostly 15 GB crossing the network

*One new replica, weights not on the node*

| Item | Value |
| --- | --- |
| schedule, claim a device | 2.0 s |
| engine image (cached) | 0.5 s |
| pull the weights | 126.7 s |
| load into device memory | 27.6 s |
| warm up, pass readiness | 14.0 s |

> **170.8 seconds** before the replica answers its first request. The objective is 2.

#### [day3#pull-time-is-size-over-the-slowest-link] Pull time is the artefact's size over the slowest link on its way

*The largest phase, worked*

| Slowest link | 15 GB takes |
| --- | --- |
| the registry at 120 MB/s, as in the lab | 125 s |
| a registry mirror on the site at 1 GB/s | 15 s |
| a node's disk written at 500 MB/s | 30 s |

- A faster registry helps until the next link is the slowest.
- Eight nodes pulling at the morning rise share the registry: an eighth each.

#### [day3#cached-weights-remove-the-pull-and-nothing-else] Cached weights remove the pull, and nothing else

*The same start on a node that holds the weights*

**170.8 s → 45.1 s** cold start, weights not cached and cached

- Weights are an image: the node's **image cache** keeps them.
- A platform can **pre-pull** them to every accelerator node.
- Loading 15 GB into device memory stays: **27.6 s**.
- Warm-up and readiness stay: **14 s**.

> **The floor is 45 seconds** for this model on this device: more than twenty times the objective.

#### [day3#pre-pull-and-keep-the-cache] Pre-pull the weights to accelerator nodes, and size the disk so they stay

*Keeping weights on the node*

- A DaemonSet whose init container uses the weights image pulls it onto each matching node, new nodes included.
- The kubelet removes images no container uses once its disk passes 85% full, down to 80%.
- A node the node autoscaler just added starts empty: its pre-pull races the first replica.

#### [day3#scale-to-zero-charges-the-next-user] Scale to zero saves replica-hours and charges the next user the cold start

*Minimum replica count 0*

```yaml
# file: ScaledObject (KEDA)
spec:
  scaleTargetRef:
    name: letters-predictor
  minReplicaCount: 0
  maxReplicaCount: 8
  cooldownPeriod: 300
```

- The last replica goes after the **cool-down** with nothing in flight.
- The next request **wakes** the service and waits the whole cold start.
- The saving depends on how long the gaps between requests are.

#### [day3#a-request-at-zero-waits-somewhere] A request at zero replicas is held, and every timeout on its path must outlast the cold start

*Waking from zero*

1. **Client** timeout over 60 s?
2. **Gateway** route timeout over 60 s?
3. **Holder** an activator queues it and wakes the service
4. **Replica** ready after 45 s

> **A 30-second timeout anywhere** turns every cold start into an error for the user.

#### [day3#letters-night-is-never-idle-for-long] A service that is never idle for five minutes saves nothing at zero

*The letter assistant from midnight to morning: 279 requests in six hours*

| Policy | Replica-hours | Cold starts | Requests that waited over 2 s | Longest wait |
| --- | --- | --- | --- | --- |
| one warm replica | 6.00 | 0 | 0 | 0.5 s |
| scale to zero, cool-down 300 s | 5.87 | 5 | 8 | 72.8 s |
| scale to zero, cool-down 60 s | 4.11 | 78 | 121 | 75.4 s |

> **The decision for finance.** At best 1.89 of 6 replica-hours saved, and 121 of 279 clinicians wait about 45 seconds for a draft. The letter assistant keeps one warm replica.

#### [day3#estimate-zero-from-the-gaps] Only gaps longer than the cool-down save anything, and each of them costs a cold start

*Before you replay*

```text
# file: 279 requests in 6 hours, arriving at random
mean gap         = 21,600 s ÷ 279 = 77 s
share over 300 s = e^(−300 ÷ 77) ≈ 2%      → about 6 gaps
saved            ≈ 6 gaps × 77 s ≈ 0.13 replica-hours
```

The replay measured 5 cold starts and 0.13 replica-hours saved.

#### [day3#a-minimum-by-the-clock] Raise the minimum before a rise you know is coming

*Known rises, known quiet*

```yaml
# file: ScaledObject triggers (part)
- type: cron
  metadata:
    timezone: Etc/GMT-3
    start: 30 6 * * 0-4
    end: 0 15 * * 0-4
    desiredReplicas: "4"
- type: prometheus
  metadata: {…, threshold: "9"}
```

- The autoscaler takes the highest trigger: at least 4 replicas from 06:30 on working days.
- The first letters of the day meet warm replicas.
- The price: four replicas from 06:30, even on a quiet day.

#### [day3#check-cold-start] Where the seconds are

*Checkpoint*

**Question:** A new replica of a 15 GB model takes about three minutes to become ready on a node that has never served it, and about 45 seconds on a node that has. The team wants under 20 seconds. Which change can get there?

- A. Pre-pull the weights to every accelerator node
- B. Keep a replica warm, or serve a smaller model that loads faster
- C. A shorter cool-down period
- D. A faster registry for the engine image

#### [day3#lab-3-3] Cold start and the minimum replica count

Lab 3.3 · 25 min

Measure the letter assistant's cold start with and without cached weights, replay the night with scale to zero and with one warm replica, and choose the minimum replica count.

[Open in Colab](https://colab.research.google.com/github/SDAIAAcademy/ae-307/blob/main/labs/D3_3_measure_cold_start.ipynb)

- [ ] Measure the cold start phase by phase, weights not cached (5 min)
- [ ] Measure again with weights cached on the node (4 min)
- [ ] Replay the night with scale to zero (6 min)
- [ ] Replay with one warm replica and compare (5 min)
- [ ] Choose the minimum replica count and write the reason (5 min)
- [ ] ✱ Stretch: A longer cool-down before scaling to zero

### Session 4: Node scaling by accelerator type

#### [day3#s4] Node scaling by accelerator type

*Session 4*

- Explain how pending pods drive node scale-up by accelerator type
- Simulate node scaling and compute idle accelerator-hours
- Choose a scale-down delay from pending time and idle hours

Course map: Day 3 of 4, session 4 of 4

#### [day3#replicas-need-devices-devices-come-with-nodes] Replicas need devices, and devices come with nodes that take minutes

*Under the replica autoscaler*

1. **Replica autoscaler** asks for one more replica
2. **Pending pod** no free device of the kind it claims
3. **Node autoscaler** picks a node group that would fit it
4. **New node** 4 to 7 minutes, then the cold start

> **A fixed fleet sized for the peak never waits.** On the platform's day it is idle for 288 of 432 accelerator-hours: two thirds.

#### [day3#the-node-autoscaler-simulates-pending-pods] Every 10 seconds the node autoscaler asks which new node would let a pending pod run

*How a node group is chosen*

1. **Pending pods** found by the scan
2. **Template node** one per group: labels, devices, taints
3. **Simulate** would the scheduler place the pod there?
4. **Expander** picks among the groups that fit

> **A group no pending pod fits is never grown;** a group whose template is wrong is grown for nothing.

#### [day3#least-waste-counts-processors-and-memory] Choose the expander with accelerators in mind: least waste counts processors and memory

*The expander*

| Expander | Picks the group that | For accelerator nodes |
| --- | --- | --- |
| least-waste | leaves the least idle processor, then memory | does not see idle devices |
| most-pods | places the most pending pods | helps when selectors narrow the choice |
| priority | has the highest priority the platform set | large-device group first for serving |
| price | costs least, on some clouds only | depends on the provider |

Expanders chain: `priority,least-waste` settles the priority's ties by waste.

#### [day3#one-device-is-not-enough-to-choose-a-node-group] A pod that asks for "one device" gets the cheapest node, not the right one

*Two node groups: four large devices, or two small ones*

```text
# file: events from the morning rise, lab 3.4
MINUTE   EVENT           GROUP
420      scale up by 1   s24-x2
421      scale up by 1   s24-x2
422      scale up by 1   s24-x2
423      scale up by 1   s24-x2
424      node ready      s24-x2
```

- The letter assistant's replicas need the **large** device.
- The expander counted devices and grew the group with the **smallest** node.
- The replicas stayed pending: a small device cannot hold them.

> **1,680 device-minutes pending** for large devices in one day, and 63 nodes of the wrong type bought.

#### [day3#scaling-by-type-trades-idle-hours-for-waiting] Scaling by type trades idle hours for minutes of waiting

*The same day, three fleets*

| Fleet | Accelerator-hours paid | Idle | Pending device-minutes |
| --- | --- | --- | --- |
| fixed, sized for the peak | 432.0 | 288.3 | 0 |
| autoscaled, type ignored | 201.7 | 86.5 | 1,704 |
| autoscaled by type | 184.8 | 42.1 | 58 |

> **The 58 minutes are the price of not owning the peak.** A large node takes seven minutes to arrive, and pods wait while it does.

#### [day3#when-an-accelerator-node-may-go] An accelerator node goes when its devices are under half requested for ten minutes and its pods can move

*The other direction*

| Setting | Default | In Lab 3.4 |
| --- | --- | --- |
| scale-down-gpu-utilization-threshold | 0.5 | devices, not processors |
| scale-down-unneeded-time | 10 min | the scale-down delay |
| scale-down-delay-after-add | 10 min | not modelled |

A node stays while a pod on it cannot move: no controller, local storage, a disruption budget at its limit, or `safe-to-evict: "false"`.

#### [day3#the-scale-down-delay-has-a-knee] The scale-down delay has a knee; choose it from two numbers

*How long an unneeded node stays*

| Delay, minutes | Idle accelerator-hours | Pending device-minutes | Scale-ups |
| --- | --- | --- | --- |
| 0 | 31.5 | 134 | 27 |
| 5 | 37.9 | 86 | 15 |
| 10 | 42.1 | 58 | 8 |
| 20 | 47.0 | 42 | 4 |
| 60 | 61.7 | 38 | 3 |

> **Past 20 minutes,** more delay buys idle hours and no shorter waits. What is left is the first rise of the day.

#### [day3#placeholder-pods-keep-a-node-warm] Placeholder pods at negative priority hold a node that a real replica takes at once

*A warm node without a warm replica*

```yaml
# file: placeholder (part)
kind: PriorityClass
metadata:
  name: overprovisioning
value: -10
---
kind: Deployment
spec:
  replicas: 1
  template:
    spec:
      priorityClassName: overprovisioning
      containers:
      - name: pause
        image: registry.k8s.io/pause:3.10
```

- The placeholder claims the same device as a replica, so it holds the right kind of node.
- A pending replica evicts it and starts at once.
- The evicted placeholder is pending, so the next node is bought.

#### [day3#nodes-chosen-per-pod-without-groups] A provisioner without node groups launches the machine type the pending pods need

*Another design*

|  | Node groups | Provisioner (Karpenter) |
| --- | --- | --- |
| The platform declares | groups, each one machine type | a pool with requirements: device family, zone, capacity type |
| Scale-up | grows the group the expander picks | launches a type that fits the pods |
| Scale-down | removes an unneeded node | also replaces nodes with cheaper ones |

Either way the request must name the device: it is what the choice is made from.

#### [day3#check-node-scaling] Nodes arrive, pods stay pending

*Checkpoint*

**Question:** Replicas that need a 48 GiB device are pending. The node autoscaler adds nodes, the nodes become ready, and the replicas are still pending. The new nodes carry 24 GiB devices. What do you change?

- A. Raise the maximum size of the node group that grew
- B. Lengthen the scale-down delay
- C. Make the request say which device it needs, so the autoscaler can pick the group
- D. Raise the maximum replica count of the service

#### [day3#lab-3-4] Node scale-up by accelerator type

Lab 3.4 · 25 min

Simulate a day of pending accelerator pods against a fixed fleet, an autoscaler that ignores device type and one that scales by type, and compute idle accelerator-hours and pending time.

[Open in Colab](https://colab.research.google.com/github/SDAIAAcademy/ae-307/blob/main/labs/D3_4_simulate_node_scale.ipynb)

- [ ] Read the day's demand by type and the node groups (4 min)
- [ ] Size a fixed fleet for the peak and compute idle accelerator-hours (5 min)
- [ ] Autoscale with an expander that ignores accelerator type (5 min)
- [ ] Autoscale by type and compare pending time and idle hours (6 min)
- [ ] Choose a scale-down delay from the two numbers (5 min)
- [ ] ✱ Stretch: A warm minimum of one large node

#### [day3#day-3-recap] Three things to keep

*Day 3 recap*

- **Pin what you serve.** One resource for the service; weights from the registry, by digest, tied to their evaluation.
- **Scale on how full a replica is.** Plot the metric against what users feel before tuning anything. Leave headroom for the cold start.
- **Count the seconds and the idle hours.** Cold start sets the floor for zero; device type and delay set what nodes cost.

#### [day3#tomorrow-routing-and-cost] Route, size and cost

*Tomorrow · Day 4*

Enough replicas are not enough if requests go to the wrong one. Tomorrow you compare round robin with a gateway that reads each replica's queue and cache, decide which tenant gives up a device at the morning peak, then size the letter assistant's accelerators from memory and price them three ways.
