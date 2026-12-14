<!-- academy:title -->
# Container Orchestration and Cloud Infrastructure for AI Workloads

تنسيق الحاويات والبنية السحابية لأحمال عمل الذكاء الاصطناعي

AI Engineering Track · SDAIA Academy · AE-307 · Level 300

Run a shared accelerator cluster for training, inference and batch tenants: allocate, queue, scale, route, place and cost it, with evidence

Participants run the shared AI platform of a fictional regional health authority, where a training team, a bilingual patient-letter assistant and a nightly embedding job compete for scarce accelerators. On single-node clusters with simulated accelerators, small open-weight models and recorded traffic, they allocate and share devices, admit jobs fairly under quotas, place distributed jobs all at once, autoscale inference on the signals users feel, route requests by replica load through an inference-aware gateway, decide with priority classes which tenant may evict which, keep Restricted workloads on permitted nodes, and size capacity and cost for three hosting options. The requirements of the public Kubernetes AI conformance checklist that a simulated cluster can demonstrate serve as the acceptance rubric. Token-level cost and model routing are AE-312.

**Format:** Intensive: 4 teaching days of four sessions and a capstone day, with guided pre-work and a tracked follow-up task

**Course page:** https://sdaiaacademy.github.io/ae-307/
<!-- /academy:title -->

## Outcomes

| | Outcomes | Level | Evidence |
|---|---|---|---|
| LO1 | Configure accelerator allocation, sharing and health tainting for two tenants on a container cluster, given a single-node cluster with simulated accelerators and a device driver that reports faults | Applied | manifests and a test run showing allocation, sharing and the eviction of a pod from a tainted device |
| LO2 | Configure queues, quotas, borrowing, all-or-nothing admission and priority classes with preemption for three tenants, given a recorded week of job submissions and a morning of serving demand | Applied | a replay report with wait time per team, work lost to eviction and no distributed job left partly placed |
| LO3 | Optimise autoscaling of an inference service on a queue or service-objective metric, including scale to zero and cold start, given a recorded traffic trace and a time-to-first-token objective | Performance | a before-and-after comparison of minutes over objective and replica-hours |
| LO4 | Evaluate an inference-aware gateway against round-robin routing for goodput, latency and the share of each tenant served within the objective, given a mixed interactive and batch trace replayed against several replicas | Performance | a measured goodput table and a routing recommendation |
| LO5 | Compute memory, concurrency, replica count, power and monthly cost for a serving workload under cloud, on-premises and sovereign-provider options, given model size, context length, a traffic forecast and price sheets | Applied | a capacity and cost model that reproduces the reference figures within 10% |
| LO6 | Design a placement policy driven by data classification and audit the cluster against the conformance checklist, given the authority's classification register and a provided cluster | Performance | policy tests that reject a violating deployment and a conformance audit with automated evidence, defended in a design review |

<!-- academy:units -->
## Units

| Unit | Title | Sessions | Slides |
|---|---|---|---|
| Day 1 | Accelerators on a shared cluster | Why AI workloads strain a cluster; Requesting devices through resource claims; Sharing and isolating devices; Accelerator metrics | [`slides/day1.html`](slides/day1.html) |
| Day 2 | Queues, quotas and placement | Admission before scheduling; Borrowing and preemption; Gang and topology-aware placement; Placement under data rules | [`slides/day2.html`](slides/day2.html) |
| Day 3 | Serve and scale on the right signal | Serving operators and weights as artefacts; Why processor load is the wrong signal; Scale to zero and cold start; Node scaling by accelerator type | [`slides/day3.html`](slides/day3.html) |
| Day 4 | Route, size and cost | Load-aware inference gateways; Priority and preemption between tenants; Accelerator capacity per device; Cloud, on-premises or sovereign | [`slides/day4.html`](slides/day4.html) |
| Capstone | Capstone: a hardened cluster and its design review |  | [`slides/capstone.html`](slides/capstone.html) |
<!-- /academy:units -->

## Case study

**A regional public health authority (هيئة صحية إقليمية عامة), the case organisation.** A fictional authority whose
shared AI platform (منصة الذكاء الاصطناعي المشتركة) has eight accelerators and three tenants: an imaging training team,
the letter assistant (مساعد خطابات المرضى), a bilingual assistant that drafts patient letters, and the indexing job
(مهمة الفهرسة الليلية), the nightly embedding job over clinical records.
Participants take the role of a platform engineer on the team that runs the platform.

Every lab works on synthetic, seeded data: cluster states with simulated accelerators, a recorded week of 420 jobs, a
day of 33,646 letter requests, a mixed one-hour trace, a classification register and price sheets in Saudi riyals.
No real person, organisation, patient, price or measurement appears in it.

**How the labs run.** The labs need no accelerator, no container runtime, no model download and no API key. They drive
a deterministic emulator of a cluster ([labs/labcluster/](labs/labcluster/)) that accepts manifests of the real APIs, and they
replay the recorded traffic against a synthetic latency profile of a serving engine; no lab runs or calls a model.
[labs/cluster/README.md](labs/cluster/README.md) describes, for trainers, the route to a real local cluster with
simulated accelerators. That route was not run when the course was built.

## Before the course

Guided pre-work, in the week before Day 1:

1. Run `labs/00_setup_check.ipynb` in Colab or locally, and bring its last line to Day 1.
2. Refresh the two prerequisites: deploying a service with probes and resource limits (AE-205), and estimating the
   memory of a model from its parameter count and precision (AE-206). Day 1 assumes both from the first lab.
3. Read the Kubernetes AI conformance checklist for v1.37 (see Sources) once: it is the acceptance rubric of the
   capstone.

## After the course

The tracked follow-up task: within four weeks, take one workload on a cluster at your entity and report one
requirement of the checklist with a test as evidence, and its utilisation before and after one change.

<!-- academy:labs -->
## Labs

Every lab is a notebook in `labs/`. Open it in Google Colab from the course page, or run it locally with `uv`. Exercises raise `NotImplementedError` until they are done; the reference versions are in `labs/solutions/`.

| | Session | Lab | File |
|---|---|---|---|
| 1.1 | Day 1 · Session 1 | A cluster with simulated accelerators | [`D1_1_create_single_node.ipynb`](labs/D1_1_create_single_node.ipynb) · [Open in Colab](https://colab.research.google.com/github/SDAIAAcademy/ae-307/blob/main/labs/D1_1_create_single_node.ipynb) |
| 1.2 | Day 1 · Session 2 | A device through a resource claim | [`D1_2_request_simulated_accelerator.ipynb`](labs/D1_2_request_simulated_accelerator.ipynb) · [Open in Colab](https://colab.research.google.com/github/SDAIAAcademy/ae-307/blob/main/labs/D1_2_request_simulated_accelerator.ipynb) |
| 1.3 | Day 1 · Session 3 | Share a device, then lose one | [`D1_3_share_one_device.ipynb`](labs/D1_3_share_one_device.ipynb) · [Open in Colab](https://colab.research.google.com/github/SDAIAAcademy/ae-307/blob/main/labs/D1_3_share_one_device.ipynb) |
| 1.4 | Day 1 · Session 4 | A utilisation panel per tenant | [`D1_4_scrape_per_device.ipynb`](labs/D1_4_scrape_per_device.ipynb) · [Open in Colab](https://colab.research.google.com/github/SDAIAAcademy/ae-307/blob/main/labs/D1_4_scrape_per_device.ipynb) |
| 2.1 | Day 2 · Session 1 | Three queues and a week of jobs | [`D2_1_define_queues_quotas.ipynb`](labs/D2_1_define_queues_quotas.ipynb) · [Open in Colab](https://colab.research.google.com/github/SDAIAAcademy/ae-307/blob/main/labs/D2_1_define_queues_quotas.ipynb) |
| 2.2 | Day 2 · Session 2 | Borrowing, then reclaiming | [`D2_2_enable_borrowing_between.ipynb`](labs/D2_2_enable_borrowing_between.ipynb) · [Open in Colab](https://colab.research.google.com/github/SDAIAAcademy/ae-307/blob/main/labs/D2_2_enable_borrowing_between.ipynb) |
| 2.3 | Day 2 · Session 3 | Two jobs that block each other | [`D2_3_submit_two_four.ipynb`](labs/D2_3_submit_two_four.ipynb) · [Open in Colab](https://colab.research.google.com/github/SDAIAAcademy/ae-307/blob/main/labs/D2_3_submit_two_four.ipynb) |
| 2.4 | Day 2 · Session 4 | Restricted workloads on permitted nodes | [`D2_4_label_nodes_hosting.ipynb`](labs/D2_4_label_nodes_hosting.ipynb) · [Open in Colab](https://colab.research.google.com/github/SDAIAAcademy/ae-307/blob/main/labs/D2_4_label_nodes_hosting.ipynb) |
| 3.1 | Day 3 · Session 1 | Weights from a registry, through an operator | [`D3_1_deploy_small_open.ipynb`](labs/D3_1_deploy_small_open.ipynb) · [Open in Colab](https://colab.research.google.com/github/SDAIAAcademy/ae-307/blob/main/labs/D3_1_deploy_small_open.ipynb) |
| 3.2 | Day 3 · Session 2 | Three autoscaling signals, one morning | [`D3_2_autoscale_processor_load.ipynb`](labs/D3_2_autoscale_processor_load.ipynb) · [Open in Colab](https://colab.research.google.com/github/SDAIAAcademy/ae-307/blob/main/labs/D3_2_autoscale_processor_load.ipynb) |
| 3.3 | Day 3 · Session 3 | Cold start and the minimum replica count | [`D3_3_measure_cold_start.ipynb`](labs/D3_3_measure_cold_start.ipynb) · [Open in Colab](https://colab.research.google.com/github/SDAIAAcademy/ae-307/blob/main/labs/D3_3_measure_cold_start.ipynb) |
| 3.4 | Day 3 · Session 4 | Node scale-up by accelerator type | [`D3_4_simulate_node_scale.ipynb`](labs/D3_4_simulate_node_scale.ipynb) · [Open in Colab](https://colab.research.google.com/github/SDAIAAcademy/ae-307/blob/main/labs/D3_4_simulate_node_scale.ipynb) |
| 4.1 | Day 4 · Session 1 | Round robin against an aware picker | [`D4_1_replay_trace_through.ipynb`](labs/D4_1_replay_trace_through.ipynb) · [Open in Colab](https://colab.research.google.com/github/SDAIAAcademy/ae-307/blob/main/labs/D4_1_replay_trace_through.ipynb) |
| 4.2 | Day 4 · Session 2 | Priority classes and a morning of preemption | [`D4_2_priority_preemption.ipynb`](labs/D4_2_priority_preemption.ipynb) · [Open in Colab](https://colab.research.google.com/github/SDAIAAcademy/ae-307/blob/main/labs/D4_2_priority_preemption.ipynb) |
| 4.3 | Day 4 · Session 3 | Memory, sequences per device and devices for the forecast | [`D4_3_compute_memory_concurrency.ipynb`](labs/D4_3_compute_memory_concurrency.ipynb) · [Open in Colab](https://colab.research.google.com/github/SDAIAAcademy/ae-307/blob/main/labs/D4_3_compute_memory_concurrency.ipynb) |
| 4.4 | Day 4 · Session 4 | Three hosting options and the bill | [`D4_4_fill_cost_model.ipynb`](labs/D4_4_fill_cost_model.ipynb) · [Open in Colab](https://colab.research.google.com/github/SDAIAAcademy/ae-307/blob/main/labs/D4_4_fill_cost_model.ipynb) |
<!-- /academy:labs -->

## Capstone

In pairs, harden a provided cluster for a training and an inference tenant; submit a public repository with a conformance audit backed by automated tests, measured scaling and routing results and a capacity and cost plan, then defend it in a 15-minute design review

**Submission:** a public GitHub repository link per pair. It holds the manifests, a conformance audit file whose
evidence lines point at committed test output, the measured autoscaling and routing results, the capacity and cost plan,
and the cluster event logs and test runs with timestamps. The kit is in [labs/capstone/](labs/capstone/).

**Design review:** fifteen minutes per pair, ten of walkthrough and five of questions. The pair re-runs one autoscaling
test live and explains a scheduling decision the assessor selects.

## Assessment

| Part | Weight |
|---|---|
| Supervised entry and exit checks, without AI assistance, on scheduling, memory arithmetic and placement rules | 20% |
| Capstone repository, on the five-criterion rubric | 60% |
| Design review | 20% |

The pass mark is 70% overall, with at least 60% on the capstone rubric. Practice questions for every outcome are in
[assessments/bank.json](assessments/bank.json); the supervised checks are not in this repository.

**AI policy.** AI-off for the supervised checks and for the capacity arithmetic of lab 4.3. AI-tutor in the other
labs: an assistant may explain a manifest or an error and does not write the configuration. AI-full in the capstone,
which the pair defends live.

## Repository

```
course.json    the course manifest: outcomes, days, sessions, labs, capstone, tools, sources
slides/        one deck per day and the capstone deck; the engine builds them into the course site
labs/          notebooks and their solutions, the emulator and simulators (labcluster/), the synthetic data (data/),
               the capstone kit (capstone/) and the note on a real local cluster (cluster/)
assessments/   the practice question bank
```

Build and check with the Academy engine: `node academy.mjs check`, `node academy.mjs build`.

## Prerequisites

- AE-205 Deploying AI Services: Containers, Serving and Monitoring
- AE-206 Machine Learning Systems on One Machine
- Deploys a containerised service to a local cluster with health probes and resource limits
- Estimates model memory from parameter count and numeric precision

<!-- academy:tools -->
## Tools

Each line is a capability; the examples are interchangeable.

- **Local cluster with simulated accelerators:** kind, k3d, KWOK, a dynamic resource allocation example driver
- **Batch admission and scheduling:** Kueue, KAI Scheduler, Volcano
- **Serving control plane and engine:** KServe, llm-d, vLLM, llama.cpp server
- **Autoscaling:** Horizontal Pod Autoscaler with custom metrics, KEDA
- **Inference-aware gateway:** Gateway API Inference Extension implementations, llm-d inference scheduler, Agent Router
- **Policy enforcement:** Kyverno, OPA Gatekeeper
- **Metrics and cost allocation:** Prometheus, OpenTelemetry Collector, OpenCost
- **Capacity modelling:** a Python notebook, a spreadsheet
<!-- /academy:tools -->

<!-- academy:sources -->
## Sources

### Kubernetes AI conformance

- [CNCF: Kubernetes AI Conformance program](https://github.com/cncf/k8s-ai-conformance)
- [Kubernetes AI Conformance checklist for v1.37](https://github.com/cncf/k8s-ai-conformance/blob/main/docs/AIConformance-1.37.yaml)

### Accelerators as cluster resources

- [Kubernetes: Dynamic Resource Allocation](https://kubernetes.io/docs/concepts/resource-management/dynamic-resource-allocation/)
- [Kubernetes: Device taints and tolerations](https://kubernetes.io/docs/concepts/resource-management/dynamic-resource-allocation/device-taints/)
- [Kubernetes: feature gates (maturity of each feature by release)](https://kubernetes.io/docs/reference/command-line-tools-reference/feature-gates/)
- [kubernetes-sigs: dra-example-driver](https://github.com/kubernetes-sigs/dra-example-driver)
- [NVIDIA GPU Operator: time-slicing GPUs in Kubernetes](https://docs.nvidia.com/datacenter/cloud-native/gpu-operator/latest/gpu-sharing.html)
- [NVIDIA dcgm-exporter: default counters](https://github.com/NVIDIA/dcgm-exporter/blob/main/etc/default-counters.csv)

### Admission and scheduling

- [Kueue: Cluster Queue](https://kueue.sigs.k8s.io/docs/concepts/cluster_queue/)
- [Kueue: Cohort](https://kueue.sigs.k8s.io/docs/concepts/cohort/)
- [Kueue: Topology Aware Scheduling](https://kueue.sigs.k8s.io/docs/concepts/topology_aware_scheduling/)
- [Kueue: Setup all-or-nothing with ready Pods](https://kueue.sigs.k8s.io/docs/tasks/manage/setup_wait_for_pods_ready/)
- [Kubernetes: Gang scheduling](https://kubernetes.io/docs/concepts/scheduling-eviction/gang-scheduling/)
- [Kubernetes: Pod Priority and Preemption](https://kubernetes.io/docs/concepts/scheduling-eviction/pod-priority-preemption/)
- [Kubernetes: Resource Quotas (PriorityClass scope; limiting priority class consumption)](https://kubernetes.io/docs/concepts/policy/resource-quotas/)

### Serving, autoscaling and gateways

- [KServe: serving models from OCI images (modelcars)](https://kserve.github.io/website/docs/model-serving/storage/providers/oci)
- [Kubernetes: Horizontal Pod Autoscaling](https://kubernetes.io/docs/concepts/workloads/autoscaling/horizontal-pod-autoscale/)
- [KEDA: ScaledObject specification](https://keda.sh/docs/2.21/reference/scaledobject-spec/)
- [Gateway API Inference Extension](https://github.com/kubernetes-sigs/gateway-api-inference-extension)
- [llm-d](https://github.com/llm-d/llm-d)
- [vLLM: metrics design](https://github.com/vllm-project/vllm/blob/main/docs/design/metrics.md)

### Local clusters and cost

- [kind](https://github.com/kubernetes-sigs/kind)
- [KWOK](https://github.com/kubernetes-sigs/kwok)
- [OpenCost](https://github.com/opencost/opencost)

### National references

- [Personal Data Protection Law](https://sdaia.gov.sa/en/SDAIA/about/Documents/PersonalDataProtectionLaw.pdf)
- [Implementing Regulation of the Personal Data Protection Law](https://sdaia.gov.sa/en/SDAIA/about/Documents/ImplementingRegulationPersonalDataProtectionLaw.pdf)
- [Regulation on Personal Data Transfer Outside the Kingdom](https://sdaia.gov.sa/Documents/RegulationonPersonalDataEN.pdf)
- [Data Classification Policy (National Data Management Office)](https://sdaia.gov.sa/en/SDAIA/about/Documents/DataClassificationPolicy.pdf)
- [Principles of AI Ethics](https://sdaia.gov.sa/en/SDAIA/about/Documents/ai-principles.pdf)
- [National Cybersecurity Authority: list of controls (Cloud Cybersecurity Controls)](https://nca.gov.sa/en/regulatory-documents/controls-list/)
<!-- /academy:sources -->

### National references

- Personal Data Protection Law and its implementing regulations, including the transfer regulation: [the law](https://sdaia.gov.sa/en/SDAIA/about/Documents/PersonalDataProtectionLaw.pdf), [the implementing regulation](https://sdaia.gov.sa/en/SDAIA/about/Documents/ImplementingRegulationPersonalDataProtectionLaw.pdf), [the regulation on personal data transfer outside the Kingdom](https://sdaia.gov.sa/Documents/RegulationonPersonalDataEN.pdf)
- NDMO Data Classification Policy: [the policy](https://sdaia.gov.sa/en/SDAIA/about/Documents/DataClassificationPolicy.pdf)
- NCA Cloud Cybersecurity Controls (CCC-2:2024): [the National Cybersecurity Authority's list of controls](https://nca.gov.sa/en/regulatory-documents/controls-list/), where the document is published; the address of the file itself was not found when the course was built
- SDAIA AI Ethics Principles: [the principles](https://sdaia.gov.sa/en/SDAIA/about/Documents/ai-principles.pdf)
