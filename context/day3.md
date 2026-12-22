---
course: "Container Orchestration and Cloud Infrastructure for AI Workloads"
code: "AE-307"
version: "2027.5.0"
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

**Question:** Three queues share a cohort, with no borrowing limit and no preemption. The smallest team waits as long as with no queues. What is missing?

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

*Serving a model by hand*

- **Deployment.** The engine that runs the model, its claim, its probes.
- **Service.** A stable name in front of the replicas.
- **Route.** The address clients call, at the cluster's gateway.

> **Three files repeat the same names.** One edit, and the route points at nothing.

#### [day3#an-operator-derives-them-from-one-resource] One resource can describe the whole service

*One file in place of three*

```yaml
# file: InferenceService (part)
kind: InferenceService
metadata: {name: letters, namespace: letters}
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

- A custom resource is an added kind of object. This one states intent: model, replicas, device.
- An operator creates the three objects from it, and repairs them.

#### [day3#one-resource-two-sets-of-children] The operator has two modes, which create different objects

*What the operator creates*

| Mode | Creates | Fits |
| --- | --- | --- |
| Standard | a Deployment, a Service, a route | language models on accelerators |
| Knative | a Knative Service and its revisions | models that start in seconds |

The course uses the standard mode.

#### [day3#the-controller-puts-hand-edits-back] Someone edits the deployment by hand. How does the operator notice?

*Asked for, and running*

1. **Watch** the resource and its children
2. **Compare** asked for against running
3. **Act** create, update or delete a child
4. **Report** readiness, in its status

> This loop is called reconciliation. **Change the resource, not its children:** a hand edit is undone.

#### [day3#the-platform-owns-the-runtime] The tenant names a model format; this file names the engine

*From a format to an engine*

```yaml
# file: ClusterServingRuntime (part)
kind: ClusterServingRuntime
metadata: {name: platform-llm}
spec:
  supportedModelFormats:
  - name: huggingface
    autoSelect: true
    priority: 2
  containers:
  - name: kserve-container
    image: registry…/engine@sha256:…
```

- The platform owns it: a serving runtime maps a format to an engine image.
- If two match, the higher priority wins.
- An engine upgrade is one change for every tenant.

#### [day3#tenants-get-the-resource-not-its-children] What may a tenant write, and what may it only read?

*Rights that match the design*

| Object | Tenant | Platform |
| --- | --- | --- |
| The team's InferenceService | create, update, delete | all |
| Deployments, Services, pods, routes | read, and logs | through the operator |
| Runtimes, the gateway | none | all |

> **Otherwise** tenants and the operator undo each other's changes.

#### [day3#weights-travel-as-registry-artefacts] Weights travel beside the engine, not inside it

*Where the weights come from*

1. **Registry** weights pushed as an image, signed
2. **Node** pulls and caches them once
3. **Pod** the engine reads them from a mounted path

- **One supply chain.** The same signatures, scanning and access rules as container images.
- **Two lifecycles.** A new model leaves the engine image unchanged.

#### [day3#three-ways-weights-reach-a-pod] What does each way cost when a replica starts?

*Three ways in*

| Way | On each start | Watch for |
| --- | --- | --- |
| Download from object storage or a model hub | all 15 GB, every time | the hub's limits |
| Mount a shared volume | read over the network | who may write it |
| Pull an image from the registry | nothing, if the node has it | disk on every node |

#### [day3#a-tag-is-a-name-a-digest-is-the-content] Somebody pushes new weights under the same name. What do the replicas serve?

*Name or content*

> **Recap.** A tag is a name that can move; a digest is computed from the content.

```text
# file: the registry, lab 3.1 (part)
TAG      DIGEST                SIGNED   EVALUATED
1.2      sha256:7b8f160a707f   True     True
latest   sha256:29f5af727354   False    False
```

- **Address by tag.** `letters-s:1.2`: after a push, a new replica loads other weights.
- **Address by digest.** `letters-s@sha256:7b8f…`: the evaluated weights, on every replica.

#### [day3#check-serving-operators] Two replicas, two answers

*Checkpoint*

**Question:** Two replicas get their weights by tag. After a node drain, the same letter is drafted in two styles. Nobody applied a change. What is the most likely cause?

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

#### [day3#the-autoscaler-has-one-rule] The autoscaler sets the replica count by one rule

*Counting replicas*

```text
# file: every 15 seconds
desired replicas = ceil( current replicas × metric / target )
```

- **Tolerance.** No change within 10% of the target.
- **Scale-down window.** The highest advice of the last 5 minutes wins.
- **Bounds.** A minimum and a maximum.

> **Everything else is the metric.** The rule believes it.

#### [day3#processor-load-stops-at-55-percent] The load grows sevenfold. How many requests end up waiting?

*One morning on two replicas*

| Morning | Requests a minute | Processor load | Waiting | First token, 95th percentile |
| --- | --- | --- | --- | --- |
| start | 10 | 22% | 0 | 0.5 s |
| first rise | 26 | 55% | 0 | 0.6 s |
| mid-morning | 76 | 55% | 1,046 | 27 min |
| late morning | 55 | 55% | 5,447 | 2 h 20 min |

95th percentile: 19 requests in 20 were faster.

> **The work is on the accelerator.** On the processor the engine runs one busy loop, whatever the load.

#### [day3#scaling-on-processor-load-fails-both-ways] The signal stops at 55%. Which target would you set?

*Choosing a target*

- **Target 60%.** No change all morning. **251** minutes over objective, **12** replica-hours.
- **Target 40%.** Eight replicas, and they stay. **0** minutes over objective, **42.2** replica-hours.

A minute is over objective when its 95th percentile passes 2 seconds.

> **A lower target does not repair a signal.** It makes a fixed pool.

#### [day3#an-empty-queue-says-nothing-about-headroom] Would waiting requests be a better signal?

*Another signal*

- Eight replicas, nothing waits: the metric is **0**.
- The rule answers "the minimum will do", **in the middle of the peak**.
- An empty queue looks the same at 30% load and at 95%.

```text
# file: target 1 waiting per replica
REPLICAS   WAITING   P95 TTFT S
8          0         0.6
8          0         0.6
2          0         42.4
8          27        33.0
8          5         0.7
8          0         0.6
```

Lab 3.2: 108 minutes over objective, 60 scale-downs.

#### [day3#requests-in-flight-measure-how-full-a-replica-is] What would tell you how full a replica is?

*A fifth policy*

Requests in flight: those waiting plus those running.

| Policy, same morning | Minutes over objective | Replica-hours | Requests in time |
| --- | --- | --- | --- |
| processor load, 60%, or a fixed 2 | 251 | 12.0 | 12.0% |
| processor load, 40% | 0 | 42.2 | 100% |
| waiting requests, 1 | 108 | 35.8 | 84.5% |
| in flight, 9 | 5 | 28.1 | 99.8% |

> **Headroom** is capacity kept free for a rise: a replica serves 12, the target is 9.

#### [day3#thirty-in-flight-on-two-replicas] Two replicas hold 30. What does the rule ask for?

*Target: 9 in flight each*

| Replicas, in flight | Each | The rule |
| --- | --- | --- |
| 2 replicas, 30 | 15 | ceil(2 × 15 ÷ 9) = **4** |
| 4 replicas, 30 | 7.5 | ratio 0.83, outside 10%: ceil(3.33) = **4** |
| 4 replicas, 34 | 8.5 | ratio 0.94, inside 10%: **no change** |

The pool settles a little under 9 each.

#### [day3#give-keda-the-total] KEDA feeds the autoscaler: the total, or the average?

*Writing the trigger*

```yaml
# file: ScaledObject trigger (part)
- type: prometheus
  metadata:
    serverAddress: http://prometheus.monitoring:9090
    query: sum(engine_requests_waiting{namespace="letters"}) + sum(engine_requests_running{namespace="letters"})
    threshold: "9"
```

- **The total.** KEDA divides it: replicas = total ÷ threshold.
- An **average** per replica would give one or two replicas, whatever the load.

#### [day3#scale-up-fast-and-down-slowly] How fast may the pool grow, and how fast may it shrink?

*Rates of change*

```yaml
# file: the defaults (part)
behavior:
  scaleUp:
    stabilizationWindowSeconds: 0
    policies:
    - {type: Percent, value: 100, periodSeconds: 15}
    - {type: Pods, value: 4, periodSeconds: 15}
    selectPolicy: Max
  scaleDown:
    stabilizationWindowSeconds: 300
```

- Up: double, or add 4, every 15 seconds.
- Down: after 5 minutes of lower advice, all the way.
- Removing at most one replica a minute makes the fall gradual.

#### [day3#the-autoscaler-sees-the-load-late] The load rises. How long until a new replica answers?

*Delays in the loop*

| Item | Value |
| --- | --- |
| metric scraped | up to 30 s |
| autoscaler's period | up to 15 s |
| new replica, weights already on the node | 45 s |

> **Up to a minute and a half.** The last part is the cold start: from no pod to the first answer.

#### [day3#check-autoscaling-signal] A scaler that never scales

*Checkpoint*

**Question:** A service scales on processor utilisation, target 70%. At the peak, first tokens take 30 seconds and the pool still has 2 of 8 allowed replicas. What do you check first?

- A. The scale-down window, in case it holds the count
- B. The maximum replica count
- C. Whether the cluster can add accelerator nodes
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

#### [day3#a-cold-start-has-five-phases] A cold start has five phases. Which one is the longest?

*One new replica, no weights on the node*

| Item | Value |
| --- | --- |
| schedule, claim a device | 2.0 s |
| engine image (cached) | 0.5 s |
| pull the weights | 126.7 s |
| load into device memory | 27.6 s |
| warm up, pass readiness | 14.0 s |

> **170.8 seconds,** mostly 15 GB crossing the network.

#### [day3#pull-time-is-size-over-the-slowest-link] Pull time is size over the slowest link

*The largest phase, worked*

| Slowest link | 15 GB takes |
| --- | --- |
| the lab's registry at 120 MB/s | 125 s |
| a node's disk at 500 MB/s | 30 s |
| a mirror on site at 1 GB/s | 15 s |

A faster registry helps until the next link is the slowest.

Eight nodes pulling at once get an eighth each.

#### [day3#cached-weights-remove-the-pull-and-nothing-else] Which phases are left when the weights are already there?

*The same start again*

- The pull is gone: the node's **image cache** has the weights.
- Loading into device memory stays: **27.6 s**.
- Warm-up and readiness stay: **14 s**.

**170.8 s → 45.1 s** still more than twenty times the objective

#### [day3#pre-pull-and-keep-the-cache] How do the weights get onto every accelerator node, and stay there?

*Keeping weights on the node*

- **Get there:** a DaemonSet, one pod on every accelerator node, pulls them early.
- **Stay there:** a node deletes unused images once its disk is 85% full.
- On a new node, the pre-pull races the first replica.

#### [day3#scale-to-zero-charges-the-next-user] With scale to zero, an idle service keeps no replica. Who pays?

*Minimum zero*

```yaml
# file: ScaledObject (KEDA)
spec:
  scaleTargetRef:
    name: letters-predictor
  minReplicaCount: 0
  maxReplicaCount: 8
  cooldownPeriod: 300
```

- After the cool-down, a set time with no requests, the last replica goes.
- The next user waits the whole cold start.
- The saving depends on the gaps between requests.

#### [day3#a-request-at-zero-waits-somewhere] A request arrives and no replica exists. Where does it wait?

*Waking from zero*

1. **Client** sends and waits
2. **Gateway** passes it on
3. **Holder** keeps it and wakes the service
4. **Replica** ready after 45 s

> **Every timeout on the path** must outlast the cold start.

#### [day3#letters-night-is-never-idle-for-long] 279 requests in six hours. Would zero replicas save money?

*The letter assistant at night*

| Policy | Replica-hours | Cold starts | Waited over 2 s | Longest wait |
| --- | --- | --- | --- | --- |
| one warm replica | 6.00 | 0 | 0 | 0.5 s |
| zero, cool-down 300 s | 5.87 | 5 | 8 | 72.8 s |
| zero, cool-down 60 s | 4.11 | 78 | 121 | 75.4 s |

> **Keep one warm replica.** At best, 1.89 replica-hours saved and 121 users waiting.

#### [day3#estimate-zero-from-the-gaps] Could you have estimated the saving before the replay?

*The same night on paper, cool-down 300 s*

| If requests arrive at random |  |  |
| --- | --- | --- |
| Mean gap | 21,600 s ÷ 279 | 77 s |
| Gaps over 300 s | e^(−300 ÷ 77) | 2%, about 6 gaps |
| Saved | 6 × 77 s | 0.13 replica-hours |

**Yes.** The replay saved the same 0.13.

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

- The highest trigger wins: at least 4 from 06:30.
- The first letters of the day meet warm replicas.
- The price: four, even on a quiet day.

#### [day3#check-cold-start] Where the seconds are

*Checkpoint*

**Question:** A new replica is ready in about three minutes on a node that has never served the model, and in 45 seconds on one that has. The team wants under 20. Which change can get there?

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

#### [day3#replicas-need-devices-devices-come-with-nodes] One more replica: where does its device come from?

*When no device is free*

1. **Pending pod** no free device of the kind it claims
2. **Node autoscaler** adds nodes for pending pods
3. **New node** 4 to 7 minutes, then the cold start

> **A fixed fleet sized for the peak never waits.** It idles two thirds of the day.

#### [day3#the-node-autoscaler-simulates-pending-pods] Nodes come in node groups, each of one machine type. Which group grows?

*Which kind of node to add*

1. **Template** one per group: labels, devices, taints
2. **Simulate** would the pending pod fit there?
3. **Expander** the rule that picks among groups that fit

> **A wrong template** grows a group for nothing.

#### [day3#least-waste-counts-processors-and-memory] Which expander suits accelerator nodes?

*Two groups fit the pod*

| Expander | Picks the group that | For accelerators |
| --- | --- | --- |
| least-waste | leaves the least idle processor, then memory | does not see idle devices |
| most-pods | places the most pending pods | helps if selectors narrow the choice |
| price | costs least, on some clouds | depends on the provider |
| priority | the platform ranked highest | large devices first, for serving |

#### [day3#one-device-is-not-enough-to-choose-a-node-group] A pod asks for "one device". Which nodes arrive?

*One group with large devices, one with small*

```text
# file: events, lab 3.4
MINUTE   EVENT           GROUP
420      scale up by 1   s24-x2
421      scale up by 1   s24-x2
…
424      node ready      s24-x2
```

- The expander grew the group with the **smallest** node.
- The replicas need large devices, so they stay pending.

> **In one day:** 1,680 device-minutes pending, 63 wrong nodes.

#### [day3#scaling-by-type-trades-idle-hours-for-waiting] What changes when the request names the device type?

*The same day*

| Fleet | Accelerator-hours paid | Idle | Pending device-minutes |
| --- | --- | --- | --- |
| fixed, sized for the peak | 432.0 | 288.3 | 0 |
| autoscaled, type ignored | 201.7 | 86.5 | 1,704 |
| autoscaled by type | 184.8 | 42.1 | 58 |

> **The 58 minutes** are the price of not owning the peak.

#### [day3#when-an-accelerator-node-may-go] When may an accelerator node go?

*The other direction*

- Pods request **under half** of its devices: `scale-down-gpu-utilization-threshold`, 0.5.
- That has lasted **10 minutes**: `scale-down-unneeded-time`.
- Its pods **can move**. One with no controller, or marked `safe-to-evict: "false"`, holds it.

> **A forgotten debugging pod** can keep an expensive node all night.

#### [day3#the-scale-down-delay-has-a-knee] How long should the platform keep a node nobody needs?

*Removing nodes*

| Delay, minutes | Idle accelerator-hours | Pending device-minutes | Scale-ups |
| --- | --- | --- | --- |
| 0 | 31.5 | 134 | 27 |
| 5 | 37.9 | 86 | 15 |
| 10 | 42.1 | 58 | 8 |
| 20 | 47.0 | 42 | 4 |
| 60 | 61.7 | 38 | 3 |

> **Past 20 minutes,** more delay buys idle hours and hardly shorter waits.

#### [day3#placeholder-pods-keep-a-node-warm] Why would a platform run a pod that does nothing?

*Keeping a node warm*

```yaml
# file: placeholder (part)
kind: PriorityClass
metadata: {name: overprovisioning}
value: -10
---
kind: Deployment
spec:
  template:
    spec:
      priorityClassName: overprovisioning
      containers:
      - image: registry.k8s.io/pause:3.10
```

- The placeholder claims a device, so it holds a node.
- Its value is negative: a real replica evicts it.
- Now the placeholder is pending, so the next node is bought.

#### [day3#nodes-chosen-per-pod-without-groups] What if there were no node groups?

*Another design*

|  | Node groups | Provisioner (Karpenter) |
| --- | --- | --- |
| The platform declares | groups of one machine type | device family, zone |
| Scale-up | grows one group | launches a type that fits |
| Scale-down | removes an unneeded node | also swaps in cheaper ones |

Either way, the request must name the device.

#### [day3#check-node-scaling] Nodes arrive, pods stay pending

*Checkpoint*

**Question:** Replicas that need a 48 GiB device are pending. New nodes arrive, and the replicas still wait. The new nodes carry 24 GiB devices. What do you change?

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

- **Pin what you serve.** One resource for the service; weights by digest.
- **Scale on how full a replica is.** Leave headroom for the cold start.
- **Name the device.** Then the right node arrives.

#### [day3#tomorrow-routing-and-cost] Route, size and cost

*Tomorrow · Day 4*

Tomorrow you route requests, choose who gives up a device, and price the fleet.
