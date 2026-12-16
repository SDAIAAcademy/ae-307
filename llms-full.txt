---
course: "Container Orchestration and Cloud Infrastructure for AI Workloads"
code: "AE-307"
version: "2027.2.1"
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

*The course at a glance*

- **Day 1 · Devices.** Accelerators counted, claimed, shared, tainted and measured.
- **Day 2 · Admission.** Queues, quotas, borrowing, all-or-nothing jobs, placement by classification.
- **Day 3 · Serving.** Operators, autoscaling signals, cold start, nodes by accelerator type.
- **Day 4 · Routing and cost.** Load-aware routing, priority and preemption, accelerator capacity, three hosting options.

> **Day 5 · Capstone.** In pairs you harden a provided cluster and defend it in a 15-minute design review, with a conformance audit backed by automated tests.

#### [day1#authority-and-platform] A regional health authority runs one platform for three tenants

*One case study all week*

A fictional regional public health authority, the case organisation. Its shared AI platform has eight accelerators. You are a platform engineer on it.

- **Imaging training team.** Long jobs, some with four workers. Arrive in bursts at the start of the working week.
- **Letter assistant.** The bilingual patient-letter assistant. Clerks wait for the first word; the morning peak is steep.
- **Indexing job.** The nightly embedding job over clinical records. It must finish before the clinics open.

#### [day1#emulator-and-real-cluster] The lab cluster is an emulator that accepts real manifests

*How the labs work*

- **Real manifests.** You write the YAML a real cluster takes: claims, queues, policies. The emulator answers as `kubectl` would.
- **Simulated devices and engines.** No accelerator and no model runs. Devices are published by a simulated driver; engines follow a synthetic latency profile.
- **Measured, not asserted.** Every decision this week ends in a number from a replay: wait, minutes over objective, goodput, cost.

> **AI policy.** AI off for the supervised checks and for the capacity arithmetic (lab 4.3). In the other labs an assistant may explain a manifest or an error; it does not write the configuration. In the capstone anything goes, and you defend it live.

#### [day1#setup-check] Open the setup check before session 1 reaches its lab

*Lab environment*

1. **Colab:** open `00_setup_check.ipynb` from the course page and run it. Nothing to install.
2. **Laptop:** clone the repository, then run the three lines on the right.
3. Each lab starts from a **supplied state** of the cluster. No lab needs an earlier one.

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

### Session 1: Why AI workloads strain a cluster

#### [day1#s1] Why AI workloads strain a cluster

*Session 1*

- Explain why accelerators are scarce, whole and stateful resources on a cluster
- Distinguish the demands of training, interactive inference and batch jobs on one platform
- Show what a device request by count cannot express

Course map: Day 1 of 4, session 1 of 4

#### [day1#clusters-assume-divisible-work] A cluster assumes work that divides; accelerators do not

*What the scheduler was built for*

|  | Processor and memory | Accelerator |
| --- | --- | --- |
| Unit | A thousandth of a core, a byte | A whole device |
| Supply | Hundreds per node | A handful per node |
| Kinds | Interchangeable | Different memory, model, health |
| State | Starts in seconds | Minutes to load weights |
| Cost of idling | Small | The most expensive part sits still |

- **Scarce.** The platform has eight. Every decision is about who gets one.
- **Whole.** Half a device is something you must build. The scheduler does not offer it.

#### [day1#three-workload-shapes] Training, interactive inference and batch pull in three directions

*Who wants the devices*

| Tenant | Shape | What it needs from the platform | What hurts it |
| --- | --- | --- | --- |
| **Imaging training** | Hours, 1 to 4 devices, restartable | Its turn, and all workers at once | Waiting behind others; a job half placed |
| **Letter assistant** | Seconds, steep morning peak | A first token within 2 seconds | A queue; a cold start |
| **Indexing job** | Nightly, six jobs of two devices | To finish before the clinics open | Devices still held by day jobs |

> **One platform, three measures.** Wait time per team, minutes over an objective, a deadline met. Day 2 and day 3 give each of them a mechanism.

#### [day1#a-device-plugin-counts] A device plugin lets a pod ask for a number, and nothing else

*The classic request*

```yaml
# file: job.yaml (part)
containers:
- name: trainer
  resources:
    requests: {cpu: "4", memory: 24Gi}
    limits:
      sim.platform.example/gpu: 1   # a count
```

- The node advertises an **integer**: 8.
- The scheduler subtracts 1 and binds the pod.
- Which device? **Any free one.**
- How much memory, which model, healthy or not: the request cannot say.

> **What goes wrong.** A node with mixed devices satisfies the count with the wrong device. The pod is scheduled, then fails.

#### [day1#eight-devices-two-sizes] Eight devices of two sizes sit behind the number 8

*The lab cluster*

| Device | Model | Memory |
| --- | --- | --- |
| gpu-0, gpu-1, gpu-7 | S24 | 24 GiB |
| gpu-2 to gpu-6 | L48 | 48 GiB |

**3 of 8** devices cannot hold the imaging team's 30 GiB job

A count of one is satisfied by any of the eight.

#### [day1#processors-serve-but-too-slowly] Processors serve the letter; nobody would wait for it

*Why not just use processors*

| Item | Value |
| --- | --- |
| First token, processors | 13.9 to 16.2 s |
| First token, accelerator | 0.42 to 0.49 s |

- **A whole letter on processors.** About 2.5 minutes for three recorded requests of 2,100 to 2,400 prompt tokens.
- **The objective from day 3.** A first token within 2 seconds.

Lab 1.1, three recorded requests against the two synthetic engine profiles.

#### [day1#conformance-checklist-as-acceptance] A public checklist says what an AI-ready cluster must show

*What "done" means this week*

| Group | Examples of requirements |
| --- | --- |
| Accelerators | sharing, driver management |
| Scheduling | gang scheduling, cluster and pod autoscaling |
| Networking | inference gateway, inference-aware routing |
| Observability | accelerator metrics, service metrics |
| Security | secure accelerator access, sandboxing |
| Operators | a complex AI operator runs reliably |

**15** requirements in the checklist for Kubernetes v1.37; 8 are marked MUST

> **Evidence, not claims.** Each line takes a status, evidence and notes. Evidence is a test output or a document.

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

*Device plugins versus dynamic resource allocation*

|  | Device plugin | Dynamic resource allocation |
| --- | --- | --- |
| The node offers | An integer per resource name | A list of devices with attributes and capacity |
| The pod asks | A count in `limits` | A claim: class, selectors, how many |
| Who chooses the device | The node agent, any free one | The scheduler, from what matches |
| Sharing between pods | Set by the administrator, node-wide | Pods name the same claim |
| Where the result is | Inside the container only | In the status of the claim |

#### [day1#four-objects-three-authors] Four objects, three authors, one allocation

*Who writes what*

1. **ResourceSlice** The driver publishes each device
2. **DeviceClass** The platform team names a kind of device
3. **ResourceClaim** The tenant asks: class, selectors, count
4. **Allocation** The scheduler picks and records it

> **Read it as a contract.** The driver says what exists, the platform says what may be asked for, the tenant says what it needs, the scheduler says what it gave.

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

- **Attributes** identify: model, index, anything the driver knows.
- **Capacity** measures: memory, in quantities you can compare.
- The **pool** is usually the node.
- Selectors read these fields. Nothing else is visible to the scheduler.

#### [day1#a-selector-states-the-need] A selector states the need in one expression

*The tenant's side*

```yaml
# file: ResourceClaimTemplate (part)
spec:
  spec:
    devices:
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

> **Ask for the property you need.** "At least 40Gi" survives a hardware change. "Model L48" does not.

#### [day1#template-or-claim] A template gives each pod its own device; a claim is one device to share

*Two ways to hold a claim*

- **ResourceClaimTemplate.** The pod names the template. The cluster makes one claim per pod and deletes it with the pod. **Use for:** training workers, one replica per device.
- **ResourceClaim.** Written once by hand. Every pod that names it gets the same allocation. **Use for:** replicas that share one device (session 3).

```yaml
# file: pod spec (part)
resourceClaims:
- name: accelerator
  resourceClaimTemplateName: large-accelerator   # or resourceClaimName: letters-shared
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
- The 30 GiB job now runs on **gpu-2**, 48 GiB.
- An audit can read who held which device, without entering a container.

#### [day1#pending-can-be-the-policy-working] A pending pod can be the policy working

*Reading a pending pod*

**2 of 6** sweep pods wait while three 24 GiB devices are free

```text
# file: pod message
0/1 nodes are available:
1 cannot allocate all claims.
```

- The selector refused the small devices: correct.
- The message names claims, not the count of devices.
- Who waits, and for how long, is day 2.

> **Old guides.** In `resource.k8s.io/v1` the class name sits under `exactly`. A template from an older guide is refused with "unknown field", which is better than accepted and ignored.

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

#### [day1#why-share-a-device] A replica that needs 14 GiB leaves 34 GiB of a 48 GiB device unused

*The pressure to share*

| Item | Value |
| --- | --- |
| One replica | 14 of 48 GiB |
| Two replicas | 28 of 48 GiB |
| Three replicas | 42 of 48 GiB |

- Devices are whole; needs are not.
- Small models, notebooks and evaluations rarely need a full device.
- Sharing raises use of the scarce thing.
- It also puts **neighbours** on one device.

#### [day1#four-ways-to-share] Each way of sharing isolates something different

*Time-slicing, partitioning and virtualised devices*

| Way | How | Memory isolated | Faults isolated | Good for |
| --- | --- | --- | --- | --- |
| **Time-slicing** | Pods take turns on the whole device | No | No | Notebooks, small jobs of one team |
| **A shared claim** | Several pods name one claim | No | No | Replicas of one service |
| **Partitioning** | The hardware splits into fixed slices | Yes | Yes | Different tenants on one device |
| **Virtual devices** | A hypervisor presents device shares to virtual machines | Yes | Mostly | Virtualised platforms |

> **A working rule.** Share without isolation inside one tenant. Between tenants, partition or do not share.

#### [day1#the-neighbour-pays] With four replicas on one device, a pod that was serving fails

*What unisolated sharing costs*

```text
# file: kubectl get pods -n letters (lab 1.3)
NAME            STATUS             DEVICES
letters-pgktr   CrashLoopBackOff   gpu-2
letters-nrhnt   Running            gpu-2
letters-ksfmj   Running            gpu-2
letters-qtlgh   Running            gpu-2

device out of memory on gpu-2:
14Gi + 14Gi + 14Gi + 14Gi asked of 48Gi
```

- The claim allowed four pods: **nothing counts memory**.
- 56 GiB was asked of 48.
- The pod that failed was one of the **first two**: it took its cache last.
- The cause is a neighbour; the alert fires on the victim.

#### [day1#three-taint-effects] A device taint has one of three effects

*Device health*

| Effect | New pods | Running pods | Typical author |
| --- | --- | --- | --- |
| `None` | May still use the device | Stay | The driver, reporting what it sees |
| `NoSchedule` | Kept away | Stay | The platform, before maintenance |
| `NoExecute` | Kept away | **Evicted** | The platform, when the device must be emptied |

> **A report is not an action.** A driver that sees memory errors can publish a taint. Whether patient letters keep coming from that device is the platform's decision.

#### [day1#a-rule-empties-the-device] A taint rule empties the device, and the claim finds another

*From fault to move*

```yaml
# file: DeviceTaintRule
apiVersion: resource.k8s.io/v1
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

1. The driver reports the fault: a taint with effect `None`. Three pods keep serving.
2. The rule adds `NoExecute`: the three pods are evicted.
3. The shared claim has no pod left and is **deallocated**.
4. New pods need an allocation; `gpu-2` is not offered; they land on **gpu-3**.

#### [day1#sharing-is-not-secure-access] Sharing meets one requirement and can break another

*Reading the checklist*

- **Sharing should.** Offer at least one well-defined sharing strategy for workloads that do not need a whole device.
- **Secure access must.** Access to accelerators is isolated and mediated by the platform, with no interference between workloads.

> **For the audit.** A shared claim inside the letter-assistant namespace is evidence for the first. The same claim reachable from two tenants would be a finding against the second.

#### [day1#check-sharing-is-not-isolation] Who should share this device?

*Checkpoint*

**Question:** One 48 GiB device is free. The imaging team's notebook needs 10 GiB and the letter assistant needs one more 14 GiB replica. The platform offers time-slicing only. What do you do?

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

#### [day1#metrics-are-lines-of-text] An exporter answers in lines of text: a name, labels, a number

*The machine-readable endpoint*

```text
# file: GET /metrics (simulated exporter)
# HELP accelerator_utilization_ratio Share of the last interval in which the device was computing.
# TYPE accelerator_utilization_ratio gauge
accelerator_utilization_ratio{device="gpu-2",model="L48",namespace="letters",pod="letters-predictor-q8v2n"} 0.921
accelerator_memory_used_bytes{device="gpu-2",model="L48",namespace="letters",pod="letters-predictor-q8v2n"} 44560285696
accelerator_power_watts{device="gpu-2",model="L48",namespace="letters",pod="letters-predictor-q8v2n"} 327.1
```

- **Core set.** Utilisation and memory for each accelerator.
- **When the hardware offers it.** Temperature, power, errors.
- **The join.** Device to pod to namespace, as labels.

#### [day1#held-is-not-used] The platform was two-thirds held and one-third used

*Two different numbers*

- **66%** of device-hours held by a pod (127 of 192)
- **31%** mean utilisation over the eight devices

> **"Full" means held.** A team that cannot get a device sees a full platform. Finance sees a third of it working. Both are reading correctly.

Lab 1.4: 96 scrapes of the simulated exporter over one synthetic day.

#### [day1#panel-per-tenant] Who holds devices, and what they do with them

*Per tenant*

| Tenant | Device-hours held | Utilisation while held |
| --- | --- | --- |
| imaging-train | 62 | 56.4% |
| letters | 48 | 30.1% |
| letters-dev | 9 | 34.1% |
| indexer | 8 | 91.4% |

> **gpu-5.** Held for 24 hours by `notebook-imaging-0`, computing 1% of the time.

> **The letter assistant at 30%.** Two devices held all day for a peak of a few hours: the case for autoscaling on day 3.

#### [day1#utilisation-is-not-usefulness] Utilisation says the device was busy, not that the work was worth it

*Reading the number*

- **Low and held.** An idle notebook, a service waiting for its peak. Ask why it is held.
- **High.** A job in a retry loop also shows 95%. Ask what was produced.
- **What to add.** Work done within the objective: goodput (day 4). Energy beside cost (lab 4.4).

> **Health is in the same scrape.** On this day `gpu-3` ran 14 degrees hotter in the afternoon and counted memory errors: the input to the taint decision of session 3.

#### [day1#labels-carry-no-personal-data] A label value is copied to every system that stores metrics

*Responsible metrics*

```text
# file: one line of the scrape
engine_requests_total{namespace="letters",
  clinic="outpatient",
  patient_mrn="MRN-…"} 7
```

- A record number in a label is **personal data** leaving the service.
- Every new value creates a **new time series**.
- Drop it at the scrape today; remove it at the source.
- Per-tenant metrics need a tenant, not a patient.

> **Rule for the platform.** Platform metrics carry no personal data. A label review is part of onboarding a service.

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

- **Describe, do not count.** A claim with a selector states the need. A count is satisfied by the wrong device.
- **Sharing is not isolation.** Share inside a tenant. A fault becomes a taint, and the platform decides when it evicts.
- **Held is not used.** Two numbers on every panel, for every tenant, and no personal data in a label.

#### [day1#tomorrow-queues] Who may start, and who waits

*Tomorrow · Day 2*

Today a pending pod waited for a device. Tomorrow you decide the order: queues and quotas for three teams on a recorded week of 420 jobs, borrowing and reclaiming, jobs that need all their workers at once, and a policy that keeps Restricted work on permitted nodes.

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

**Question:** The driver has published a taint with effect `None` on a device that three letter-assistant pods share. You must empty the device today. What do you apply?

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

#### [day2#admission-and-scheduling-ask-different-things] The scheduler asks where a pod fits; admission asks whether a job may start

*Two decisions, two components*

- **Admission.** Looks at a **whole job** and its team's quota. Keeps the job suspended, with no pods, until it may start. **Decides:** who, and in what order.
- **Scheduling.** Looks at **one pod** and the nodes. Binds it to the first node where it fits, now. **Decides:** where.

> **Without admission,** order of arrival is the policy. Nobody chose it, and the team with the longest jobs wins.

#### [day2#a-job-enters-through-a-local-queue] A job enters through its team's queue and waits for quota

*Queues and quotas*

1. **Job** carries a queue label, starts suspended
2. **LocalQueue** the team's door, in its namespace
3. **ClusterQueue** holds the quota, decides admission
4. **Admitted** pods are created, the scheduler places them

> **Suspended means empty-handed.** A job that waits in a queue holds no device, no memory and no pod.

#### [day2#a-cluster-queue-holds-a-nominal-quota] A cluster queue holds a nominal quota

*The platform's side*

```yaml
# file: ClusterQueue
apiVersion: kueue.x-k8s.io/v1beta2
kind: ClusterQueue
metadata:
  name: imaging
spec:
  namespaceSelector: {}
  resourceGroups:
  - coveredResources: ["sim.platform.example/gpu"]
    flavors:
    - name: default
      resources:
      - name: sim.platform.example/gpu
        nominalQuota: 3
```

- **Nominal quota:** what the team is entitled to.
- A job is admitted when its **whole** request fits the unused quota.
- Six devices for batch on the platform; two serve the letter assistant.
- First proposal: imaging 3, letters-dev 1, records 2.

#### [day2#a-flavour-names-a-kind-of-device] A flavour names a kind of device, and quota is counted per flavour

*Two device sizes, one queue*

```yaml
# file: ResourceFlavor, and a cluster queue's flavours (part)
kind: ResourceFlavor
metadata:
  name: large
spec:
  nodeLabels:
    platform.example/device-size: large
---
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

- Admitted on a flavour, a job's pods get its node labels as a node selector.
- Flavours are tried **in the order listed**.
- Quota is a number per flavour.

#### [day2#a-job-that-cannot-fit-can-block-a-queue] With strict order, a job that cannot fit blocks every job behind it

*Order inside one queue*

| `queueingStrategy` | The first job needs 4 devices, 3 are free | Choose it when |
| --- | --- | --- |
| `StrictFIFO` | the one-device jobs behind it wait too | jobs must start in the order sent |
| `BestEffortFIFO`, the default | the one-device jobs that fit are admitted | jobs are independent of each other |

> **Best effort has its own failure.** Small jobs can keep filling the gap, and the large job waits until a priority lets it through.

#### [day2#the-week-nobody-governed] Jobs of ten minutes waited an hour and a half

*The recorded week, first come first served*

| Team | Jobs | Typical job | Median wait | 90th percentile |
| --- | --- | --- | --- | --- |
| imaging | 150 | 30 to 210 min, up to 4 devices | 154 min | 552 min |
| letters-dev | 180 | 5 to 20 min, 1 device | 93 min | 341 min |
| records | 90 | nightly run, plus re-indexing | 59 min | 402 min |

Lab 2.1: replay of 420 synthetic jobs on six devices. Utilisation 53.6%; the nightly run was on time on all 7 nights.

#### [day2#quotas-protect-the-small-team] Quotas protected the small team and broke two other things

*The same week under quotas 3 / 1 / 2*

| Team | Median wait before | After |
| --- | --- | --- |
| imaging | 154 | 282 |
| letters-dev | 93 | 12 |
| records | 59 | 1 |

> **Late on 7 of 7 nights.** The nightly run is four jobs of two devices. With a quota of two they run one after another, while four devices stand idle.

> **21 jobs never admitted.** They need four devices; their queue will never have more than three.

Lab 2.1, minutes. Utilisation fell from 53.6% to 42.1%: 116 more device-hours idle in the week.

#### [day2#measure-waiting-against-the-job] Measure a wait against its job: slowdown is time in the system over run time

*A fairer measure of waiting*

```text
# file: per job
slowdown = (wait + run) ÷ run
```

| Team, median wait with a typical job | Run, min | No queues | Slowdown | Quotas 3 / 1 / 2 | Slowdown |
| --- | --- | --- | --- | --- | --- |
| letters-dev | 12 | 93 | 8.8 | 12 | 2.0 |
| imaging | 120 | 154 | 2.3 | 282 | 3.4 |

In minutes, imaging waited longest. Against the length of its jobs, letters-dev was treated almost four times worse.

#### [day2#no-fixed-split-fits-a-day-and-a-night] No fixed split fits a team that needs four devices at night and none by day

*Packing versus fairness*

| Quotas (imaging / letters-dev / records) | Nights late | Jobs never admitted | Utilisation |
| --- | --- | --- | --- |
| none | 0 | 0 | 53.6% |
| 3 / 1 / 2 | 7 | 21 | 42.1% |
| 1 / 1 / 4 | 0 | 60 | 28.9% |

> **The durable trade.** Packing fills devices and lets one team crowd out another. Fair shares protect teams and leave devices idle. A platform needs a rule for moving between the two.

#### [day2#each-job-has-a-workload-that-says-why-it-waits] Each queued job has a Workload object, and its conditions say why it waits

*Operating the queues*

```text
# file: kubectl get workloads -n imaging (shortened)
NAME             QUEUE     RESERVED IN   ADMITTED   AGE
job-seg-4dev     imaging                 False      3d
job-seg-2dev     imaging   imaging       True       12m
```

- The first one's condition: insufficient quota, 4 requested where at most 3 can exist.
- Watch per queue: pending jobs, time to admission, and usage against nominal quota.
- A job pending for days is a setting saying something nobody intended.

#### [day2#check-admission-before-scheduling] The job that never starts

*Checkpoint*

**Question:** A team's cluster queue has a nominal quota of 3 devices and no cohort. A job that needs 4 devices is submitted when all six devices of the cluster are free. What happens?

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

#### [day2#a-cohort-lends-unused-quota] Queues in one cohort lend each other the quota they are not using

*Cohorts and borrowing*

| Item | Value |
| --- | --- |
| imaging, quota 3 | uses 5 |
| letters-dev, quota 1 | uses 1 |
| records, quota 2 | uses 0 |

- `cohortName` on each cluster queue.
- Imaging **borrows** the two devices records is not using.
- `borrowingLimit` caps what a queue may borrow.
- `lendingLimit` caps what a queue gives away.

> **Nominal quota becomes a guarantee, not a ceiling.** Whether it is a guarantee depends on the next slide.

#### [day2#a-lending-limit-keeps-a-device-for-its-owner] A lending limit keeps quota for its owner without an eviction, at the price of an idle device

*Two dials on a cohort*

```yaml
# file: two cluster queues (part)
# letters-dev
- name: sim.platform.example/gpu
  nominalQuota: 1
  lendingLimit: 0
# imaging
- name: sim.platform.example/gpu
  nominalQuota: 3
  borrowingLimit: 1
```

- Letters-dev lends nothing: its short jobs never wait for an eviction.
- The price: that device idles whenever the team does.
- Imaging may borrow one: at most 3 + 1 = 4 devices, never the whole cohort.

#### [day2#lending-without-reclaim-is-no-governance] Lending without taking back gave exactly the ungoverned week

*The replay with borrowing and no reclaim*

| Median wait (min) | Fixed quotas | Borrowing | No queues at all |
| --- | --- | --- | --- |
| imaging | 282 | 154 | 154 |
| letters-dev | 12 | 93 | 93 |
| records | 1 | 59 | 59 |

> **A lender that cannot take its quota back has lent it for as long as the borrower likes.** Unlimited borrowing with no reclaim is first come, first served with more YAML.

#### [day2#reclaim-takes-quota-back-by-eviction] Reclaim takes lent quota back by evicting the borrower

*Preemption*

```yaml
# file: ClusterQueue (part)
spec:
  cohortName: platform
  preemption:
    reclaimWithinCohort: Any
    withinClusterQueue: LowerPriority
```

| Setting | Who may be evicted |
| --- | --- |
| `reclaimWithinCohort: Never` | Nobody: lenders wait |
| `LowerPriority` | Borrowers with lower priority |
| `Any` | Any job of a queue above its quota |
| `withinClusterQueue` | Lower-priority jobs of the same team |

> **Only borrowed quota is at risk.** A queue inside its nominal quota is never evicted by a neighbour.

#### [day2#a-workload-priority-orders-a-teams-own-jobs] A workload priority orders a team's jobs and decides which of them may evict which

*Priority for jobs, not for pods*

```yaml
# file: WorkloadPriorityClass, and the job's labels
apiVersion: kueue.x-k8s.io/v1beta2
kind: WorkloadPriorityClass
metadata:
  name: nightly
value: 1000
---
metadata:
  labels:
    kueue.x-k8s.io/queue-name: records
    kueue.x-k8s.io/priority-class: nightly
```

- A higher value is admitted earlier from the queue.
- With `withinClusterQueue: LowerPriority`, it may evict the team's own lower jobs.
- It does not set the pods' priority: Day 4's priority classes act at the scheduler.

#### [day2#three-policies-one-week] Borrowing with reclaim kept the guarantees and the utilisation

*The measured comparison*

| Policy | letters-dev median wait | imaging median wait | Nights late | Utilisation | Work lost |
| --- | --- | --- | --- | --- | --- |
| No queues | 93 min | 154 min | 0 | 53.6% | 0 |
| Fixed quotas | 12 min | 282 min | 7 | 42.1% | 0 |
| Borrowing and reclaim | 2 min | 188 min | 0 | 55.7% | 21.2 device-hours |

- **157** evictions in the week
- **3.9%** of the week's work done twice

#### [day2#a-guarantee-needs-quotas-that-add-up] A guarantee holds only if the cohort's nominal quotas add up to its devices

*The sum of the nominal quotas*

| Quotas on six devices | Sum | What happens |
| --- | --- | --- |
| 3 / 1 / 2 | 6 | every team can always get its quota back |
| 4 / 1 / 2 | 7 | imaging on 4 is inside its quota; the night run finds no borrower to evict and waits |
| 3 / 1 / 1 | 5 | one device is in no quota, so no queued job is admitted onto it |

> **Check the sum whenever a device is added or fails.** A failed device turns 6 into 5, and one team's guarantee into a hope.

#### [day2#the-borrower-pays-in-restarts] The borrower pays in restarts, and can pay less

*What eviction costs*

- **Without checkpoints.** An evicted job starts from zero. A three-hour job evicted after two hours lost two device-hours for each device.
- **With checkpoints.** It resumes from the last one. The loss is the minutes since the checkpoint.
- **With a borrowing limit.** Fewer borrowed devices, fewer evictions, longer waits. A dial, not a fix.

> **Tell the borrower.** A job that runs on borrowed quota should know it: checkpoint often, or wait for its own quota.

#### [day2#choose-how-often-a-borrower-saves] Save often enough that an eviction costs little, and rarely enough that saving costs little

*How often a borrower should save*

```text
# file: Young's approximation
interval ≈ √( 2 × time to write a checkpoint × mean time between evictions )
```

| Time to write | Mean time between evictions | Interval | Lost per eviction, on average |
| --- | --- | --- | --- |
| 1 min | 6 h | about 27 min | about 13 min |
| 1 min | 2 h | about 15 min | about 8 min |

An eviction lands on average half an interval after the last save. More borrowing brings more evictions, and a shorter interval.

#### [day2#check-borrowing-needs-reclaim] The lender comes back

*Checkpoint*

**Question:** Records (quota 2) is idle. Imaging (quota 3) runs jobs on 5 devices. The nightly run arrives and needs 2 devices; none is free. All queues set `reclaimWithinCohort: Any`. What happens?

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

#### [day2#a-distributed-job-needs-all-its-workers] Three of four workers train nothing

*Gang placement*

- A distributed training job starts when **every** worker has joined.
- A worker that waits for its peers still **holds its device**.
- The scheduler places pods **one at a time**. It does not know that four pods are one job.
- Two such jobs, submitted together, share out the devices between them.

- **Partly placed.** Devices held, nothing produced, nothing failing. No alert fires.
- **All or nothing.** The group is placed together, or not at all.

#### [day2#two-jobs-six-devices-nothing-runs] Two jobs, six devices: each holds three and waits for ever

*Lab 2.3, before*

```text
# file: kubectl get jobs -n imaging-train
NAME        STATE   WORKERS
segment-a   Stuck   3/4
segment-b   Stuck   3/4
```

**6 held, 0 training** eight devices asked, six free, pods placed in order of arrival

> **Nothing will free a device.** Each job waits for a worker that only the other job's exit could make room for.

#### [day2#admission-as-a-unit] Through the queue, one job gets four workers and the other holds nothing

*Lab 2.3, after*

```text
# file: kubectl get jobs -n imaging-train
NAME        QUEUE     STATE       WORKERS   MESSAGE
segment-a   imaging   Running     4/4
segment-b   imaging   Suspended   0/4       insufficient unused quota … 2 more needed
```

- **One label on the job.** `kueue.x-k8s.io/queue-name: imaging`. The job is created suspended.
- **Then it is the second job's turn.** When segment-a finishes, its quota is free and segment-b starts with all four.

#### [day2#a-job-whose-pods-are-not-ready-goes-back] If an admitted job's pods are not all ready in time, the queue takes the job back

*A safety net for admission*

```yaml
# file: Kueue configuration (part)
waitForPodsReady:
  timeout: 10m
  blockAdmission: false
  requeuingStrategy:
    timestamp: Eviction
    backoffBaseSeconds: 60
    backoffLimitCount: 5
```

- After the timeout the job is **evicted and requeued**, and its devices are free.
- Requeues back off from 60 s to an hour; after five, the job is deactivated.
- `blockAdmission: true` admits one job at a time.

#### [day2#quota-is-not-placement] Admission by quota is all-or-nothing only while the quota is honest

*The limit of the method*

- **Quota above capacity.** A quota of 8 on 6 free devices admits both jobs. The pods cannot all be placed: the deadlock is back.
- **Wait for pods to be ready.** The queueing controller can evict and requeue a job whose pods are not all running within a timeout.
- **Gang in the scheduler.** A pod group with a minimum count: the scheduler binds the group together or not at all.

> **Two layers.** Admission decides whose turn it is; a gang-aware scheduler guarantees the placement. Mature platforms use both.

#### [day2#some-jobs-may-start-smaller] A job of independent pods may start smaller; synchronous training may not

*Not every multi-pod job is a gang*

- **Independent pods.** Twenty evaluation shards. With `kueue.x-k8s.io/job-min-parallelism: "2"` the queue admits 3 pods when 3 devices are free; all twenty still run.
- **Synchronous workers.** Four workers exchange gradients at every step. Three train nothing: all or none.

> **Elastic training sits between**, if its code accepts a changing number of workers.

#### [day2#each-step-moves-the-gradients] Every training step sends about one and a half times the gradients through each worker's link

*Why workers want one rack*

```text
# file: ring all-reduce, per worker, per step
bytes sent ≈ 2 × (N − 1) ÷ N × size of the gradients
```

| 1 billion parameters, 16-bit gradients (2 GB), 4 workers: 3 GB a step | Time on the link |
| --- | --- |
| 400 Gbit/s inside a rack | 0.06 s |
| 25 Gbit/s between racks | about 1 s |

A step that computes for half a second nearly triples on the slow link. Placement, not the device, sets the speed.

#### [day2#required-or-preferred-topology] Workers that talk all the time want one rack

*Topology-aware placement*

| Request on the pod template | With 3 devices free in each of two racks |
| --- | --- |
| None | Runs now, across both racks |
| `podset-preferred-topology` | Runs now, packed as tightly as it can be |
| `podset-required-topology` | Waits: no rack has 4 free devices |

- The level is a **node label**: rack, block, zone.
- **Required** trades waiting for speed.
- **Preferred** trades speed for starting.
- The team that owns the job chooses; the platform offers both.

#### [day2#the-platform-declares-its-topology-once] The platform declares its topology levels once, and a flavour points at them

*What the platform declares*

```yaml
# file: Topology and ResourceFlavor (part)
kind: Topology
metadata:
  name: datacentre
spec:
  levels:
  - nodeLabel: platform.example/block
  - nodeLabel: platform.example/rack
  - nodeLabel: kubernetes.io/hostname
---
kind: ResourceFlavor
metadata:
  name: large
spec:
  topologyName: datacentre
```

- Levels run from the widest to one node.
- A job names a level by its label: `podset-required-topology: platform.example/rack`.
- A wrong rack label places jobs wrongly and silently: label nodes from the inventory, not by hand.

#### [day2#check-partly-placed] Reading a job that makes no progress

*Checkpoint*

**Question:** A four-worker training job has shown 3 of 4 pods Running for two hours and has written no checkpoint. The cluster has no free device. What is the most likely state, and the fix?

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

#### [day2#classification-before-placement] The register's permitted zones come before the scheduler's search for room

*Recall · FN-106: the data's classification decides where it may be processed*

| Asset in the register | Classification | Permitted hosting zones |
| --- | --- | --- |
| Patient letters and their source records | Restricted | authority-dc, sovereign-cloud |
| Imaging studies with patient identifiers | Restricted | authority-dc, sovereign-cloud |
| Outbreak surveillance line lists | Secret | authority-dc |
| Public imaging benchmark sets | Public | any |

> **The cluster's part.** The scheduler only finds room, so the register's zones must reach it as labels and a policy.

#### [day2#three-hosting-zones-as-node-labels] A hosting zone becomes a node label, and the register a namespace label

*From a register to the cluster*

- **authority-dc.** The authority's own data centre. `dc-node-1`.
- **sovereign-cloud.** A licensed provider inside the Kingdom. `sov-node-1`.
- **global-cloud.** A region outside the Kingdom. `gc-node-1`.

```yaml
# file: the two labels a policy can read
node:       platform.example/hosting-zone: sovereign-cloud
namespace:  platform.example/data-classification: restricted
```

#### [day2#who-may-write-the-two-labels] Whoever can write a zone or a classification label can move Restricted data

*The control is only as good as its labels*

| Label | Must not be written by | How |
| --- | --- | --- |
| zone, on a node | the node itself | a key under `node-restriction.kubernetes.io/`, which no kubelet may set |
| zone, on a node | tenants | no tenant role may update nodes |
| classification, on a namespace | the namespace's own team | only the platform updates namespaces; a policy refuses a change that lowers the level |

#### [day2#by-default-it-lands-where-there-is-room] With no rule, patient letters were drafted outside the Kingdom

*Lab 2.4, before any rule*

```text
# file: kubectl get pods -n letters
NAME            STATUS    NODE
letters-ksfmj   Running   gc-node-1
```

- The deployment said nothing about placement.
- `gc-node-1` had room.
- Nothing failed and **nothing warned**.

> **A placement rule nobody enforces is a wish.** The honest tenant forgets a selector; the cluster must refuse.

#### [day2#where-to-enforce-placement] Enforce at admission; selectors and taints do the placing

*Three places for the rule*

| Mechanism | What it does | Why it is not enough alone |
| --- | --- | --- |
| Node selector on the workload | Places the pod in a zone | The tenant must remember it |
| Taint on the global nodes | Keeps pods off unless they tolerate | Any tenant can write a toleration |
| Admission policy | Refuses a request that breaks the rule | Checks requests, not what already runs |

> **Policy as code.** The built-in `ValidatingAdmissionPolicy` with a CEL expression, or a policy engine (Kyverno, OPA Gatekeeper) when you need mutation, reports and a library of rules.

#### [day2#a-policy-and-its-binding] The policy states the rule; the binding says where and how hard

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

> **Audit is not Deny.** With `validationActions: ["Audit"]` the violation is recorded and allowed. Good for a first week; a finding if it stays.

#### [day2#a-rule-on-deployments-misses-jobs] A rule that matches only deployments lets a Job or a bare pod through

*Which requests the policy sees*

| The policy matches | Catches | The tenant sees |
| --- | --- | --- |
| Deployments | deployments only | a clear refusal when applying |
| Each workload kind | each kind listed; the selector's path differs by kind | a clear refusal when applying |
| Pods | everything that runs | an accepted deployment whose pods never appear |

> **Do both.** Match the workload kinds for a clear message, and pods as the backstop.

#### [day2#a-policy-is-finished-when-its-tests-pass] A policy is finished when its tests pass, both ways

*Evidence for the control*

| Test | Expected | Result in lab 2.4 |
| --- | --- | --- |
| Restricted namespace, no zone | Refused | Forbidden, with the policy's message |
| Restricted namespace, global-cloud | Refused | Forbidden |
| Restricted namespace, sovereign-cloud | Admitted in the zone | Running on `sov-node-1` |
| Public namespace, no zone | Left alone | Admitted |

> **And one audit.** The two pods admitted before enforcement were still running outside the Kingdom. Admission does not look back.

#### [day2#a-scheduled-scan-finds-what-runs-outside] A scheduled scan finds what was admitted before the rule, or around it

*Admission does not look back*

```text
# file: the scan, every hour
for each pod in namespaces labelled restricted:
    zone = the hosting-zone label of its node
    if zone not in {authority-dc, sovereign-cloud}:
        report namespace, pod, node, zone
```

- Policy engines run this as an audit: Gatekeeper's audit, Kyverno's background scans and reports.
- Each finding is a pod to move, and a possible incident for the data protection officer to judge.

#### [day2#check-placement-policy] The policy is applied and the violation still gets in

*Checkpoint*

**Question:** A placement policy for Restricted namespaces exists and its expression is correct. A deployment with no hosting zone is still accepted in the `letters` namespace. What do you check first?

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

- **Admission before scheduling.** Whole jobs, by team and quota, before any pod exists. A suspended job holds nothing.
- **Lend, and take back.** Borrowing restores utilisation; reclaim keeps the guarantee; the borrower pays in restarts.
- **Classification before placement.** A label on the namespace, a label on the node, a policy that denies, and tests that prove it.

#### [day2#tomorrow-serving] Serve and scale on the signal users feel

*Tomorrow · Day 3*

The letter assistant held two devices all day at 30% utilisation and still made clerks wait at the peak. Tomorrow you deploy it through a serving operator with weights from a registry, autoscale it on the wrong signal and then the right one, measure its cold start, and scale nodes by accelerator type.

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
- **Keep the repository.** It is the evidence the AE Associate badge looks at.
- **Next in the track.** AE-312, AI Cost Engineering and Model Routing, takes cost down to the token; AE-401, Inference Performance and Cost Engineering, goes inside the serving engine.

#### [capstone#thanks] Thank you

*SDAIA Academy*

Container Orchestration and Cloud Infrastructure for AI Workloads
