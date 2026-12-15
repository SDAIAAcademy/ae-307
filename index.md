---
course: "Container Orchestration and Cloud Infrastructure for AI Workloads"
code: "AE-307"
version: "2027.2.1"
language: "en"
view: "trainee"
source: "https://sdaiaacademy.github.io/ae-307/index.html"
---

# Container Orchestration and Cloud Infrastructure for AI Workloads

تنسيق الحاويات والبنية السحابية لأحمال الذكاء الاصطناعي

AI Engineering Track · 4 teaching days + capstone day · 26 hours · Level 300

Run a shared accelerator cluster for training, inference and batch tenants: allocate, queue, scale, route, place and cost it, with evidence

Participants run the shared AI platform of a fictional regional health authority, where a training team, a bilingual patient-letter assistant and a nightly embedding job compete for scarce accelerators. On single-node clusters with simulated accelerators, small open-weight models and recorded traffic, they allocate and share devices, admit jobs fairly under quotas, place distributed jobs all at once, autoscale inference on the signals users feel, route requests by replica load through an inference-aware gateway, decide with priority classes which tenant may evict which, keep Restricted workloads on permitted nodes, and size capacity and cost for three hosting options. The requirements of the public Kubernetes AI conformance checklist that a simulated cluster can demonstrate serve as the acceptance rubric. Token-level cost and model routing are AE-312.

**Who it is for:** Practitioners. Engineers who have completed the level 200 set or can show equivalent work: a deployed model or language model application they built and can explain.

**Format:** Intensive: 4 teaching days of four sessions and a capstone day, with guided pre-work and a tracked follow-up task

## The case study

**A regional public health authority.** The case organisation is a fictional regional public health authority whose shared AI platform has eight accelerators and three tenants: an imaging training team, the letter assistant (a bilingual patient-letter assistant) and the indexing job (the nightly embedding job over clinical records). Every lab works on its synthetic, seeded data: a cluster with simulated accelerators, a recorded week of 420 jobs, a day of about 33,000 letter requests, a mixed one-hour trace, a classification register and three price sheets.

## The course

### Day 1: Accelerators on a shared cluster

Slides: https://sdaiaacademy.github.io/ae-307/slides/day1.md

- **Session 1: Why AI workloads strain a cluster**
  - Explain why accelerators are scarce, whole and stateful resources on a cluster
  - Distinguish the demands of training, interactive inference and batch jobs on one platform
  - Show what a device request by count cannot express
  - [Lab 1.1: A cluster with simulated accelerators (25 min)](https://colab.research.google.com/github/SDAIAAcademy/ae-307/blob/main/labs/D1_1_create_single_node.ipynb)
- **Session 2: Requesting devices through resource claims**
  - Read the devices a driver publishes and their attributes
  - Write a device class and a claim template with a selector
  - Read an allocation back from the status of a claim
  - [Lab 1.2: A device through a resource claim (25 min)](https://colab.research.google.com/github/SDAIAAcademy/ae-307/blob/main/labs/D1_2_request_simulated_accelerator.ipynb)
- **Session 3: Sharing and isolating devices**
  - Compare time-slicing, partitioning and virtual devices by what they isolate
  - Share one device between pods and state what the sharing does not protect
  - Taint a faulty device so that its pods are evicted and placed elsewhere
  - [Lab 1.3: Share a device, then lose one (25 min)](https://colab.research.google.com/github/SDAIAAcademy/ae-307/blob/main/labs/D1_3_share_one_device.ipynb)
- **Session 4: Accelerator metrics**
  - Parse per-device metrics from a standard text endpoint
  - Build a utilisation panel per tenant that separates held from used
  - Remove a label that carries personal data from platform metrics
  - [Lab 1.4: A utilisation panel per tenant (25 min)](https://colab.research.google.com/github/SDAIAAcademy/ae-307/blob/main/labs/D1_4_scrape_per_device.ipynb)

### Day 2: Queues, quotas and placement

Slides: https://sdaiaacademy.github.io/ae-307/slides/day2.md

- **Session 1: Admission before scheduling**
  - Separate admission (who may start) from scheduling (where it runs)
  - Define cluster queues with nominal quotas for three teams
  - Read wait time per team and utilisation from a replay
  - [Lab 2.1: Three queues and a week of jobs (25 min)](https://colab.research.google.com/github/SDAIAAcademy/ae-307/blob/main/labs/D2_1_define_queues_quotas.ipynb)
- **Session 2: Borrowing and preemption**
  - Put queues in a cohort so that idle quota is lent
  - Configure reclaim so that a lender gets its quota back
  - Weigh shorter waits against work lost to eviction
  - [Lab 2.2: Borrowing, then reclaiming (25 min)](https://colab.research.google.com/github/SDAIAAcademy/ae-307/blob/main/labs/D2_2_enable_borrowing_between.ipynb)
- **Session 3: Gang and topology-aware placement**
  - Recognise a distributed job that is partly placed and blocked
  - Configure all-or-nothing admission for multi-worker jobs
  - Choose between a required and a preferred topology for a job
  - [Lab 2.3: Two jobs that block each other (25 min)](https://colab.research.google.com/github/SDAIAAcademy/ae-307/blob/main/labs/D2_3_submit_two_four.ipynb)
- **Session 4: Placement under data rules**
  - Translate a classification register into hosting zones and node labels
  - Write an admission policy that rejects a Restricted workload without a permitted zone
  - Test a policy with a violating and a compliant deployment
  - [Lab 2.4: Restricted workloads on permitted nodes (25 min)](https://colab.research.google.com/github/SDAIAAcademy/ae-307/blob/main/labs/D2_4_label_nodes_hosting.ipynb)

### Day 3: Serve and scale on the right signal

Slides: https://sdaiaacademy.github.io/ae-307/slides/day3.md

- **Session 1: Serving operators and weights as artefacts**
  - Describe what a serving operator creates from one resource
  - Deploy a model whose weights are pulled from an artefact registry
  - Pin weights by digest so that every replica loads the evaluated bytes
  - [Lab 3.1: Weights from a registry, through an operator (25 min)](https://colab.research.google.com/github/SDAIAAcademy/ae-307/blob/main/labs/D3_1_deploy_small_open.ipynb)
- **Session 2: Why processor load is the wrong signal**
  - Explain why processor load does not track the load of an inference engine
  - Configure autoscaling on an engine metric with the autoscaler's own formula
  - Compare policies by minutes over objective and replica-hours
  - [Lab 3.2: Three autoscaling signals, one morning (25 min)](https://colab.research.google.com/github/SDAIAAcademy/ae-307/blob/main/labs/D3_2_autoscale_processor_load.ipynb)
- **Session 3: Scale to zero and cold start**
  - Break a cold start into its phases and measure each
  - Show what cached weights change and what they do not
  - Choose a minimum replica count from measured cost and delay
  - [Lab 3.3: Cold start and the minimum replica count (25 min)](https://colab.research.google.com/github/SDAIAAcademy/ae-307/blob/main/labs/D3_3_measure_cold_start.ipynb)
- **Session 4: Node scaling by accelerator type**
  - Explain how pending pods drive node scale-up by accelerator type
  - Simulate node scaling and compute idle accelerator-hours
  - Choose a scale-down delay from pending time and idle hours
  - [Lab 3.4: Node scale-up by accelerator type (25 min)](https://colab.research.google.com/github/SDAIAAcademy/ae-307/blob/main/labs/D3_4_simulate_node_scale.ipynb)

### Day 4: Route, size and cost

Slides: https://sdaiaacademy.github.io/ae-307/slides/day4.md

- **Session 1: Load-aware inference gateways**
  - Explain what an endpoint picker reads that a load balancer does not
  - Write a picker that scores queue depth and prefix-cache state
  - Compare routing policies by goodput against an objective
  - [Lab 4.1: Round robin against an aware picker (25 min)](https://colab.research.google.com/github/SDAIAAcademy/ae-307/blob/main/labs/D4_1_replay_trace_through.ipynb)
- **Session 2: Priority and preemption between tenants**
  - Write priority classes that rank serving, deadline batch and training work
  - Replay a morning peak and read who was evicted and what work was lost
  - Choose a grace period from the work lost and the serving replicas kept waiting
  - [Lab 4.2: Priority classes and a morning of preemption (25 min)](https://colab.research.google.com/github/SDAIAAcademy/ae-307/blob/main/labs/D4_2_priority_preemption.ipynb)
- **Session 3: Accelerator capacity per device**
  - Compute memory for weights and for the key-value cache of one sequence
  - Derive sequences per accelerator from memory and from the engine's limit
  - Compute the devices a forecast peak needs, one replica per device, with headroom
  - [Lab 4.3: Memory, sequences per device and devices for the forecast (25 min)](https://colab.research.google.com/github/SDAIAAcademy/ae-307/blob/main/labs/D4_3_compute_memory_concurrency.ipynb)
- **Session 4: Cloud, on-premises or sovereign**
  - Compute monthly cost per accelerator for owned, cloud and sovereign capacity
  - Find the break-even utilisation between renting and owning
  - Compute the fleet's energy per thousand tokens and choose a hosting option under the placement rules
  - [Lab 4.4: Three hosting options and the bill (25 min)](https://colab.research.google.com/github/SDAIAAcademy/ae-307/blob/main/labs/D4_4_fill_cost_model.ipynb)

### Capstone: Capstone: a hardened cluster and its design review

Slides: https://sdaiaacademy.github.io/ae-307/slides/capstone.md

## Capstone

In pairs, harden a provided cluster for a training and an inference tenant; submit a public repository with a conformance audit backed by automated tests, measured scaling and routing results and a capacity and cost plan, then defend it in a 15-minute design review

**What you submit:** A public GitHub repository link per pair: the manifests, a conformance audit file whose evidence lines point at committed test output, the measured autoscaling and routing results, the capacity and cost plan, and the cluster event logs and test runs with timestamps. Then a 15-minute design review: 10 minutes of walkthrough, in which the pair re-runs one autoscaling test and explains a scheduling decision the assessor selects, and 5 minutes of questions.

**Rubric:**

- Conformance evidence: 25%
- Scheduling and quotas: 20%
- Autoscaling and routing measurements: 25%
- Capacity and cost plan: 20%
- Reproducibility: 10%

## Outcomes

- **LO1** Configure accelerator allocation, sharing and health tainting for two tenants on a container cluster, given a single-node cluster with simulated accelerators and a device driver that reports faults (Applied) Evidence: manifests and a test run showing allocation, sharing and the eviction of a pod from a tainted device
- **LO2** Configure queues, quotas, borrowing, all-or-nothing admission and priority classes with preemption for three tenants, given a recorded week of job submissions and a morning of serving demand (Applied) Evidence: a replay report with wait time per team, work lost to eviction and no distributed job left partly placed
- **LO3** Optimise autoscaling of an inference service on a queue or service-objective metric, including scale to zero and cold start, given a recorded traffic trace and a time-to-first-token objective (Performance) Evidence: a before-and-after comparison of minutes over objective and replica-hours
- **LO4** Evaluate an inference-aware gateway against round-robin routing for goodput, latency and the share of each tenant served within the objective, given a mixed interactive and batch trace replayed against several replicas (Performance) Evidence: a measured goodput table and a routing recommendation
- **LO5** Compute memory, concurrency, replica count, power and monthly cost for a serving workload under cloud, on-premises and sovereign-provider options, given model size, context length, a traffic forecast and price sheets (Applied) Evidence: a capacity and cost model that reproduces the reference figures within 10%
- **LO6** Design a placement policy driven by data classification and audit the cluster against the conformance checklist, given the authority's classification register and a provided cluster (Performance) Evidence: policy tests that reject a violating deployment and a conformance audit with automated evidence, defended in a design review

## Tools

- **Local cluster with simulated accelerators:** kind, k3d, KWOK, a dynamic resource allocation example driver
- **Batch admission and scheduling:** Kueue, KAI Scheduler, Volcano
- **Serving control plane and engine:** KServe, llm-d, vLLM, llama.cpp server
- **Autoscaling:** Horizontal Pod Autoscaler with custom metrics, KEDA
- **Inference-aware gateway:** Gateway API Inference Extension implementations, llm-d inference scheduler, Agent Router
- **Policy enforcement:** Kyverno, OPA Gatekeeper
- **Metrics and cost allocation:** Prometheus, OpenTelemetry Collector, OpenCost
- **Capacity modelling:** a Python notebook, a spreadsheet

## Prerequisites

- AE-205 Deploying AI Services: Containers, Serving and Monitoring
- AE-206 Machine Learning Systems on One Machine
- Deploys a containerised service to a local cluster with health probes and resource limits
- Estimates model memory from parameter count and numeric precision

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

---

SDAIA Academy · AI Engineering Track · Container Orchestration and Cloud Infrastructure for AI Workloads

Course version 2027.2.1 · engine 1.0.4 · built 2026-12-15 · commit 19d13ba
