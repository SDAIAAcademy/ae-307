"""Writes the synthetic data of the case study, a regional public health authority, into labs/data/.

Standard library only, fixed seed: every run writes the same bytes. Nothing here is real: no
person, no organisation, no price and no measurement. The cluster states (data/states/*.yaml)
and the registry (data/registry.yaml) are written by _tools/make_states.py, not by this script.

    uv run python prepare_data.py
"""

from __future__ import annotations

import csv
import gzip
import json
import math
import random
from pathlib import Path

SEED = 307
DATA = Path(__file__).resolve().parent / "data"


def dump(name: str, obj) -> None:
    (DATA / name).write_text(json.dumps(obj, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")


def dump_jsonl_gz(name: str, rows) -> None:
    raw = "".join(json.dumps(r, ensure_ascii=False, separators=(",", ":")) + "\n" for r in rows).encode("utf-8")
    with open(DATA / name, "wb") as f:  # mtime=0 keeps the bytes identical on every run
        with gzip.GzipFile(fileobj=f, mode="wb", mtime=0, filename="") as gz:
            gz.write(raw)


def dump_jsonl(name: str, rows) -> None:
    (DATA / name).write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8", newline="\n")


# ----------------------------------------------------------------------------- engines
ENGINE_PROFILES = {
    "_note": "Synthetic latency profiles, shaped like a small open-weight model. Not measurements.",
    "processor": {"prefill_tokens_per_second": 150, "decode_tokens_per_second": 6, "slots": 1, "slowdown_per_sequence": 0.0},
    "accelerator": {"prefill_tokens_per_second": 5000, "decode_tokens_per_second": 38, "slots": 12, "slowdown_per_sequence": 0.05},
}

# ----------------------------------------------------------------------------- traffic
HOURLY_RATE = [0.01, 0.01, 0.01, 0.01, 0.01, 0.03, 0.15, 0.50, 0.95, 1.25, 1.30, 1.10,
               0.70, 0.90, 0.80, 0.60, 0.40, 0.25, 0.12, 0.06, 0.02, 0.02, 0.02, 0.02]
TENANTS = [("outpatient", 0.55), ("discharge", 0.30), ("referrals", 0.15)]


def templates(rng, tenants, per_tenant=4):
    out = {}
    for tenant in tenants:
        out[tenant] = [(f"{tenant}-t{i + 1}", rng.randrange(1400, 2001, 50)) for i in range(per_tenant)]
    return out


def rate_at(t: float) -> float:
    base = HOURLY_RATE[int(t // 3600) % 24]
    if 13 * 3600 <= t < 13 * 3600 + 360:  # the discharge round: six sharp minutes
        return 2.0
    return base


def traffic_day():
    rng = random.Random(SEED)
    tpl = templates(rng, [t for t, _ in TENANTS])
    rows, t, peak = [], 0.0, 2.0
    while True:
        t += rng.expovariate(peak)
        if t >= 86400:
            break
        if rng.random() > rate_at(t) / peak:
            continue
        tenant = rng.choices([x for x, _ in TENANTS], [w for _, w in TENANTS])[0]
        if 13 * 3600 <= t < 13 * 3600 + 360 and rng.random() < 0.7:
            tenant = "discharge"
        prefix_id, prefix_tokens = rng.choice(tpl[tenant])
        lang = "ar" if rng.random() < 0.7 else "en"
        out = rng.randrange(500, 1101)
        rows.append({"t": round(t, 2), "tenant": tenant, "kind": "interactive", "lang": lang, "prefix_id": prefix_id,
                     "prefix_tokens": prefix_tokens, "prompt_tokens": prefix_tokens + rng.randrange(150, 501),
                     "output_tokens": int(out * (1.15 if lang == "ar" else 1.0))})
    return rows


def trace_mixed():
    """One hour for day 4: interactive letters from two clinic groups and a batch tenant that
    re-summarises old letters for the first forty minutes."""
    rng = random.Random(SEED + 4)
    tpl = templates(rng, ["outpatient", "discharge", "records-batch"], per_tenant=3)
    rows = []
    for tenant, kind, rate, t_end in (("outpatient", "interactive", 0.55, 3600), ("discharge", "interactive", 0.35, 3600), ("records-batch", "batch", 0.75, 2400)):
        t = 0.0
        while True:
            t += rng.expovariate(rate)
            if t >= t_end:
                break
            prefix_id, prefix_tokens = rng.choice(tpl[tenant])
            out = rng.randrange(900, 1401) if kind == "batch" else rng.randrange(500, 1101)
            rows.append({"t": round(t, 2), "tenant": tenant, "kind": kind, "lang": "ar" if rng.random() < 0.7 else "en", "prefix_id": prefix_id,
                         "prefix_tokens": prefix_tokens, "prompt_tokens": prefix_tokens + rng.randrange(150, 501), "output_tokens": out})
    rows.sort(key=lambda r: r["t"])
    return rows


# ----------------------------------------------------------------------------- jobs
def jobs_week():
    """A week of job submissions, in minutes from Sunday 00:00 (the working week is Sunday to
    Thursday). Three teams: imaging (training), letters-dev (short evaluations and adapter
    tuning) and records (the nightly embedding run of the indexing job and ad hoc re-indexing)."""
    rng = random.Random(SEED + 2)
    jobs = []

    def add(team, ns, submit, workers, gpw, run, priority=0, kind="batch", deadline=None):
        jobs.append({"team": team, "namespace": ns, "submit_min": int(submit), "workers": workers, "gpus_per_worker": gpw,
                     "run_min": int(run), "priority": priority, "kind": kind, **({"deadline_min": deadline} if deadline else {})})

    # imaging: 150 jobs, bursts on Sunday and Monday mornings, long runs
    day_weights = [0.30, 0.26, 0.16, 0.14, 0.10, 0.02, 0.02]
    for _ in range(150):
        day = rng.choices(range(7), day_weights)[0]
        minute = day * 1440 + rng.triangular(8 * 60, 18 * 60, 9.5 * 60)
        shape = rng.choices(["single", "double", "distributed"], [0.60, 0.25, 0.15])[0]
        run = rng.triangular(30, 210, 70)
        if shape == "single":
            add("imaging", "imaging-train", minute, 1, 1, run, kind="training")
        elif shape == "double":
            add("imaging", "imaging-train", minute, 1, 2, run, kind="training")
        else:
            add("imaging", "imaging-train", minute, 4, 1, run * 0.8, kind="distributed-training")
    # letters-dev: 180 short jobs in working hours
    for _ in range(180):
        day = rng.choices(range(7), [0.22, 0.22, 0.2, 0.18, 0.16, 0.01, 0.01])[0]
        add("letters-dev", "letters-dev", day * 1440 + rng.uniform(8 * 60, 17.5 * 60), 1, 1, rng.uniform(5, 20), kind="evaluation")
    # records: the nightly run (four jobs of two devices, submitted an hour after midnight, due three and
    # a half hours later) and 62 ad hoc jobs
    for day in range(7):
        start = day * 1440 + 60
        for k in range(4):
            add("records", "indexer", start + k, 1, 2, rng.uniform(55, 70), priority=100, kind="nightly-embedding", deadline=day * 1440 + 270)
    for _ in range(62):
        day = rng.choices(range(7), [0.2, 0.2, 0.2, 0.2, 0.18, 0.01, 0.01])[0]
        add("records", "indexer", day * 1440 + rng.uniform(9 * 60, 16 * 60), 1, 1, rng.uniform(20, 60), kind="reindex")
    jobs.sort(key=lambda j: (j["submit_min"], j["team"], j["run_min"]))
    for i, j in enumerate(jobs):
        j["id"] = f"job-{i + 1:03d}"
    return [{"id": j["id"], **{k: v for k, v in j.items() if k != "id"}} for j in jobs]


# ----------------------------------------------------------------------------- metrics
ALLOCATION = {  # device -> (model, namespace, pod, hours allocated, behaviour)
    "gpu-0": ("S24", "indexer", "indexer-embed-nightly-x7k2p", (1, 5), "busy"),
    "gpu-1": ("S24", "letters-dev", "eval-runner-m4d9s", (8, 17), "bursty"),
    "gpu-2": ("L48", "letters", "letters-predictor-q8v2n", (0, 24), "traffic"),
    "gpu-3": ("L48", "letters", "letters-predictor-t5k7w", (0, 24), "traffic"),
    "gpu-4": ("L48", "imaging-train", "segment-train-b6r4z", (8, 22), "busy"),
    "gpu-5": ("L48", "imaging-train", "notebook-imaging-0", (0, 24), "idle"),
    "gpu-6": ("L48", "imaging-train", "detect-train-h2n8c", (0, 24), "busy"),
    "gpu-7": ("S24", "indexer", "indexer-embed-nightly-p3w6d", (1, 5), "busy"),
}
MEM = {"S24": 24, "L48": 48}


def metrics_day():
    """96 scrapes (one every 15 minutes) of the simulated exporter, in the Prometheus text format."""
    rng = random.Random(SEED + 1)
    scrapes, errors = [], 0
    mrns = [f"MRN-{rng.randrange(100000, 999999)}" for _ in range(40)]
    counts = {m: 0 for m in mrns}
    for i in range(96):
        hour = i / 4
        lines = [
            "# HELP accelerator_utilization_ratio Share of the last interval in which the device was computing.",
            "# TYPE accelerator_utilization_ratio gauge",
        ]
        rows = []
        for dev, (model, ns, pod, (h0, h1), how) in ALLOCATION.items():
            on = h0 <= hour < h1
            if not on:
                util, used, ns_, pod_ = 0.0, 0.3, "", ""
            elif how == "idle":
                util, used, ns_, pod_ = rng.uniform(0.0, 0.02), 1.2, ns, pod
            elif how == "traffic":
                util, used, ns_, pod_ = min(0.97, 0.04 + 0.68 * HOURLY_RATE[int(hour)] + rng.uniform(-0.03, 0.03)), 41.5, ns, pod
            elif how == "bursty":
                util, used, ns_, pod_ = (rng.uniform(0.5, 0.9) if rng.random() < 0.45 else rng.uniform(0.0, 0.05)), 14.0, ns, pod
            else:
                util, used, ns_, pod_ = rng.uniform(0.86, 0.97), MEM[model] * 0.82, ns, pod
            temp = 38 + 40 * util + rng.uniform(-1, 1)
            power = 60 + (290 if model == "L48" else 150) * util
            if dev == "gpu-3" and hour >= 14:
                temp += 14
            labels = f'device="{dev}",node="platform-lab-0",model="{model}",namespace="{ns_}",pod="{pod_}"'
            rows.append((labels, round(max(0.0, util), 3), round(used * 2**30), MEM[model] * 2**30, round(power, 1), round(temp, 1)))
        lines += [f"accelerator_utilization_ratio{{{l}}} {u}" for l, u, *_ in rows]
        lines += ["# HELP accelerator_memory_used_bytes Device memory in use.", "# TYPE accelerator_memory_used_bytes gauge"]
        lines += [f"accelerator_memory_used_bytes{{{l}}} {m}" for l, _, m, *_ in rows]
        lines += ["# HELP accelerator_memory_total_bytes Device memory installed.", "# TYPE accelerator_memory_total_bytes gauge"]
        lines += [f"accelerator_memory_total_bytes{{{l}}} {t}" for l, _, _, t, *_ in rows]
        lines += ["# HELP accelerator_power_watts Power drawn by the device.", "# TYPE accelerator_power_watts gauge"]
        lines += [f"accelerator_power_watts{{{l}}} {p}" for l, _, _, _, p, _ in rows]
        lines += ["# HELP accelerator_temperature_celsius Device temperature.", "# TYPE accelerator_temperature_celsius gauge"]
        lines += [f"accelerator_temperature_celsius{{{l}}} {c}" for l, *_, c in rows]
        if hour >= 14:
            errors += rng.randrange(0, 4)
        lines += ["# HELP accelerator_memory_errors_total Uncorrectable memory errors since the driver started.", "# TYPE accelerator_memory_errors_total counter",
                  f'accelerator_memory_errors_total{{device="gpu-3",node="platform-lab-0",model="L48"}} {errors}']
        lines += ["# HELP engine_requests_total Letters drafted, by clinic group.", "# TYPE engine_requests_total counter"]
        for _ in range(int(40 * HOURLY_RATE[int(hour)])):
            counts[rng.choice(mrns)] += 1
        for m in mrns[:6 + i % 5]:
            lines.append(f'engine_requests_total{{namespace="letters",pod="letters-predictor-q8v2n",clinic="outpatient",patient_mrn="{m}"}} {counts[m]}')
        scrapes.append({"i": i, "minute": i * 15, "text": "\n".join(lines) + "\n"})
    return scrapes


# ----------------------------------------------------------------------------- register, prices, sizing
REGISTER = [
    # asset, owner, classification, personal data, namespace, permitted hosting zones
    ("Patient letters and their source records", "Patient communications lead", "Restricted", "yes (health data)", "letters", "authority-dc;sovereign-cloud"),
    ("Letter-assistant adapter-tuning and evaluation sets (de-identified letters)", "Patient communications lead", "Restricted", "yes (pseudonymised)", "letters-dev", "authority-dc;sovereign-cloud"),
    ("Imaging studies with patient identifiers", "Imaging team lead", "Restricted", "yes (health data)", "imaging-train", "authority-dc;sovereign-cloud"),
    ("Public imaging benchmark sets", "Imaging team lead", "Public", "no", "imaging-public", "authority-dc;sovereign-cloud;global-cloud"),
    ("Clinical record index (embeddings of the indexing job)", "Records data engineer", "Restricted", "yes (health data)", "indexer", "authority-dc;sovereign-cloud"),
    ("Outbreak surveillance line lists", "Data protection officer", "Secret", "yes (health data)", "surveillance", "authority-dc"),
    ("Published service statistics", "Finance and capacity analyst", "Public", "no", "open-stats", "authority-dc;sovereign-cloud;global-cloud"),
]

PRICES = {
    "_note": "Synthetic price sheets in Saudi riyals (SAR) for teaching. Not a quotation and not a market price.",
    "hours_per_month": 730,
    "cloud": {"zone": "global-cloud", "label": "A global cloud region outside the Kingdom", "on_demand_per_accelerator_hour": 9.80, "reserved_one_year_per_accelerator_hour": 6.40},
    "sovereign": {"zone": "sovereign-cloud", "label": "A licensed provider inside the Kingdom", "committed_per_accelerator_month": 7900.0, "on_demand_per_accelerator_hour": 14.50},
    "on_premises": {
        "zone": "authority-dc", "label": "The authority's own data centre",
        "server_capex": 520000.0, "accelerators_per_server": 4, "amortisation_months": 48, "maintenance_share_of_capex_per_year": 0.12,
        "server_power_kw_full": 2.6, "server_power_kw_idle": 0.9, "pue": 1.4, "electricity_per_kwh": 0.30,
        "staff_fte_per_server": 0.125, "staff_cost_per_fte_month": 28000.0,
    },
}

SIZING = {
    "_note": "Synthetic model card and forecast for the letter assistant. The arithmetic of lab 4.3 starts here.",
    "model": {"name": "letters-s", "parameters": 8.0e9, "bytes_per_parameter": 2, "layers": 32, "kv_heads": 8, "head_dim": 128, "kv_bytes_per_value": 2},
    "context_tokens": 8192,
    "device": {"model": "L48", "memory_gib": 48, "usable_fraction": 0.90, "engine_overhead_gib": 2.0, "power_watts_full": 350, "power_watts_idle": 60},
    "engine": {"max_concurrency_within_objective": 12, "mean_request_seconds_at_that_concurrency": 33.0, "output_tokens_per_second_at_that_concurrency": 294},
    "forecast": {"peak_requests_per_second_now": 1.3, "peak_requests_per_second_in_12_months": 2.1, "target_utilisation": 0.75},
}


def sizing_reference():
    m, d, e, f = SIZING["model"], SIZING["device"], SIZING["engine"], SIZING["forecast"]
    weights_gib = m["parameters"] * m["bytes_per_parameter"] / 2**30
    kv_per_token = 2 * m["layers"] * m["kv_heads"] * m["head_dim"] * m["kv_bytes_per_value"]
    kv_per_seq_gib = kv_per_token * SIZING["context_tokens"] / 2**30
    free = d["memory_gib"] * d["usable_fraction"] - weights_gib - d["engine_overhead_gib"]
    by_memory = int(free // kv_per_seq_gib)
    conc = min(by_memory, e["max_concurrency_within_objective"])
    out = {"weights_gib": round(weights_gib, 2), "kv_bytes_per_token": kv_per_token, "kv_gib_per_sequence": round(kv_per_seq_gib, 3),
           "sequences_by_memory": by_memory, "concurrency_per_accelerator": conc}
    for key in ("now", "in_12_months"):
        peak = f[f"peak_requests_per_second_{key}"]
        in_flight = peak * e["mean_request_seconds_at_that_concurrency"]
        out[f"replicas_{key}"] = math.ceil(in_flight / (conc * f["target_utilisation"]))
    return out


def cost_reference():
    p, op = PRICES, PRICES["on_premises"]
    h = p["hours_per_month"]
    fixed = op["server_capex"] / op["amortisation_months"] + op["server_capex"] * op["maintenance_share_of_capex_per_year"] / 12 + op["staff_fte_per_server"] * op["staff_cost_per_fte_month"]

    def on_prem(util):
        kw = op["server_power_kw_idle"] + (op["server_power_kw_full"] - op["server_power_kw_idle"]) * util
        return (fixed + kw * op["pue"] * h * op["electricity_per_kwh"]) / op["accelerators_per_server"]

    lo, hi = 0.0, 1.0
    for _ in range(60):  # utilisation at which on-demand cloud costs what the owned accelerator costs
        mid = (lo + hi) / 2
        if p["cloud"]["on_demand_per_accelerator_hour"] * h * mid < on_prem(mid):
            lo = mid
        else:
            hi = mid
    return {
        "on_premises_per_accelerator_month_at_60": round(on_prem(0.6), 0),
        "cloud_on_demand_per_accelerator_month_at_60": round(p["cloud"]["on_demand_per_accelerator_hour"] * h * 0.6, 0),
        "sovereign_committed_per_accelerator_month": p["sovereign"]["committed_per_accelerator_month"],
        "break_even_utilisation_cloud_vs_on_premises": round(lo, 3),
    }


# ----------------------------------------------------------------------------- node demand for lab 3.4
def node_demand():
    """Devices wanted over one day, every five minutes, by accelerator type: L48 for the letter assistant
    replicas and imaging jobs, S24 for the embedding run and evaluations."""
    rng = random.Random(SEED + 3)
    rows = []
    for step in range(288):
        hour = step / 12
        l48 = 2 + round(4.2 * HOURLY_RATE[int(hour)] / 1.3) + (2 if 9 <= hour < 21 else 1)
        if 13 <= hour < 13.5:
            l48 += 2
        s24 = (6 if 1 <= hour < 5 else 0) + (1 if 8 <= hour < 17 and rng.random() < 0.6 else 0)
        rows.append({"minute": step * 5, "L48": l48, "S24": s24})
    return rows


NODE_GROUPS = {
    "_note": "Synthetic node groups. A group is scaled as a whole node; provisioning takes minutes.",
    "groups": [
        {"name": "l48-x4", "accelerator": "L48", "devices_per_node": 4, "provision_minutes": 7, "min_nodes": 1, "max_nodes": 4},
        {"name": "s24-x2", "accelerator": "S24", "devices_per_node": 2, "provision_minutes": 4, "min_nodes": 0, "max_nodes": 4},
    ],
}


# ----------------------------------------------------------------------------- the morning of lab 4.2
def morning_devices():
    """The morning ramp on the five 48 GiB devices: the letter assistant's wanted replicas minute by minute,
    the last job of the nightly run and two imaging training jobs. Designed, not sampled."""
    wanted = []
    for m in range(240):
        wanted.append(1 if m < 10 else 2 if m < 20 else 3 if m < 35 else 4 if m < 50 else 5 if m < 180 else 4 if m < 195 else 3 if m < 210 else 2)
    return {
        "_note": "Synthetic morning on the platform's five 48 GiB devices, minute 0 when the first clinics open. Not a measurement.",
        "devices": 5,
        "minutes": 240,
        "cold_start_s": 45,
        "checkpoint_write_s": 75,
        "letters_start_replicas": 1,
        "letters_desired": wanted,
        "jobs": [
            {"name": "indexer-night-4", "tenant": "records", "devices": 2, "work_min": 100, "done_min": 72, "checkpoint_every_min": 30,
             "started_min": -72, "submitted_min": -72, "running_at_start": True, "deadline_min": 45},
            {"name": "imaging-train-17", "tenant": "imaging", "devices": 2, "work_min": 480, "done_min": 190, "checkpoint_every_min": 30,
             "started_min": -190, "submitted_min": -190, "running_at_start": True},
            {"name": "imaging-train-18", "tenant": "imaging", "devices": 2, "work_min": 90, "done_min": 0, "checkpoint_every_min": 30,
             "submitted_min": -20},
        ],
    }


def main():
    DATA.mkdir(exist_ok=True)
    (DATA / "reference").mkdir(exist_ok=True)
    dump("engine_profiles.json", ENGINE_PROFILES)
    dump_jsonl_gz("traffic_day.jsonl.gz", traffic_day())
    dump_jsonl_gz("trace_mixed.jsonl.gz", trace_mixed())
    dump_jsonl("jobs_week.jsonl", jobs_week())
    dump_jsonl_gz("metrics_day.jsonl.gz", metrics_day())
    with open(DATA / "classification_register.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["asset", "owner", "classification", "personal_data", "namespace", "permitted_zones"])
        w.writerows(REGISTER)
    dump("price_sheets.json", PRICES)
    dump("sizing_inputs.json", SIZING)
    dump("node_groups.json", NODE_GROUPS)
    dump_jsonl("node_demand_day.jsonl", node_demand())
    dump("morning_devices.json", morning_devices())
    dump("reference/sizing.json", sizing_reference())
    dump("reference/cost.json", cost_reference())
    print("wrote", ", ".join(sorted(p.name for p in DATA.iterdir() if p.is_file())))
    print("sizing reference:", sizing_reference())
    print("cost reference:", cost_reference())


if __name__ == "__main__":
    main()
