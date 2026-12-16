---
course: "Container Orchestration and Cloud Infrastructure for AI Workloads"
code: "AE-307"
version: "2027.2.1"
deck: "day2"
day: 2
language: "en"
view: "trainee"
source: "https://sdaiaacademy.github.io/ae-307/slides/day2.html"
---

# Container Orchestration and Cloud Infrastructure for AI Workloads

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
