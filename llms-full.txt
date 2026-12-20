---
course: "Container Orchestration and Cloud Infrastructure for AI Workloads"
code: "AE-307"
version: "2027.3.1"
scope: "course"
language: "en"
view: "trainee"
source: "https://sdaiaacademy.github.io/ae-307/"
---

# Container Orchestration and Cloud Infrastructure for AI Workloads

Run a shared accelerator cluster for training, inference and batch tenants: allocate, queue, scale, route, place and cost it, with evidence

Participants run the shared AI platform of a fictional regional health authority, where a training team, a bilingual patient-letter assistant and a nightly embedding job compete for scarce accelerators. On single-node clusters with simulated accelerators, small open-weight models and recorded traffic, they allocate and share devices, admit jobs fairly under quotas, place distributed jobs all at once, autoscale inference on the signals users feel, route requests by replica load through an inference-aware gateway, decide with priority classes which tenant may evict which, keep Restricted workloads on permitted nodes, and size capacity and cost for three hosting options. The requirements of the public Kubernetes AI conformance checklist that a simulated cluster can demonstrate serve as the acceptance rubric. Token-level cost and model routing are AE-312.

- **Audience:** Practitioners. Engineers who have completed the level 200 set or can show equivalent work: a deployed model or language model application they built and can explain.
- **Prerequisites:** AE-205 Deploying AI Services: Containers, Serving and Monitoring; AE-206 Machine Learning Systems on One Machine; Deploys a containerised service to a local cluster with health probes and resource limits; Estimates model memory from parameter count and numeric precision
- **Case study:** A regional public health authority: The case organisation is a fictional regional public health authority whose shared AI platform has eight accelerators and three tenants: an imaging training team, the letter assistant (a bilingual patient-letter assistant) and the indexing job (the nightly embedding job over clinical records). Every lab works on its synthetic, seeded data: a cluster with simulated accelerators, a recorded week of 420 jobs, a day of about 33,000 letter requests, a mixed one-hour trace, a classification register and three price sheets.

## Outcomes

- LO1 (Applied): Configure accelerator allocation, sharing and health tainting for two tenants on a container cluster, given a single-node cluster with simulated accelerators and a device driver that reports faults
- LO2 (Applied): Configure queues, quotas, borrowing, all-or-nothing admission and priority classes with preemption for three tenants, given a recorded week of job submissions and a morning of serving demand
- LO3 (Performance): Optimise autoscaling of an inference service on a queue or service-objective metric, including scale to zero and cold start, given a recorded traffic trace and a time-to-first-token objective
- LO4 (Performance): Evaluate an inference-aware gateway against round-robin routing for goodput, latency and the share of each tenant served within the objective, given a mixed interactive and batch trace replayed against several replicas
- LO5 (Applied): Compute memory, concurrency, replica count, power and monthly cost for a serving workload under cloud, on-premises and sovereign-provider options, given model size, context length, a traffic forecast and price sheets
- LO6 (Performance): Design a placement policy driven by data classification and audit the cluster against the conformance checklist, given the authority's classification register and a provided cluster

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

## Day 2: Queues, quotas and placement

Who may start, who lends, who waits, and where Restricted work may run

#### [day2#title] Queues, quotas and placement

*SDAIA Academy · Container Orchestration and Cloud Infrastructure for AI Workloads*

Day 2: Who may start, who lends, who waits, and where Restricted work may run

AI Engineering Track · 4 teaching days + capstone day · 4 sessions · 4 labs · AE-307

#### [day2#agenda] Queues, quotas and placement

*Today*

- **Session 1 · Admission before scheduling**: The scheduler places pods; admission decides which jobs may start. Queues, quotas and the price of fairness
- **Session 2 · Borrowing and preemption**: Cohorts lend idle quota; preemption takes it back. What each costs, measured on the same week
- **Session 3 · Gang and topology-aware placement**: Distributed jobs need all workers or none; partial placement deadlocks. Racks matter when workers talk
- **Session 4 · Placement under data rules**: The register's zones, from the classification recalled from FN-106, reach the cluster as labels before the scheduler looks for space; policy enforces them and tests prove it

#### [day2#review-day-1] A faulty device, three running pods

*Review of day 1*

**Question:** Three pods share a device that carries a taint with effect `None`. You must empty it today. What do you apply?

- A. Delete the three pods and let the deployment recreate them
- B. A DeviceTaintRule for that device with effect `NoExecute`
- C. A DeviceTaintRule for that device with effect `NoSchedule`
- D. A NoExecute taint on the node that holds the device

### Session 1: Admission before scheduling

#### [day2#s1] Admission before scheduling

*Session 1*

- Separate admission (who may start) from scheduling (where it runs)
- Define cluster queues with nominal quotas for three teams
- Read wait time per team and utilisation from a replay

Course map: Day 2 of 4, session 1 of 4

#### [day2#admission-and-scheduling-ask-different-things] The scheduler asks only where a pod fits

*Two decisions*

- **Scheduling: where.** Looks at **one pod** and the nodes. Places it now.
- **Admission: who, and when.** Looks at a **whole job** and its team's share, before any pod exists.

> **Without admission,** order of arrival is the policy.

#### [day2#a-job-enters-through-a-local-queue] A job enters through its team's queue

*From a job to its pods*

1. **Job** carries a queue label, starts suspended
2. **LocalQueue** the team's door, in its namespace
3. **ClusterQueue** holds the quota: how many devices the team may use
4. **Admitted** pods are created, then placed

> **A suspended job holds nothing:** no device, no pod.

#### [day2#a-cluster-queue-holds-a-nominal-quota] Each team's quota is written in a cluster queue

*The platform's side*

```yaml
# file: ClusterQueue (part)
kind: ClusterQueue
metadata: {name: imaging}
spec:
  resourceGroups:
  - coveredResources: ["sim.platform.example/gpu"]
    flavors:
    - name: default
      resources:
      - name: sim.platform.example/gpu
        nominalQuota: 3
```

- The nominal quota is what the team is entitled to.
- A job is admitted when its **whole** request fits.
- First proposal for six devices: imaging 3, letters-dev 1, records 2.

#### [day2#a-flavour-names-a-kind-of-device] A flavour names a kind of device, with its own quota

*Two device sizes*

```yaml
# file: a cluster queue's flavours (part)
flavors:
- name: large
  resources:
  - name: sim.platform.example/gpu
    nominalQuota: 2
- name: small
  resources:
  - name: sim.platform.example/gpu
    nominalQuota: 1
```

- A `ResourceFlavor` ties each name to a node label.
- The job's pods run only on those nodes.
- Flavours are tried **in the order listed**.

#### [day2#a-job-that-cannot-fit-can-block-a-queue] The first job needs 4 devices; 3 are free. And the jobs behind it?

*Order inside one queue*

| `queueingStrategy` | The one-device jobs behind it | Choose it when |
| --- | --- | --- |
| `StrictFIFO` | wait too | jobs must start in the order sent |
| `BestEffortFIFO`, the default | start, if they fit | jobs are independent |

> **The price of best effort:** the large job may wait for ever.

#### [day2#the-week-nobody-governed] Which team was treated worst?

*First come, first served*

| Team | Typical job | Median wait | 9 in 10 waited under |
| --- | --- | --- | --- |
| imaging | 30 to 210 min | 154 min | 552 min |
| letters-dev | 5 to 20 min | 93 min | 341 min |
| records | nightly run | 59 min | 402 min |

> **letters-dev.** Jobs of ten minutes waited an hour and a half.

Lab 2.1: 420 synthetic jobs, six devices, utilisation 53.6%.

#### [day2#quotas-protect-the-small-team] The same week, now under quotas

*Quotas of 3, 1 and 2*

| Team, median wait | Before | After |
| --- | --- | --- |
| imaging | 154 min | 282 min |
| letters-dev | 93 min | 12 min |
| records | 59 min | 1 min |

> **Late on 7 of 7 nights.** The nightly run is four two-device jobs; a quota of 2 runs them in turn.

> **21 jobs never admitted.** They need 4 devices.

Utilisation fell from 53.6% to 42.1%.

#### [day2#measure-waiting-against-the-job] Slowdown measures a wait against its job

*A fairer measure of waiting*

```text
# file: per job
slowdown = (wait + run) ÷ run
```

| Team | Run, min | Median wait, no queues | Slowdown | Median wait, quotas | Slowdown |
| --- | --- | --- | --- | --- | --- |
| letters-dev | 12 | 93 | 8.8 | 12 | 2.0 |
| imaging | 120 | 154 | 2.3 | 282 | 3.4 |

With no queues, letters-dev was treated almost four times worse.

#### [day2#no-fixed-split-fits-a-day-and-a-night] Would four devices for records fix the week?

*Another split*

| Quotas: imaging, letters-dev, records | Nights late | Never admitted | Utilisation |
| --- | --- | --- | --- |
| none | 0 | 0 | 53.6% |
| 3, 1, 2 | 7 | 21 | 42.1% |
| 1, 1, 4 | 0 | 60 | 28.9% |

> **The lasting trade.** Packing fills devices; fair shares protect teams. No fixed split gives both.

#### [day2#each-job-has-a-workload-that-says-why-it-waits] Each queued job's Workload object records why it waits

*Operating the queues*

```text
# file: kubectl get workloads -n imaging (shortened)
NAME             QUEUE     RESERVED IN   ADMITTED   AGE
job-seg-4dev     imaging                 False      3d
job-seg-2dev     imaging   imaging       True       12m
```

- The first one's condition: 4 requested, quota 3.
- A job pending for days reveals a setting nobody intended.
- Watch pending jobs, time to admission, and usage against quota.

#### [day2#check-admission-before-scheduling] The job that never starts

*Checkpoint*

**Question:** A cluster queue has a nominal quota of 3 and may not use any other team's. A job that needs 4 arrives while all six devices are free. What happens?

- A. It starts at once, because four devices are free
- B. Three workers start and the fourth waits for quota
- C. The API refuses the job when it is submitted
- D. It stays suspended for as long as the quota is 3

#### [day2#lab-2-1] Three queues and a week of jobs

Lab 2.1 · 25 min

Replay the recorded week of 420 jobs with no governance, then under a cluster queue with a nominal quota for each team, and compare wait per team, the nightly deadline and utilisation.

[Open in Colab](https://colab.research.google.com/github/SDAIAAcademy/ae-307/blob/main/labs/D2_1_define_queues_quotas.ipynb)

- [ ] Replay the week without queues and read the wait per team (5 min)
- [ ] Write three cluster queues with nominal quotas that add up to six devices (8 min)
- [ ] Replay under the quotas and compare waits and the nightly deadline (6 min)
- [ ] Read utilisation: what fairness cost (3 min)
- [ ] Change one quota and predict the effect before the replay (3 min)
- [ ] ✱ Stretch: Strict or best-effort order inside the imaging queue

### Session 2: Borrowing and preemption

#### [day2#s2] Borrowing and preemption

*Session 2*

- Put queues in a cohort so that idle quota is lent
- Configure reclaim so that a lender gets its quota back
- Weigh shorter waits against work lost to eviction

Course map: Day 2 of 4, session 2 of 4

#### [day2#a-cohort-lends-unused-quota] Queues in one cohort lend each other unused quota

*Lending*

| Item | Value |
| --- | --- |
| imaging, quota 3 | uses 5 |
| letters-dev, quota 1 | uses 1 |
| records, quota 2 | uses 0 |

- Imaging **borrows** the two devices records is not using.
- `borrowingLimit` caps what a queue may borrow.
- `lendingLimit` caps what it gives away.

#### [day2#a-lending-limit-keeps-a-device-for-its-owner] A lending limit keeps quota for its owner

*Two dials*

```yaml
# file: two cluster queues (part)
# letters-dev
  nominalQuota: 1
  lendingLimit: 0
# imaging
  nominalQuota: 3
  borrowingLimit: 1
```

- Letters-dev lends nothing: its short jobs start at once.
- The price: its device idles whenever it does.
- Imaging may hold 4 devices at most.

#### [day2#lending-without-reclaim-is-no-governance] The three queues now lend freely. Who gains, and who loses?

*The same week again*

| Median wait (min) | Fixed quotas | Borrowing | No queues at all |
| --- | --- | --- | --- |
| imaging | 282 | 154 | 154 |
| letters-dev | 12 | 93 | 93 |
| records | 1 | 59 | 59 |

> **If quota cannot be taken back,** this is first come, first served with more YAML.

#### [day2#reclaim-takes-quota-back-by-eviction] Reclaim takes lent quota back by evicting the borrower

*Taking quota back*

Preemption is evicting one job to make room for another.

```yaml
# file: ClusterQueue (part)
spec:
  cohortName: platform
  preemption:
    reclaimWithinCohort: Any
    withinClusterQueue: LowerPriority
```

| `reclaimWithinCohort` | Who may be evicted |
| --- | --- |
| `Never` | Nobody: lenders wait |
| `LowerPriority` | Borrowers of lower priority |
| `Any` | Any borrower |

> **Only borrowed quota is at risk,** never the nominal quota.

#### [day2#a-workload-priority-orders-a-teams-own-jobs] A workload priority decides which of a team's jobs goes first

*Priority for jobs*

```yaml
# file: the class, and the job's labels
kind: WorkloadPriorityClass
metadata: {name: nightly}
value: 1000
---
metadata:
  labels:
    kueue.x-k8s.io/queue-name: records
    kueue.x-k8s.io/priority-class: nightly
```

- A higher value is admitted earlier.
- It may evict the team's own lower jobs.
- It sets no priority on pods: that is Day 4.

#### [day2#three-policies-one-week] What does reclaim cost?

*The measured comparison*

| Policy | letters-dev, median wait | imaging, median wait | Nights late | Utilisation | Work lost |
| --- | --- | --- | --- | --- | --- |
| No queues | 93 min | 154 min | 0 | 53.6% | 0 |
| Fixed quotas | 12 min | 282 min | 7 | 42.1% | 0 |
| Borrowing and reclaim | 2 min | 188 min | 0 | 55.7% | 21.2 device-hours |

- **157** evictions in the week
- **3.9%** of the week's work done twice

#### [day2#a-guarantee-needs-quotas-that-add-up] Six devices: what if the quotas add up to seven, or five?

*The sum of the nominal quotas*

| Quotas | Sum | What happens |
| --- | --- | --- |
| 3, 1, 2 | 6 | every team can get its quota back |
| 4, 1, 2 | 7 | imaging on 4 borrows nothing; the night run waits |
| 3, 1, 1 | 5 | one device is in no quota and idles |

> **Check the sum whenever a device is added or fails.**

#### [day2#the-borrower-pays-in-restarts] The borrower pays in restarts, and can pay less

*What eviction costs*

- **Start again.** An evicted job loses all its work so far.
- **Save the state.** From a training checkpoint, a saved state of the model, it loses only the minutes since.
- **Borrow less.** Fewer evictions, longer waits.

> **Tell the borrower** when its job runs on borrowed quota.

#### [day2#choose-how-often-a-borrower-saves] How often should a borrower save?

*The interval between saves*

```text
# file: Young's approximation
interval ≈ √( 2 × time to write × mean time between evictions )
```

| Time to write | Mean time between evictions | Interval | Lost per eviction |
| --- | --- | --- | --- |
| 1 min | 6 h | about 27 min | about 13 min |
| 1 min | 2 h | about 15 min | about 8 min |

On average, half an interval is lost.

#### [day2#check-borrowing-needs-reclaim] The lender comes back

*Checkpoint*

**Question:** Imaging (quota 3) uses 5 devices. Records (quota 2) was idle; its nightly run now needs 2, and none is free. All queues set `reclaimWithinCohort: Any`. What happens?

- A. Imaging jobs holding borrowed devices are evicted until 2 are free
- B. The nightly run waits until an imaging job finishes
- C. All five imaging jobs are evicted and queued again
- D. The nightly run borrows two devices from letters-dev

#### [day2#lab-2-2] Borrowing, then reclaiming

Lab 2.2 · 25 min

Put the three queues in one cohort, replay the week with borrowing and with reclaim, and compare each team's wait with the baseline, the nightly deadline and the work lost to eviction.

[Open in Colab](https://colab.research.google.com/github/SDAIAAcademy/ae-307/blob/main/labs/D2_2_enable_borrowing_between.ipynb)

- [ ] Put the three queues in one cohort (5 min)
- [ ] Replay with borrowing and compare each team's wait with the baseline (6 min)
- [ ] Find who lost what the quota had given them (4 min)
- [ ] Add reclaim within the cohort and replay (6 min)
- [ ] Count the work lost to eviction and decide (4 min)
- [ ] ✱ Stretch: A borrowing limit for the imaging queue

### Session 3: Gang and topology-aware placement

#### [day2#s3] Gang and topology-aware placement

*Session 3*

- Recognise a distributed job that is partly placed and blocked
- Configure all-or-nothing admission for multi-worker jobs
- Choose between a required and a preferred topology for a job

Course map: Day 2 of 4, session 3 of 4

#### [day2#a-distributed-job-needs-all-its-workers] Three of a job's four workers are running. Why is that not enough?

*Distributed training*

- **They train nothing.** Training starts when every worker has joined.
- The three still **hold their devices**, and no alert fires.
- The scheduler places pods one at a time; it sees no job.
- Gang scheduling places the whole group together, or not at all.

#### [day2#two-jobs-six-devices-nothing-runs] Two four-worker jobs, six free devices

*Pods placed in order of arrival*

```text
# file: kubectl get jobs -n imaging-train
NAME        STATE   WORKERS
segment-a   Stuck   3/4
segment-b   Stuck   3/4
```

**6 held, 0 training** for ever

> **This is a deadlock.** Each job waits for a device that the other holds.

#### [day2#admission-as-a-unit] The same two jobs, through a queue with a quota of 6

*The same six devices*

```text
# file: kubectl get jobs -n imaging-train
NAME        QUEUE     STATE       WORKERS   MESSAGE
segment-a   imaging   Running     4/4
segment-b   imaging   Suspended   0/4       insufficient unused quota … 2 more needed
```

- One label does it: `kueue.x-k8s.io/queue-name: imaging`.
- Then segment-b has its turn.

#### [day2#a-job-whose-pods-are-not-ready-goes-back] If a job's pods are not all ready in time, the queue takes it back

*A safety net for admission*

```yaml
# file: Kueue configuration (part)
waitForPodsReady:
  timeout: 10m
  blockAdmission: false
  requeuingStrategy:
    backoffBaseSeconds: 60
    backoffLimitCount: 5
```

- After the timeout the job is **evicted and requeued**.
- It waits longer before each try; after five it is switched off.
- `blockAdmission: true` admits one job at a time.

#### [day2#quota-is-not-placement] What if the quota says 8 and only 6 devices are free?

*Quota and devices*

- **Both are admitted.** The deadlock is back.
- **The queue corrects it.** After the timeout, one job is evicted and requeued.
- **The scheduler prevents it.** It places a pod group together or not at all.

> **Two layers.** Admission decides the turn; a gang-aware scheduler guarantees the placement.

#### [day2#some-jobs-may-start-smaller] Must every job wait for all its pods?

*Twenty pods, three free devices*

- **Independent pods: no.** Twenty evaluation parts. With `kueue.x-k8s.io/job-min-parallelism: "2"`, three start now; all twenty still run.
- **Synchronous workers: yes.** They exchange results at every step.

> **Elastic training sits between**, if its code accepts a changing number of workers.

#### [day2#each-step-moves-the-gradients] Every training step sends data between the workers

*What workers send each other*

Each worker computes corrections to the weights, its gradients; every step adds them up.

```text
# file: per worker, per step
bytes sent ≈ 2 × (N − 1) ÷ N × size of the gradients
```

| 2 GB of gradients, 4 workers | Time on the link |
| --- | --- |
| 400 Gbit/s inside a rack | 0.06 s |
| 25 Gbit/s between racks | about 1 s |

A half-second step nearly triples on the slow link.

#### [day2#required-or-preferred-topology] Start now across racks, or wait for one rack?

*Four workers; two racks, three free devices each*

The map of racks and zones is the cluster's topology.

| Request on the pod template | What happens |
| --- | --- |
| None | Runs now, across both racks |
| `podset-preferred-topology` | Runs now, packed tightly |
| `podset-required-topology` | Waits for one rack |

> **An early start or a fast link:** the job's team chooses.

#### [day2#the-platform-declares-its-topology-once] The topology is declared once; a flavour points at it

*What the platform declares*

```yaml
# file: Topology and ResourceFlavor (part)
kind: Topology
metadata: {name: datacentre}
spec:
  levels:
  - nodeLabel: platform.example/block
  - nodeLabel: platform.example/rack
  - nodeLabel: kubernetes.io/hostname
---
kind: ResourceFlavor
spec: {topologyName: datacentre}
```

- Levels run from the widest to one node.
- A job names a level by its label.
- A wrong rack label misplaces jobs silently: label nodes from the inventory.

#### [day2#check-partly-placed] Reading a job that makes no progress

*Checkpoint*

**Question:** A training job has shown 3 of 4 pods Running for two hours and saved nothing. No device is free. What is wrong, and the fix?

- A. It is training slowly on three workers; give it time
- B. It is short of quota; raise the team's nominal quota
- C. It is partly placed and blocked; admit jobs all at once or not at all
- D. One device is faulty; taint it so that the pods move

#### [day2#lab-2-3] Two jobs that block each other

Lab 2.3 · 25 min

Submit two four-worker jobs to six free devices and watch each hold three, then admit them through a queue all at once or not at all, and place a job by rack.

[Open in Colab](https://colab.research.google.com/github/SDAIAAcademy/ae-307/blob/main/labs/D2_3_submit_two_four.ipynb)

- [ ] Submit two four-worker jobs to six free devices and read the deadlock (5 min)
- [ ] Write a cluster queue and a local queue for the imaging team (6 min)
- [ ] Resubmit through the queue: four workers or none (6 min)
- [ ] Finish the first job and see the second start (3 min)
- [ ] Require one rack for a four-worker job and read why it waits (5 min)
- [ ] ✱ Stretch: A quota larger than the cluster: what admission cannot see

### Session 4: Placement under data rules

#### [day2#s4] Placement under data rules

*Session 4*

- Translate a classification register into hosting zones and node labels
- Write an admission policy that rejects a Restricted workload without a permitted zone
- Test a policy with a violating and a compliant deployment

Course map: Day 2 of 4, session 4 of 4

#### [day2#classification-before-placement] A register says where each kind of data may run

*Data rules come first*

> **Recap.** A data classification is a level set by the harm that disclosure could do: here Public, Restricted or Secret.

| Data | Level | Permitted places |
| --- | --- | --- |
| Patient letters, identified images | Restricted | authority-dc, sovereign-cloud |
| Outbreak line lists | Secret | authority-dc |
| Public imaging benchmarks | Public | any |

> **The scheduler knows none of this.**

#### [day2#three-hosting-zones-as-node-labels] Each permitted place becomes a hosting zone

*From a register to the cluster*

- **authority-dc.** Our data centre. `dc-node-1`
- **sovereign-cloud.** A licensed provider inside the Kingdom. `sov-node-1`
- **global-cloud.** Outside the Kingdom. `gc-node-1`

```yaml
# file: two labels
node:       platform.example/hosting-zone: sovereign-cloud
namespace:  platform.example/data-classification: restricted
```

#### [day2#who-may-write-the-two-labels] Whoever can write these labels can move Restricted data

*Guarding the labels*

| Label | Must not be written by | How |
| --- | --- | --- |
| zone, on a node | the node's own agent | a key under `node-restriction.kubernetes.io/` |
| zone, on a node | tenants | no role to update nodes |
| level, on a namespace | the namespace's own team | only the platform updates namespaces |

#### [day2#by-default-it-lands-where-there-is-room] The letter assistant is deployed. Where does it land?

*Nodes labelled, no rule yet*

```text
# file: kubectl get pods -n letters
NAME            STATUS    NODE
letters-ksfmj   Running   gc-node-1
```

**Outside the Kingdom.** That node had room. Nothing failed and nothing warned.

> **The honest tenant forgets;** the cluster must refuse.

#### [day2#where-to-enforce-placement] Where could the platform put the rule?

*Three places for the rule*

| Mechanism | What it does | Not enough alone, because |
| --- | --- | --- |
| Node selector | Places the pod in a zone | the tenant must remember it |
| Taint on global nodes | Keeps pods off | any tenant can let its pods ignore it, with a toleration |
| Admission policy | Refuses a request that breaks the rule | it does not check what already runs |

> **Enforce with the policy;** let selectors and taints do the placing.

#### [day2#a-policy-and-its-binding] The policy states the rule; its binding applies it

*Two objects*

```yaml
# file: ValidatingAdmissionPolicy (part)
validations:
- expression: >-
    has(object.spec.template.spec.nodeSelector) &&
    "platform.example/hosting-zone" in
      object.spec.template.spec.nodeSelector &&
    object.spec.template.spec.nodeSelector[
      "platform.example/hosting-zone"]
      in ["authority-dc", "sovereign-cloud"]
  message: "Restricted data: set nodeSelector
    platform.example/hosting-zone to
    authority-dc or sovereign-cloud"
```

```yaml
# file: ValidatingAdmissionPolicyBinding (part)
spec:
  policyName: restricted-placement
  validationActions: ["Deny"]
  matchResources:
    namespaceSelector:
      matchLabels:
        platform.example/data-classification:
          restricted
```

> **`["Audit"]`** records the violation and allows it.

#### [day2#a-rule-on-deployments-misses-jobs] The policy matches deployments. What still gets through?

*Which requests the policy sees*

| The policy matches | Catches | The tenant sees |
| --- | --- | --- |
| Deployments | deployments; a Job or a bare pod gets through | a clear refusal |
| Each workload kind | each kind listed | a clear refusal |
| Pods | everything that runs | a deployment whose pods never appear |

> **Do both:** kinds for a clear message, pods as the backstop.

#### [day2#a-policy-is-finished-when-its-tests-pass] A policy is finished when its tests pass

*Evidence for the control*

| A deployment in | Asks for zone | Expected and measured |
| --- | --- | --- |
| a Restricted namespace | none | Refused, with a message |
| a Restricted namespace | global-cloud | Refused |
| a Restricted namespace | sovereign-cloud | Running on `sov-node-1` |
| a Public namespace | none | Admitted, left alone |

> **One gap.** Two pods admitted earlier still ran outside.

#### [day2#a-scheduled-scan-finds-what-runs-outside] A scheduled scan finds what was admitted before the rule

*Admission does not look back*

```text
# file: the scan, every hour
for each pod in namespaces labelled restricted:
    zone = the hosting-zone label of its node
    if zone not in {authority-dc, sovereign-cloud}:
        report namespace, pod, node, zone
```

- Policy engines can run this for you.
- Each finding: a pod to move, perhaps an incident.

#### [day2#check-placement-policy] The policy is applied and the violation still gets in

*Checkpoint*

**Question:** A placement policy for Restricted namespaces has a correct expression. A deployment with no zone is still accepted in `letters`. What do you check first?

- A. Whether the nodes carry the hosting-zone label
- B. The binding: its actions and the namespaces it selects
- C. Whether the namespace has a queue with enough quota
- D. Whether older pods of the deployment are still running

#### [day2#lab-2-4] Restricted workloads on permitted nodes

Lab 2.4 · 25 min

Label nodes by hosting zone from the classification register, see the letter assistant land outside the Kingdom by default, then write and test an admission policy that rejects a Restricted workload on a disallowed node.

[Open in Colab](https://colab.research.google.com/github/SDAIAAcademy/ae-307/blob/main/labs/D2_4_label_nodes_hosting.ipynb)

- [ ] Read the classification register and the three nodes (4 min)
- [ ] Label the nodes by hosting zone (3 min)
- [ ] Deploy the letter assistant with no placement rule and see where it lands (3 min)
- [ ] Write the admission policy and find why it does not block (8 min)
- [ ] Test the policy: reject, admit, leave public alone (7 min)
- [ ] ✱ Stretch: Cover jobs as well as deployments

#### [day2#day-2-recap] Three things to keep

*Day 2 recap*

- **Admission before scheduling.** Whole jobs, before any pod exists.
- **Lend, and take back.** Borrowing fills devices; reclaim keeps the guarantee.
- **Classification before placement.** Two labels, a policy that denies, tests that prove it.

#### [day2#tomorrow-serving] Serve, and scale on a signal you can trust

*Tomorrow · Day 3*

The letter assistant held two devices all day at 30% utilisation, and clerks still waited at the peak.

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

#### [day4#equal-counts-are-unequal-work] Every replica gets the same number of requests. Is that the same work?

*One mixed hour, six replicas*

Round robin sends each request to the next replica in turn.

| Replica | Requests | Waited over 2 s |
| --- | --- | --- |
| 0 | 845 | 107 |
| 2 | 844 | 99 |
| 3 | 844 | 145 |
| 5 | 844 | 171 |

- A letter is about 800 output tokens; a batch summary about 1,150.
- A request holds its place for **20 to 45 seconds**.
- A replica that drew long requests queues while its neighbour has room.

> **Web requests average out in milliseconds.** These do not, and round robin cannot see it.

#### [day4#an-endpoint-picker-reads-the-engines-state] A gateway can look at the replicas before it chooses one

*A gateway made for inference*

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

- The route now points at a **pool** of replicas, not at a service.
- An endpoint picker scores the replicas for each request and names one.
- It reads what waits, what runs, and each prefix cache: prompt openings a replica has already processed.

#### [day4#goodput-counts-what-arrived-in-time] An answer arrives after the user has given up. Should it count?

*What to count*

- **Throughput: yes.** Requests completed per second, however late.
- **Goodput: no.** Requests per second whose first token came within the objective, here **2 seconds**.
- **Fairness.** How evenly goodput is spread over tenants. Jain's index: 1 when equal, 1/n when one takes all.

> **Compare routing on the same trace, replicas and objective.** Anything else compares hardware.

#### [day4#reading-the-queue-recovers-one-request-in-ten] What does reading the queue gain, and what does the cache add?

*The same hour, the same six replicas*

| Picker | Goodput, req/s | Within objective | First token, median | First token, 95th | Prefix hits |
| --- | --- | --- | --- | --- | --- |
| round robin | 1.194 | 84.9% | 0.50 s | 6.39 s | 52.3% |
| queue-aware | 1.336 | 95.0% | 0.43 s | 2.06 s | 51.1% |
| queue- and prefix-aware | 1.339 | 95.2% | 0.10 s | 1.78 s | 90.7% |

> **12.1% more goodput from the same hardware.** The queue gives the goodput; the cache cuts the median wait to about a quarter.

#### [day4#affinity-is-a-weight-not-a-rule] How strongly should the picker favour a replica that holds the prefix?

*Tuning the score*

That preference is affinity: a weight in the replica's score.

| Affinity weight | Within objective | First token, median | First token, 95th | Prefix hits |
| --- | --- | --- | --- | --- |
| 0 | 95.0% | 0.43 s | 2.06 s | 51.1% |
| 0.05 | 95.6% | 0.11 s | 1.50 s | 72.1% |
| 0.1 | 95.2% | 0.10 s | 1.78 s | 90.7% |
| 1 | 93.8% | 0.10 s | 2.76 s | 98.2% |
| 3 | 90.3% | 0.10 s | 4.65 s | 99.6% |

> **More hits, longer waits.** A heavy weight sends requests to a busy replica because it holds the prefix.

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

#### [day4#every-device-is-held-when-the-clinics-open] Every device is held and the clinics are opening. Who gives one up?

*Five 48 GiB devices, minute 0 of the morning*

| Devices | Held by | State |
| --- | --- | --- |
| 1 | letter assistant | serving |
| 2 | nightly run, last job | 28 min left, deadline minute 45 |
| 2 | imaging training | about 5 h left, saves every 30 min |
| 0 | a second training job | waiting, wants 2 |

- The autoscaler wants **2** replicas at minute 10 and **5** from minute 50.
- Each needs one whole device, and is ready **45 s** after it gets one.

> **A replica with no device serves nobody.** The cluster has to choose a pod to stop.

#### [day4#a-priority-class-is-a-number-and-a-policy] A priority class gives pods a number: who goes first, and who may evict whom

*Writing down who matters more*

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
# in the pod template
spec:
  priorityClassName: serving
```

- **value**: pending pods are tried highest first.
- **preemptionPolicy**: `PreemptLowerPriority` may evict pods of a lower value; `Never` only moves ahead in the queue.
- A pod that names no class gets the **global default**, or 0.

#### [day4#ordering-the-queue-frees-no-device] Is it enough for the letter assistant to go first in the queue?

*The same morning, replayed three ways*

| Policy | Replica-minutes short | Evictions | Batch work lost, device-min |
| --- | --- | --- | --- |
| no classes | 497 | 0 | 0 |
| serving first, `Never` evicts | 317 | 0 | 0 |
| serving over batch, may evict | 4 | 2 | 74 |

> **Order frees no device.** When nothing ends, the first in line still waits.

#### [day4#preemption-evicted-the-job-with-a-deadline] Two batch jobs have the same value. Which one is evicted first?

*Two classes: serving 100000, batch 1000*

| Minute | Victim | Devices | Work lost, device-min |
| --- | --- | --- | --- |
| 10 | nightly run, last job | 2 | 44 |
| 35 | imaging training | 2 | 30 |

- The **lowest** value goes first; among equals the replay takes the job that **started last**.
- The nightly run queued behind training and missed its deadline by hours.

> **Do not rely on an order among equals.** Write the difference into the classes.

#### [day4#a-class-for-work-with-a-deadline] Now the deadline has a class of its own. Who pays?

*A third value: 100000, 10000, 1000*

| Policy | Replica-minutes short | Nightly run late, min | Batch work lost, device-min |
| --- | --- | --- | --- |
| serving over batch | 4 | over 195 | 74 |
| serving, deadline batch, training | 4 | 0 | 54 |

- **Serving.** Users are waiting now. Evicts anything below it.
- **Batch with a deadline.** Evicts training when it must restart.
- **Training.** Saves and resumes. Pays for the morning peak.

#### [day4#the-grace-period-decides-what-eviction-costs] How long should an evicted pod get to save its work?

*A checkpoint takes 75 seconds to write*

The grace period is the time between the signal to stop and the kill.

| Grace period, s | Replica-minutes short | Training work lost, device-min |
| --- | --- | --- |
| 0 | 3.2 | 54.3 |
| 30, the default | 4.0 | 54.3 |
| 90 | 6.0 | 0 |
| 300 | 13.0 | 0 |

> **Set it from the checkpoint write, with a margin.** Two replica-minutes buy back 54 device-minutes.

#### [day4#who-may-use-the-top-class] What stops every team from naming the top class?

*Guarding the top value*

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

- The API server treats `serving` as a **limited** class.
- A pod naming it is admitted only where a quota like this one exists.
- The quota also caps the class: six pods, one above today's peak.

#### [day4#check-priority-and-preemption] The wrong job evicted

*Checkpoint*

**Question:** Serving pods have priority 100000 and all batch pods 1000. At the peak a serving replica evicts the nightly indexing job, which misses its deadline, while a long training job keeps running. What do you change?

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

#### [day4#capacity-starts-from-four-facts] Four facts size a fleet that does not exist yet

*Before any quotation or load test*

- **The model.** Parameters, bytes each, layers, heads. From its model card.
- **The context length.** Tokens a sequence may hold. From the product.
- **The engine.** Sequences served in time; seconds each stays. From a benchmark.
- **The forecast.** Peak requests a second, now and in a year.

> **The lab is done without AI assistance.** In the design review you will redo one line of it.

#### [day4#weights-once-cache-per-sequence] How much memory does one more request take, once the weights are loaded?

*What fills the device*

- **Weights, paid once.** parameters × bytes per parameter 8 billion × 2 bytes = **14.9 GiB**
- **Key-value cache, paid per sequence.** What the engine keeps for each token: 2 × layers × key-value heads × head dimension × bytes
  2 × 32 × 8 × 128 × 2 = 131,072 bytes a token
  × 8,192 tokens = **1.0 GiB a sequence**

> **On a busy replica the cache, not the model, fills the device.** Doubling the context length doubles it.

#### [day4#memory-allows-26-the-objective-allows-12] How many sequences fit on one device, and how many can it serve in time?

*Sequences per accelerator*

| Item | Value |
| --- | --- |
| usable memory, 48 GiB × 0.9 | 43.2 GiB |
| weights | 14.9 GiB |
| engine overhead | 2.0 GiB |
| left for sequences | 26.3 GiB |

- By memory: 26.3 ÷ 1.0 = **26**, rounded down.
- By the engine: beyond **12** at once, the first token is late.
- Plan with the smaller: **12**.

> **Know which limit binds.** Here a larger device serves nobody more; a faster one would.

#### [day4#replicas-follow-from-requests-in-flight] A request stays 33 seconds. How many replicas does the peak need?

*From a rate to a fleet*

```text
# file: two lines
in flight  = peak requests a second × seconds a request stays
replicas   = ceil( in flight ÷ (concurrency × target utilisation) )
```

The first line is Little's law: what is inside equals the arrival rate times the stay.

|  | Peak, req/s | In flight | Per replica, 12 × 0.75 | Replicas | Device power |
| --- | --- | --- | --- | --- | --- |
| now | 1.3 | 42.9 | 9 | 5 | 1.75 kW |
| in twelve months | 2.1 | 69.3 | 9 | 8 | 2.80 kW |

> **The free quarter** pays for a cold start, forecast error and a lost replica.

#### [day4#check-capacity] A longer context, the same device

*Checkpoint*

**Question:** Weights take 15 GiB of a device with 43 GiB usable; the engine needs 2 GiB. The cache is 1 GiB per sequence at 8,192 tokens, and the engine serves 12 sequences within its objective. The context length rises to 32,768 tokens. How many sequences per device?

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

#### [day4#classification-removes-options-before-price-does] Three places could run the letter assistant. Which may it use?

*Before the price sheet*

| Hosting option | Zone in the register | Public benchmark sets | Patient letters (Restricted) |
| --- | --- | --- | --- |
| the authority's data centre, owned | `authority-dc` | permitted | permitted |
| a licensed provider inside the Kingdom | `sovereign-cloud` | permitted | permitted |
| a global cloud region outside it | `global-cloud` | permitted | **not permitted** |

> **The register removes options before price compares them.** The policy of Lab 2.4 enforces it.

#### [day4#an-owned-accelerator-costs-the-same-idle-or-busy] How much cheaper is an owned accelerator when it sits idle?

*On-premises, per accelerator and month, synthetic prices in SAR*

| Item | Value |
| --- | --- |
| amortisation, the price over 48 months | 2,708 |
| maintenance, 12% a year | 1,300 |
| staff | 875 |
| electricity at 60% use | 147 |

**4,952 → 5,083** SAR a month, from idle all month to full all month

> **The prices are synthetic; the shape is the lesson.** Fixed costs dominate, so utilisation decides.

#### [day4#utilisation-decides-between-owning-and-renting] At which utilisation does owning become cheaper than renting?

*SAR per accelerator-month, by utilisation*

On demand means paid by the hour. The break-even is the utilisation at which two options cost the same.

| Option | at 15% | at 30% | at 60% | at 90% |
| --- | --- | --- | --- | --- |
| authority data centre, owned | 4,972 | 4,991 | 5,031 | 5,070 |
| sovereign provider, committed | 7,900 | 7,900 | 7,900 | 7,900 |
| sovereign provider, on demand | 1,588 | 3,176 | 6,351 | 9,526 |
| global cloud, on demand | 1,073 | 2,146 | 4,292 | 6,439 |

- **47.4%** break-even with the sovereign provider on demand
- **70.5%** break-even with the global cloud on demand

#### [day4#idle-accelerators-still-draw-power] What happens to the energy for each token when the fleet is busier?

*One day of the letter assistant on five owned accelerators*

- A device draws **60 W** when idle and **350 W** at full use.
- The site multiplies that by **1.4** for cooling and power conversion.
- At 23% use, every token carries a share of the idle hours.

|  | Today, 23% use | Fully used |
| --- | --- | --- |
| draw per device | 128 W | 350 W |
| energy for the day, site included | 21.5 kWh | 58.8 kWh |
| output tokens | 29.7 M | 127 M |
| Wh per 1,000 output tokens | 0.72 | 0.46 |

> **Utilisation is an energy figure as much as a cost figure.**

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

- **Count what arrived in time.** Goodput on the same trace. Queue first, cache second.
- **Choose who is evicted.** Values the owners sign, and time to save the work.
- **Arithmetic, then price.** Memory, concurrency, replicas. The register before the price sheet.

#### [day4#tomorrow-capstone] A hardened cluster and its design review

*Tomorrow · Capstone*

In pairs you receive a cluster with a training tenant and an inference tenant, and with gaps. You find and close them, audit the result against ten conformance requirements with tests as evidence, measure scaling and routing, write the capacity and cost plan, and defend it in 15 minutes.

## Capstone: Capstone: a hardened cluster and its design review

A hardened cluster, its conformance audit and a 15-minute design review

#### [capstone#title] Capstone: a hardened cluster and its design review

*SDAIA Academy · Container Orchestration and Cloud Infrastructure for AI Workloads*

Capstone: A hardened cluster, its conformance audit and a 15-minute design review

AI Engineering Track · 4 teaching days + capstone day · 10 min talk and demo · 5 min Q&A · AE-307

#### [capstone#agenda] Close the gaps, publish, defend

*Capstone day*

- **Morning · close the gaps**: Run the audit, fix what it finds, write the two checks, fill the checklist, write the plan
- **Deadline · publish**: The public repository, with the evidence files and run logs committed
- **Afternoon · design reviews**: Fifteen minutes per pair: the audit, a live re-run, one scheduling decision, questions

#### [capstone#the-provided-cluster] The platform, with two tenants and a number of gaps

*What you receive*

```text
# file: uv run python capstone/audit.py
REQUIREMENT                  LEVEL    RESULT
gpu_sharing                  SHOULD   FAIL
secure_accelerator_access    MUST     pass
gang_scheduling              MUST     FAIL
cluster_autoscaling          MUST     FAIL
pod_autoscaling              MUST     FAIL
accelerator_metrics          MUST     not written
ai_service_metrics           MUST     not written
ai_inference                 MUST     FAIL
advanced_inference_ingress   SHOULD   FAIL
robust_controller            MUST     FAIL
restricted_placement         COURSE   FAIL
```

- Three nodes, twelve devices, the letter assistant already serving.
- The audit says **what** fails. Finding **why** is the work.
- Every check writes an evidence file with a timestamp.

#### [capstone#what-you-submit] Five things the repository holds

*One public repository per pair*

- **1 · The audit.** The checklist filled, every evidence line a committed file.
- **2 · Scheduling.** Queues that admit all or nothing, and the week's wait per team.
- **3 · Measurements.** Autoscaling and routing, before and after, from the audit's tables.

- **4 · The plan.** Memory, replicas, the hosting option, monthly cost, energy, and the classification and transfer rules applied.
- **5 · Reproducibility.** A clean clone and two commands reproduce every number in the README.

#### [capstone#evidence-not-claims] Each requirement takes a status, evidence and a note

*The conformance audit*

```yaml
# file: conformance.yaml
- id: gang_scheduling
  level: MUST
  status: Implemented
  evidence:
  - results/gang_scheduling.txt
  notes: >-
    Two four-worker jobs through the imaging
    queue: one runs 4/4, one waits 0/4.
```

- **Evidence is a committed file** that a test wrote, with its timestamp.
- A requirement you could not meet is marked so, with the reason.
- The note says what the evidence shows, in one sentence.

> **An honest "Not Implemented" scores above an unsupported "Implemented".**

#### [capstone#rubric] Five criteria, 100 points

*How the repository is scored*

| Item | Value |
| --- | --- |
| Conformance evidence | 25 |
| Scheduling and quotas | 20 |
| Autoscaling and routing measurements | 25 |
| Capacity and cost plan | 20 |
| Reproducibility | 10 |

> **The repository is 60% of the course result,** with at least 60 of these 100 points. The design review is 20%; the supervised checks are 20%. The pass mark is 70% overall.

#### [capstone#format] Fifteen minutes: ten of walkthrough, five of questions

*The design review*

- **1 · Walk through.** The audit table, the two measurement tables, the first page of the plan.
- **2 · Re-run, live.** The autoscaling test, then again with one setting the assessor names. Say what you expect first.
- **3 · Explain.** One scheduling decision the assessor selects, and one line of the capacity arithmetic by hand.

> **Both members answer.** The assessor chooses who takes which question.

#### [capstone#running-order] Which pair defends when

*Running order*

| # | Pair | Repository |
| --- | --- | --- |
| 1 |  |  |
| 2 |  |  |
| 3 |  |  |
| 4 |  |  |
| 5 |  |  |
| 6 |  |  |

#### [capstone#final-prep] Ten minutes: clone it clean, run the audit

*Final preparation*

Clone your public repository into a new folder and run the audit from it. If your tables do not come back, the assessor's will not either.

#### [capstone#now-presenting] Walkthrough and re-run

*Now defending*

##### Questions

#### [capstone#review] What the room learned

*After the reviews*

- **The gap found last.** Which gap did most pairs find latest, and what would have shown it sooner?
- **The best evidence.** Whose evidence file would convince an auditor who was not in the room?
- **The number to measure again.** Which figure in the plans rests on the weakest input?

#### [capstone#what-next] The follow-up task, and where this leads

*What next*

- **Follow-up task.** Within four weeks, take one workload on a cluster at your entity and report one requirement with a test as evidence, and its utilisation before and after one change.
- **Keep the repository.** It shows what you can do, with evidence beside every claim.
- **Next in the track.** AE-312, AI Cost Engineering and Model Routing, takes cost down to the token; AE-401, Inference Performance and Cost Engineering, goes inside the serving engine.

#### [capstone#thanks] Thank you

*SDAIA Academy*

Container Orchestration and Cloud Infrastructure for AI Workloads
