# Container Orchestration and Cloud Infrastructure for AI Workloads: labs

Hands-on notebooks for the SDAIA Academy course **AE-307 Container Orchestration and Cloud Infrastructure for AI Workloads
(تنسيق الحاويات والبنية السحابية لأحمال عمل الذكاء الاصطناعي)**. Every lab works on the shared AI platform
of a fictional **regional public health authority (هيئة صحية إقليمية عامة)**, the case organisation: eight accelerators,
a letter-drafting assistant (the letter assistant), an imaging training team and a nightly indexing job.

**Nothing here needs an accelerator, a container runtime, a model download or an API key.** The labs run on a laptop
processor or a Colab CPU runtime with two Python packages. They drive a deterministic emulator of a cluster
(`labs/labcluster/`) that accepts manifests of the real APIs, and replay recorded, synthetic traffic against a synthetic
latency profile of a serving engine. No lab runs or calls a model.

## Quick start

**Google Colab.** Open a notebook from the [course page](https://sdaiaacademy.github.io/ae-307/). Its first cell clones
this repository; `pyyaml` and `matplotlib` are already in Colab.

**Locally.**

```bash
git clone https://github.com/SDAIAAcademy/ae-307
cd ae-307/labs
uv sync                  # creates the environment from pyproject.toml; uv.lock pins every version
uv run jupyter lab
```

Run `00_setup_check.ipynb` once before Day 1.

## Notebooks

| Unit | Session | Notebook |
|---|---|---|
| Day 1 | Session 1 · Why AI workloads strain a cluster | [`D1_1_create_single_node.ipynb`](https://colab.research.google.com/github/SDAIAAcademy/ae-307/blob/main/labs/D1_1_create_single_node.ipynb) |
| Day 1 | Session 2 · Requesting devices through resource claims | [`D1_2_request_simulated_accelerator.ipynb`](https://colab.research.google.com/github/SDAIAAcademy/ae-307/blob/main/labs/D1_2_request_simulated_accelerator.ipynb) |
| Day 1 | Session 3 · Sharing and isolating devices | [`D1_3_share_one_device.ipynb`](https://colab.research.google.com/github/SDAIAAcademy/ae-307/blob/main/labs/D1_3_share_one_device.ipynb) |
| Day 1 | Session 4 · Accelerator metrics | [`D1_4_scrape_per_device.ipynb`](https://colab.research.google.com/github/SDAIAAcademy/ae-307/blob/main/labs/D1_4_scrape_per_device.ipynb) |
| Day 2 | Session 1 · Admission before scheduling | [`D2_1_define_queues_quotas.ipynb`](https://colab.research.google.com/github/SDAIAAcademy/ae-307/blob/main/labs/D2_1_define_queues_quotas.ipynb) |
| Day 2 | Session 2 · Borrowing and preemption | [`D2_2_enable_borrowing_between.ipynb`](https://colab.research.google.com/github/SDAIAAcademy/ae-307/blob/main/labs/D2_2_enable_borrowing_between.ipynb) |
| Day 2 | Session 3 · Gang and topology-aware placement | [`D2_3_submit_two_four.ipynb`](https://colab.research.google.com/github/SDAIAAcademy/ae-307/blob/main/labs/D2_3_submit_two_four.ipynb) |
| Day 2 | Session 4 · Placement under data rules | [`D2_4_label_nodes_hosting.ipynb`](https://colab.research.google.com/github/SDAIAAcademy/ae-307/blob/main/labs/D2_4_label_nodes_hosting.ipynb) |
| Day 3 | Session 1 · Serving operators and weights as artefacts | [`D3_1_deploy_small_open.ipynb`](https://colab.research.google.com/github/SDAIAAcademy/ae-307/blob/main/labs/D3_1_deploy_small_open.ipynb) |
| Day 3 | Session 2 · Why processor load is the wrong signal | [`D3_2_autoscale_processor_load.ipynb`](https://colab.research.google.com/github/SDAIAAcademy/ae-307/blob/main/labs/D3_2_autoscale_processor_load.ipynb) |
| Day 3 | Session 3 · Scale to zero and cold start | [`D3_3_measure_cold_start.ipynb`](https://colab.research.google.com/github/SDAIAAcademy/ae-307/blob/main/labs/D3_3_measure_cold_start.ipynb) |
| Day 3 | Session 4 · Node scaling by accelerator type | [`D3_4_simulate_node_scale.ipynb`](https://colab.research.google.com/github/SDAIAAcademy/ae-307/blob/main/labs/D3_4_simulate_node_scale.ipynb) |
| Day 4 | Session 1 · Load-aware inference gateways | [`D4_1_replay_trace_through.ipynb`](https://colab.research.google.com/github/SDAIAAcademy/ae-307/blob/main/labs/D4_1_replay_trace_through.ipynb) |
| Day 4 | Session 2 · Priority and preemption between tenants | [`D4_2_priority_preemption.ipynb`](https://colab.research.google.com/github/SDAIAAcademy/ae-307/blob/main/labs/D4_2_priority_preemption.ipynb) |
| Day 4 | Session 3 · Accelerator capacity per device | [`D4_3_compute_memory_concurrency.ipynb`](https://colab.research.google.com/github/SDAIAAcademy/ae-307/blob/main/labs/D4_3_compute_memory_concurrency.ipynb) |
| Day 4 | Session 4 · Cloud, on-premises or sovereign | [`D4_4_fill_cost_model.ipynb`](https://colab.research.google.com/github/SDAIAAcademy/ae-307/blob/main/labs/D4_4_fill_cost_model.ipynb) |

The capstone kit is in [`capstone/`](capstone/README.md).

## How a lab works

- **A supplied state.** Each lab starts from its own cluster state (`data/states/`) or data file, so a lab does not
  depend on having finished the one before.
- **Exercises.** A cell marked ✏️ holds a function that raises `NotImplementedError` until you write it. The cell after
  it checks your result.
- **A safety net.** If an exercise is not written, the check says so and continues with the reference result from
  `data/reference/`, so every later cell still runs. `LAB_STRICT=1` turns the net off.
- **Solutions.** The finished notebooks are in `solutions/`. The capstone has a trainer's reference in
  `solutions/capstone/`, with the evidence files of its audit run.
- **AI policy.** In the labs an assistant may explain a manifest or an error; it does not write the configuration.
  Lab 4.3, the capacity arithmetic, is done without AI assistance.

## The emulator, plainly

`labcluster.Cluster` is a model written for this course. It stores objects, validates the fields the labs use, schedules
pods, allocates devices to claims, evaluates a subset of CEL for selectors and admission policies, admits jobs through
queues, and emulates one serving operator. `labcluster.serving`, `labcluster.queues`, `labcluster.nodes` and `labcluster.priority` are
deterministic simulators for traffic, the job week, node groups and pod priority with preemption. The numbers they produce are properties of synthetic data and
synthetic profiles: they show the shape of a trade-off and are not measurements of any product.

[`cluster/README.md`](cluster/README.md) describes the route to a real local cluster with simulated accelerators, for
trainers. That route was not run when the course was built.

## Data

Everything under `data/` is synthetic and is written by `prepare_data.py` (seed 307) and `_tools/make_states.py`:
a day of 33,646 letter requests, a mixed hour of 5,066, a week of 420 jobs, 96 metric scrapes, a classification
register, node groups and a day of device demand, a morning on five held devices, a model card with a traffic forecast, and price sheets in Saudi
riyals that are not quotations. No real person, organisation, price or measurement appears in it.

## For authors

The notebooks are generated from the percent-format sources in `_src/` by `_tools/py2nb.py`
(`uv run python _tools/py2nb.py` from `labs/`), which also writes the solutions to `solutions/`. Edit the sources, not
the notebooks. A solution run that rewrites the reference results:
`LAB_STRICT=1 LAB_WRITE_REF=1 uv run python _src/<name>.py`.
