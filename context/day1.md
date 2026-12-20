---
course: "Container Orchestration and Cloud Infrastructure for AI Workloads"
code: "AE-307"
version: "2027.3.1"
deck: "day1"
day: 1
language: "en"
view: "trainee"
source: "https://sdaiaacademy.github.io/ae-307/slides/day1.html"
---

# Container Orchestration and Cloud Infrastructure for AI Workloads

## Day 1: Accelerators on a shared cluster

Devices as cluster resources: counted, claimed, shared, tainted and measured

#### [day1#title] Accelerators on a shared cluster

*SDAIA Academy · Container Orchestration and Cloud Infrastructure for AI Workloads*

Day 1: Devices as cluster resources: counted, claimed, shared, tainted and measured

AI Engineering Track · 4 teaching days + capstone day · 4 sessions · 4 labs · AE-307

#### [day1#four-days-one-platform] Four days on one shared platform, then a design review

*The week ahead*

- **Day 1 · Devices.** Ask for one, share it, empty it, measure it.
- **Day 2 · Turns.** Who may start, who waits, and where patient data may run.
- **Day 3 · Serving.** A model as a service that grows and shrinks with its load.
- **Day 4 · Routing and cost.** Which copy answers, who gives way, what it costs.

> **Day 5 · Capstone.** In pairs you repair a provided cluster and defend it, with tests as evidence.

#### [day1#authority-and-platform] One platform, shared by three teams

*The case study*

A fictional regional public health authority runs AI on eight accelerators: chips, such as GPUs, built for this work. Each team that shares them is a tenant. You are a platform engineer.

- **Imaging training team.** Long jobs, some with four workers, in bursts as the week starts.
- **Letter assistant.** Drafts patient letters in two languages. Clerks wait for the first word.
- **Indexing job.** Runs nightly over clinical records. Must finish before the clinics open.

#### [day1#emulator-and-real-cluster] The lab cluster is an emulator that accepts real files

*How the labs work*

- **Real files.** You write manifests: the YAML files that tell a cluster what to run. The emulator answers as `kubectl` would.
- **Simulated devices.** No accelerator and no model runs. Speeds come from a synthetic profile.
- **Measured decisions.** Every decision ends in a number: minutes waited, requests served in time, cost.

> **AI policy.** AI off for the supervised checks and Lab 4.3. In other labs an assistant may explain a manifest or an error; it does not write the configuration. In the capstone anything goes, and you defend it live.

#### [day1#setup-check] Run the setup check before the first lab

*Lab environment*

1. **Colab:** open `00_setup_check.ipynb` from the course page and run it. Nothing to install.
2. **Laptop:** clone the repository, then run these three lines.
3. Each lab starts from a **supplied state**. No lab needs an earlier one.

```bash
# file: terminal (laptop option)
cd ae-307/labs
uv sync
uv run jupyter lab
```

#### [day1#agenda] Accelerators on a shared cluster

*Today*

- **Session 1 · Why AI workloads strain a cluster**: Why accelerators break the assumptions a cluster makes about processors and memory, and what a count of devices cannot express
- **Session 2 · Requesting devices through resource claims**: Dynamic resource allocation: devices described by their driver, requested by class and selector, and allocated to a claim
- **Session 3 · Sharing and isolating devices**: Time-slicing, partitions, virtual devices and shared claims; what each isolates; device health as taints
- **Session 4 · Accelerator metrics**: Per-device metrics in a standard format, joined to pods and tenants; held is not used; labels carry no personal data

#### [day1#course-map] The course at a glance

*Container Orchestration and Cloud Infrastructure for AI Workloads*

### Session 1: Why AI workloads strain a cluster

#### [day1#s1] Why AI workloads strain a cluster

*Session 1*

- Explain why accelerators are scarce, whole and stateful resources on a cluster
- Distinguish the demands of training, interactive inference and batch jobs on one platform
- Show what a device request by count cannot express

Course map: Day 1 of 4, session 1 of 4

#### [day1#course-assumes] What this course assumes you know

*Refresher*

- A pod is one or more containers that run together. The scheduler places each pod on a node, one machine of the cluster.
- A deployment keeps identical pods running, its replicas. A probe tells the cluster when each is ready.
- A pod requests processor and memory; limits cap them. Each team's pods live in its own namespace.
- A model's weights are its learned numbers. Their memory is the parameter count times the bytes for each.

More depth: AE-205, AE-206.

#### [day1#clusters-assume-divisible-work] How does an accelerator differ from a processor?

*What the scheduler was built for*

|  | Processor and memory | Accelerator |
| --- | --- | --- |
| Unit | A thousandth of a core, a byte | A whole device |
| Supply | Hundreds per node | A handful per node |
| Kinds | Interchangeable | Different memory, model, health |
| Start | Seconds | Minutes, to load weights |
| Cost of idling | Small | The most expensive part sits still |

> **A cluster assumes work that divides.** Half an accelerator is something you must build.

#### [day1#three-workload-shapes] Training, interactive inference and batch pull in three directions

*Who wants the devices*

| Tenant | Shape | Needs | What hurts it |
| --- | --- | --- | --- |
| **Imaging training** | Hours, 1 to 4 devices | All its workers at once | A job half placed |
| **Letter assistant** | Seconds, steep morning peak | A first word within 2 seconds | A queue; a slow start |
| **Indexing job** | Nightly, pairs of devices | To finish before the clinics open | Devices still held by day jobs |

> **One platform, three measures:** wait per team, minutes over an objective, a deadline met.

#### [day1#a-device-plugin-counts] A pod asks for one device by count

*The classic request*

```yaml
# file: job.yaml (part)
containers:
- name: trainer
  resources:
    requests: {cpu: "4", memory: 24Gi}
    limits:
      sim.platform.example/gpu: 1
```

- The node's device plugin reports how many devices it has: 8.
- The scheduler subtracts 1 and places the pod. Which device? **Any free one.**
- How much device memory, which model, healthy or not: the request cannot say.

#### [day1#eight-devices-two-sizes] Eight devices of two sizes sit behind the number 8

*The lab cluster*

| Device | Model | Memory |
| --- | --- | --- |
| gpu-0, gpu-1, gpu-7 | S24 | 24 GiB |
| gpu-2 to gpu-6 | L48 | 48 GiB |

**3 of 8** devices cannot hold the imaging team's 30 GiB job

A count of one accepts any of the eight.

#### [day1#processors-serve-but-too-slowly] Could processors serve the letter assistant?

*Processor or accelerator*

The wait until the first word appears is the time to first token. The objective is 2 seconds.

| Item | Value |
| --- | --- |
| First token, processors | 13.9 to 16.2 s |
| First token, accelerator | 0.42 to 0.49 s |

> **They serve it; nobody would wait.** A whole letter on processors takes about 2.5 minutes.

Lab 1.1: three recorded requests, two synthetic engine profiles.

#### [day1#conformance-checklist-as-acceptance] A public checklist says what an AI-ready cluster must show

*What "done" means this week*

| Group | Examples of requirements |
| --- | --- |
| Accelerators | shared in a defined way |
| Scheduling | a job's workers start together; nodes are added when needed |
| Networking | requests routed by each replica's load |
| Observability | metrics for devices and services |
| Security | accelerators isolated between workloads |

**15** requirements in the Kubernetes AI conformance checklist for v1.37; 8 are marked MUST

> **Evidence, not promises.** Each line takes a status, notes and evidence: a test output or a document.

#### [day1#check-count-hides-size] The pod was scheduled and then failed

*Checkpoint*

**Question:** A node has four 24 GiB and four 48 GiB accelerators. A job that needs 40 GiB requests one device by count. It is scheduled, starts, and dies with a device out-of-memory error. What is the cause?

- A. The scheduler has a bug in its device choice
- B. The container's memory limit was set too low
- C. The request could not say which device it needed
- D. The node ran out of free accelerators

#### [day1#lab-1-1] A cluster with simulated accelerators

Lab 1.1 · 25 min

Bring up the lab cluster, deploy the letter assistant on processors, and watch a job that counts devices land on too small a device.

[Open in Colab](https://colab.research.google.com/github/SDAIAAcademy/ae-307/blob/main/labs/D1_1_create_single_node.ipynb)

- [ ] Bring the cluster up and read its node and its devices (4 min)
- [ ] Deploy the letter assistant on processors with a probe, requests and limits (8 min)
- [ ] Replay three letters on processors and on the accelerator profile (4 min)
- [ ] Request a device by count for a 30 GiB job and read why it fails (5 min)
- [ ] List the devices that fit and name what a count cannot say (4 min)
- [ ] ✱ Stretch: Request two devices by count and predict which two the job gets

### Session 2: Requesting devices through resource claims

#### [day1#s2] Requesting devices through resource claims

*Session 2*

- Read the devices a driver publishes and their attributes
- Write a device class and a claim template with a selector
- Read an allocation back from the status of a claim

Course map: Day 1 of 4, session 2 of 4

#### [day1#two-ways-to-ask] One way counts devices; the other describes them

*Two ways to request a device*

|  | Device plugin | Dynamic resource allocation (DRA) |
| --- | --- | --- |
| The node offers | A number | A list of devices, each described |
| The pod asks with | A count in `limits` | A claim: the properties it needs, and how many |
| Who chooses the device | The node agent, any free one | The scheduler, among those that match |
| Who shares it | Set once for the whole node | Pods that name the same claim |
| Where the result is | Only inside the container | In the claim's status |

#### [day1#four-objects-three-authors] Four objects lead from a device to a pod

*Who writes what*

1. **ResourceSlice** The driver, the vendor's software on the node, publishes each device
2. **DeviceClass** The platform team names a kind of device
3. **ResourceClaim** The tenant asks: class, properties, count
4. **Allocation** The scheduler picks and records it

> **Read it as a contract:** what exists, what may be asked for, what is needed, what was given.

#### [day1#what-the-driver-publishes] A device is a name, attributes and capacity

*The driver's side*

```yaml
# file: ResourceSlice (one device)
spec:
  driver: gpu.sim.platform.example
  nodeName: platform-lab-0
  pool: {name: platform-lab-0}
  devices:
  - name: gpu-2
    attributes:
      model: {string: L48}
      index: {int: 2}
    capacity:
      memory: {value: 48Gi}
```

- **Attributes** identify: model, index.
- **Capacity** measures: quantities you can compare.
- The scheduler sees these fields and nothing else.

#### [day1#a-selector-states-the-need] The tenant states its need in one expression

*The tenant's side*

```yaml
# file: ResourceClaimTemplate (part)
requests:
- name: accelerator
  exactly:
    deviceClassName: accelerator.platform.example
    selectors:
    - cel:
        expression: >-
          device.capacity["gpu.sim.platform.example"].memory
            .compareTo(quantity("40Gi")) >= 0
```

This is a selector: only devices that make it true can be allocated.

> **Ask for the property you need.** "At least 40Gi" survives a hardware change. "Model L48" does not.

#### [day1#template-or-claim] One device for each pod, or one device for several?

*How a pod gets its claim*

- **ResourceClaimTemplate.** From a claim template the cluster makes one claim per pod, and deletes it with the pod. **For:** training workers.
- **ResourceClaim.** Written once by hand. Every pod that names it gets the same device. **For:** replicas that share one device.

```yaml
# file: pod spec (part)
resourceClaims:
- name: accelerator
  resourceClaimTemplateName: large-accelerator   # or resourceClaimName
containers:
- name: trainer
  resources: {claims: [{name: accelerator}]}
```

#### [day1#the-allocation-is-in-the-status] The claim's status says which device, for which pod

*The scheduler's side*

```text
# file: kubectl get resourceclaims -n imaging-train
NAME                             STATE
finetune-…-accelerator   allocated,reserved

DEVICES                RESERVED FOR
platform-lab-0/gpu-2   pod/finetune-segmenter-hsjlj
```

- **Allocated:** a device is set aside for the claim.
- **Reserved:** a pod is using it.
- The 30 GiB job now runs on **gpu-2**, 48 GiB. An audit can read that without entering a container.

#### [day1#pending-can-be-the-policy-working] Three devices are free and two pods wait. Is that a fault?

*Reading a pending pod*

**2 of 6** pods wait; each asked for one device of at least 40Gi

```text
# file: pod message
0/1 nodes are available:
1 cannot allocate all claims.
```

The free devices have 24 GiB. The selector refused them: **the policy is working**.

> **Old guides.** In `resource.k8s.io/v1` the class name sits under `exactly`. An older template is refused with "unknown field": better than accepted and ignored.

#### [day1#check-claim-is-a-request] Two replicas, one template

*Checkpoint*

**Question:** A deployment with two replicas names a ResourceClaimTemplate that requests one device with at least 40Gi. Three such devices are free. What does the cluster do?

- A. Creates two claims and allocates one device to each
- B. Creates one claim and places both replicas on its device
- C. Allocates one device and leaves the second replica pending
- D. Allocates all three matching devices to the deployment

#### [day1#lab-1-2] A device through a resource claim

Lab 1.2 · 25 min

Write a device class and a claim template that selects on device memory, repair a template copied from an old guide, run the job and read the allocation back from the claim.

[Open in Colab](https://colab.research.google.com/github/SDAIAAcademy/ae-307/blob/main/labs/D1_2_request_simulated_accelerator.ipynb)

- [ ] Read what the driver publishes: attributes and capacity (4 min)
- [ ] Write a device class for the driver (4 min)
- [ ] Repair a claim template from an old guide and select on memory (7 min)
- [ ] Run the job with the claim and read back the allocation (6 min)
- [ ] Ask for six large devices and read the pending message (4 min)
- [ ] ✱ Stretch: One claim, two devices

### Session 3: Sharing and isolating devices

#### [day1#s3] Sharing and isolating devices

*Session 3*

- Compare time-slicing, partitioning and virtual devices by what they isolate
- Share one device between pods and state what the sharing does not protect
- Taint a faulty device so that its pods are evicted and placed elsewhere

Course map: Day 1 of 4, session 3 of 4

#### [day1#why-share-a-device] A replica needs 14 GiB; the device has 48

*The pressure to share*

| Item | Value |
| --- | --- |
| One replica | 14 of 48 GiB |
| Two replicas | 28 of 48 GiB |
| Three replicas | 42 of 48 GiB |

- Devices are whole; needs are not. Small models and notebooks rarely fill one.
- Sharing uses more of the scarce thing. It also puts **neighbours** on one device.

#### [day1#four-ways-to-share] If a neighbour misbehaves, who is protected?

*Ways to share*

| Way | How | Memory isolated | Faults isolated | Good for |
| --- | --- | --- | --- | --- |
| Time-slicing | Pods take turns on the whole device | No | No | Small jobs of one team |
| **A shared claim** | Several pods name one claim | No | No | Replicas of one service |
| Partitioning | The hardware splits into fixed slices | Yes | Yes | Different tenants |
| **Virtual devices** | A hypervisor gives shares to virtual machines | Yes | Mostly | Virtualised platforms |

> **A working rule.** Share without isolation inside one tenant. Between tenants, partition or do not share.

#### [day1#the-neighbour-pays] Four replicas of 14 GiB share one 48 GiB device. Which one fails?

*A shared claim under pressure*

```text
# file: kubectl get pods -n letters (lab 1.3)
NAME            STATUS             DEVICES
letters-pgktr   CrashLoopBackOff   gpu-2
letters-nrhnt   Running            gpu-2
letters-ksfmj   Running            gpu-2
letters-qtlgh   Running            gpu-2
```

- 56 GiB was asked of 48. The claim allowed it: **nothing counts memory**.
- The pod that failed was one of the **first two**. A pod's memory grows as requests arrive, and it asked last.
- The cause is a neighbour; the alert fires on the victim.

#### [day1#three-taint-effects] A failing device needs a mark that the scheduler respects

*Device health*

That mark is a taint. It has one of three effects.

| Effect | New pods | Running pods |
| --- | --- | --- |
| `None` | May still use the device | Stay |
| `NoSchedule` | Kept away | Stay |
| `NoExecute` | Kept away | Evicted: stopped and removed |

> **A report is not an action.** A driver that sees memory errors can publish a taint. Whether letters keep coming from that device is the platform's decision.

#### [day1#a-rule-empties-the-device] The platform empties gpu-2 with a rule

*Acting on a fault*

```yaml
# file: DeviceTaintRule (part)
kind: DeviceTaintRule
metadata: {name: evict-gpu-2}
spec:
  deviceSelector:
    driver: gpu.sim.platform.example
    pool: platform-lab-0
    device: gpu-2
  taint:
    key: platform.example/faulty
    value: memory-errors
    effect: NoExecute
```

1. The driver's own taint said `None`: three pods kept serving.
2. The rule says `NoExecute`: the three pods are evicted.
3. The shared claim has no pod left, so its device is released.
4. New pods need an allocation. `gpu-2` is not offered; they land on **gpu-3**.

#### [day1#sharing-is-not-secure-access] Two requirements speak about one shared device

*Reading the checklist*

- **Sharing should.** Offer a well-defined way to share, for workloads that do not need a whole device.
- **Secure access must.** The platform controls access to accelerators; workloads do not interfere with each other.

> **For the audit.** A shared claim inside the letters namespace is evidence for the first. If two tenants could reach it, it would be a finding against the second.

#### [day1#check-sharing-is-not-isolation] Who should share this device?

*Checkpoint*

**Question:** One 48 GiB device is free. The imaging team's notebook needs 10 GiB and the letter assistant one more 14 GiB replica. The platform offers time-slicing only. What do you do?

- A. Time-slice the device between both, since 24 GiB fits in 48
- B. Taint the device so that only one of them is scheduled at a time
- C. Let both request one device by count and let the scheduler decide
- D. Give it to one tenant; share only among that tenant's own pods

#### [day1#lab-1-3] Share a device, then lose one

Lab 1.3 · 25 min

Share one 48 GiB device between letter-assistant replicas through one claim, see a neighbour fail when the device is overcommitted, then taint a faulty device and watch the pods move.

[Open in Colab](https://colab.research.google.com/github/SDAIAAcademy/ae-307/blob/main/labs/D1_3_share_one_device.ipynb)

- [ ] Share one device between two letter-assistant pods through one claim (7 min)
- [ ] Scale to four replicas and see which pod pays (5 min)
- [ ] Let the driver report a fault and see what does not happen (4 min)
- [ ] Taint the device with a rule and watch the pods move (6 min)
- [ ] Collect the test run as evidence (3 min)
- [ ] ✱ Stretch: A debug pod that tolerates the taint

### Session 4: Accelerator metrics

#### [day1#s4] Accelerator metrics

*Session 4*

- Parse per-device metrics from a standard text endpoint
- Build a utilisation panel per tenant that separates held from used
- Remove a label that carries personal data from platform metrics

Course map: Day 1 of 4, session 4 of 4

#### [day1#metrics-are-lines-of-text] Each measurement is a line of text: a name, labels, a number

*Measuring a device*

```text
# file: GET /metrics (simulated)
# TYPE accelerator_utilization_ratio gauge
accelerator_utilization_ratio{device="gpu-2",namespace="letters",pod="letters-predictor-q8v2n"} 0.921
accelerator_memory_used_bytes{device="gpu-2",namespace="letters",pod="letters-predictor-q8v2n"} 44560285696
accelerator_power_watts{device="gpu-2",namespace="letters",pod="letters-predictor-q8v2n"} 327.1
```

- An exporter publishes this page; each reading of it is a scrape.
- Utilisation is the share of time the device was computing: here 92%.
- The labels join a device to its pod and its tenant.

#### [day1#held-is-not-used] Teams say the platform is full. How much of it is working?

*One day of scrapes*

- **66%** of device-hours held by a pod (127 of 192)
- **31%** mean utilisation over the eight devices

> **"Full" means held, not used.** A team that cannot get a device sees a full platform. Finance sees a third of it working.

Lab 1.4: 96 scrapes over one synthetic day.

#### [day1#panel-per-tenant] Who holds devices, and what they do with them

*Per tenant*

| Tenant | Device-hours held | Utilisation while held |
| --- | --- | --- |
| imaging-train | 62 | 56.4% |
| letters | 48 | 30.1% |
| letters-dev | 9 | 34.1% |
| indexer | 8 | 91.4% |

> **gpu-5.** Held for 24 hours by `notebook-imaging-0`, computing 1% of the time.

> **The letter assistant.** Two devices held all day for a peak of a few hours.

#### [day1#utilisation-is-not-usefulness] Utilisation says the device was busy, not that the work was worth it

*Reading the number*

- **Low and held.** An idle notebook, or a service waiting for its peak. Ask why it is held.
- **High.** A job in a retry loop also shows 95%. Ask what was produced.
- **What to add.** Work finished in time (Day 4), and energy beside cost (Lab 4.4).

> **Health is in the same scrape.** That afternoon `gpu-3` ran 14 degrees hotter and counted memory errors: a reason for a taint.

#### [day1#labels-carry-no-personal-data] Where will the last label in this line travel?

*Labels on a metric*

```text
# file: one line of the scrape
engine_requests_total{namespace="letters",
  clinic="outpatient",
  patient_mrn="MRN-…"} 7
```

- A patient's record number is **personal data**, and a label value is copied to every system that stores metrics.
- Each new value also starts a new series to store.
- Drop the label at the scrape today; remove it at the source.

> **Rule for the platform.** Metrics need a tenant, not a patient. Review labels before a service joins.

#### [day1#check-allocated-is-not-used] "We need to buy more accelerators"

*Checkpoint*

**Question:** Jobs wait for hours. The dashboard shows every device allocated and a mean utilisation of 31%. What do you check before signing a purchase request?

- A. Nothing: every device is allocated, so capacity is short
- B. Which pods hold devices they do not use, for each tenant
- C. Whether the exporter under-reports utilisation
- D. Whether the nodes have spare processor capacity

#### [day1#lab-1-4] A utilisation panel per tenant

Lab 1.4 · 25 min

Parse a day of scrapes from the simulated exporter, compute device-hours held and utilisation per tenant, and find an idle device and a label that carries record numbers.

[Open in Colab](https://colab.research.google.com/github/SDAIAAcademy/ae-307/blob/main/labs/D1_4_scrape_per_device.ipynb)

- [ ] Scrape once and parse the exposition format (6 min)
- [ ] Collect the day and compute utilisation per device (5 min)
- [ ] Build the panel per tenant: device-hours held and utilisation (6 min)
- [ ] Find the device that is held and idle (4 min)
- [ ] Find the label that carries personal data and drop it (4 min)
- [ ] ✱ Stretch: Energy per tenant from the power metric

#### [day1#day-1-recap] Three things to keep

*Day 1 recap*

- **Describe, do not count.** A claim with a selector states the need.
- **Sharing is not isolation.** Share inside a tenant. The platform decides when a taint evicts.
- **Held is not used.** Two numbers for every tenant, and no personal data in a label.

#### [day1#tomorrow-queues] Who may start, and who waits

*Tomorrow · Day 2*

Today a pending pod waited for a device. Tomorrow you decide whose turn it is: three teams and a recorded week of 420 jobs, jobs that need all their workers at once, and patient data that may run only on permitted nodes.
