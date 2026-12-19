---
course: "Container Orchestration and Cloud Infrastructure for AI Workloads"
code: "AE-307"
version: "2027.3.0"
deck: "capstone"
day: 5
language: "en"
view: "trainee"
source: "https://sdaiaacademy.github.io/ae-307/slides/capstone.html"
---

# Container Orchestration and Cloud Infrastructure for AI Workloads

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
