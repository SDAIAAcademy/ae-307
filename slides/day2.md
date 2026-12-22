---
course: "Container Orchestration and Cloud Infrastructure for AI Workloads"
code: "AE-307"
version: "2027.5.0"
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
