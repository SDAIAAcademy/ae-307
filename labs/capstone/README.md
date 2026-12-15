# Capstone · A hardened cluster and its design review

The capstone is done **in pairs**. You receive the cluster of the shared AI platform of a regional public health authority (the case organisation), with a training
tenant, an inference tenant and a number of gaps. You close the gaps, audit the result against ten requirements of the
public Kubernetes AI conformance checklist with tests as evidence, measure autoscaling and routing, write a capacity and
cost plan, and publish everything in a **public repository**. Then you defend it in a **15-minute design review**.

Everything here is synthetic: the authority, its people, the traffic, the prices. Use no personal data and no internal
documents from your entity.

## The provided cluster

`M.Cluster.load("capstone")` is the cluster as you receive it: three nodes (one in a global cloud region, two in the
authority's data centre), twelve devices, the namespaces `letters` and `imaging-train` (Restricted) and `imaging-public`
(Public), and the letter assistant already serving through an `InferenceService`. Look before you change anything:

```python
import labcluster as M
K = M.Cluster.load("capstone")
K.get("nodes"); K.get("pods"); K.get("inferenceservices"); K.get("devices")
```

Then run the audit as it stands. It tells you what is wrong without telling you why:

```bash
cd labs
uv run python capstone/audit.py
```

## What you write

All of your work lives in this folder (search it for `CAPSTONE:`):

| File | What it holds | Closest labs |
|---|---|---|
| `node-labels.yaml` | `{node: {label: value}}`, applied first, as `kubectl label` would | 2.4 |
| `manifests/*.yaml` | Your manifests, applied in name order: placement policy and binding, queues, the inference service, the inference pool, the autoscaler, a shared claim | 1.2, 1.3, 2.1 to 2.4, 3.1, 3.2 |
| `policies.py` | The node expander and the endpoint picker the audit measures | 3.4, 4.1 |
| `checks.py` | Two observability checks that are yours to write | 1.4 |
| `conformance.yaml` | The checklist: status, evidence and notes for each requirement | Day 1, session 1 |
| `PLAN.md` | The capacity and cost plan (you create it) | 4.3, 4.4 |

`audit.py` loads the provided cluster, applies your labels and manifests, runs eleven checks and writes one evidence file
per check to `results/`, with a timestamp. Every check starts from the same cluster, so the order of checks does not
matter and a run is reproducible. You may read `audit.py`; you do not need to change it.

## Minimum requirements

1. **Conformance evidence.** `conformance.yaml` filled for the ten requirements and the course's placement requirement.
   Every evidence line is the path of a committed file in `results/`. A requirement you could not meet is marked so,
   with a note that says why: an honest "Not Implemented" scores above an unsupported "Implemented".
2. **Scheduling and quotas.** A queue for the imaging team that admits distributed jobs all or nothing, and a short
   replay report: wait per team under your quotas for the recorded week (`M.queues.replay`), with the policy on
   borrowing and reclaim you chose and what it cost, and the priority classes, grace period and scoped quota of lab 4.2
   with the evictions and work lost they produce on the recorded morning (`M.priority.simulate`).
3. **Autoscaling and routing measurements.** Your `ScaledObject` replayed against the recorded morning (minutes over
   objective and replica-hours, before and after), and your picker against round robin on the mixed hour (goodput,
   latency, share of each tenant within the objective with Jain's index). The audit produces both tables; your README interprets them.
4. **Capacity and cost plan.** `PLAN.md`: memory, concurrency and replicas now and in twelve months; the hosting option
   you chose in lab 4.4 with its utilisation assumption; monthly cost, energy per thousand tokens, and the
   classification and transfer rules you applied to reach the choice.
5. **Reproducibility.** From a clean clone, `uv sync` and `uv run python capstone/audit.py` reproduce every number in
   your README. Cluster event logs and test runs are committed with their timestamps.

## Rubric

| Criterion | Points |
|---|---|
| Conformance evidence | 25 |
| Scheduling and quotas | 20 |
| Autoscaling and routing measurements | 25 |
| Capacity and cost plan | 20 |
| Reproducibility | 10 |

The capstone repository counts for 60% of the course result, and you need at least 60% on this rubric. The design
review counts for 20%. The supervised entry and exit checks, without AI assistance, on scheduling, memory arithmetic
and placement rules count for the other 20%. The pass mark is 70% overall.

**AI policy.** AI-full: assistants and coding agents are allowed in the capstone. Keep the run logs with their
timestamps; together with the design review they are the evidence that the work is yours.

## The design review

Fifteen minutes per pair: ten of walkthrough and five of questions.

- **Walk through** the audit table, the two measurement tables and the first page of the plan.
- **Re-run one autoscaling test live**: `uv run python capstone/audit.py --only pod_autoscaling`, then change one
  setting the assessor names (the target, the minimum, the window) and say what you expect before you run it again.
- **Explain one scheduling decision the assessor selects**: why a job was suspended, why a pod landed on a node, why a
  request was refused. Both members answer.
- One line of the capacity arithmetic is redone by hand, without assistance.

## Your repository

Create a public repository from the course repository (use it as a template, or copy the `labs/` folder), work in
`labs/capstone/`, and commit `results/` after your final run. Replace the top-level README with your own:

1. What the cluster looked like when you received it, in five lines.
2. The audit table, with one sentence per requirement.
3. The autoscaling table and the routing table, and what each shows.
4. A link to `PLAN.md` and its three headline numbers.
5. How to reproduce: two commands.

## On a real cluster

The provided cluster is an emulator written for this course: it accepts the manifests of the real APIs and models the
parts of the control plane the labs touch. `labs/cluster/README.md` describes how a trainer can show the same
objects on a local cluster with simulated accelerators. Your manifests are the part that carries over.
