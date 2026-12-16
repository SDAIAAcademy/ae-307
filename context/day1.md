---
course: "Container Orchestration and Cloud Infrastructure for AI Workloads"
code: "AE-307"
version: "2027.2.1"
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
