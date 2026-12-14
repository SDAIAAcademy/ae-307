"""Trainer's reference for the two observability checks of the capstone audit."""

import io
from contextlib import redirect_stdout

import labcluster as M


def _table(rows) -> str:
    with redirect_stdout(io.StringIO()) as out:
        M.table(rows)
    return out.getvalue().rstrip()


def accelerator_metrics(K):
    scrapes = M.load_jsonl("metrics_day.jsonl.gz")
    utilisation, memory = {}, {}
    for scrape in scrapes:
        for sample in M.parse_exposition(scrape["text"]):
            ns = sample["labels"].get("namespace")
            if not ns:
                continue                                   # a device nobody holds
            if sample["name"] == "accelerator_utilization_ratio":
                utilisation.setdefault(ns, []).append(sample["value"])
            elif sample["name"] == "accelerator_memory_used_bytes":
                memory[ns] = max(memory.get(ns, 0.0), sample["value"])
    rows = [{"tenant namespace": ns, "samples": len(v), "mean utilisation": M.pct(sum(v) / len(v)), "peak device memory in use": M.fmt_gi(memory.get(ns, 0.0))}
            for ns, v in sorted(utilisation.items())]
    text = _table(rows) + f"\n\n{len(scrapes)} scrapes of the recorded day; labels kept: namespace only (no pod names, no personal data)"
    return len(rows) >= 2 and all(r["samples"] > 0 for r in rows), text


def ai_service_metrics(K):
    day = M.load_jsonl("traffic_day.jsonl.gz")
    result = M.serving.simulate(day, replicas=2, start_s=9 * 3600, end_s=9 * 3600 + 600)
    written, lines = [], ["# TYPE engine_requests_waiting gauge", "# TYPE engine_replicas gauge"]
    for m in result.minutes:
        for name, value in (("engine_requests_waiting", m["queue_total"]), ("engine_replicas", m["replicas"])):
            lines.append(f'{name}{{namespace="letters",minute="{m["minute"]}"}} {float(value)}')
            written.append((name, str(m["minute"]), float(value)))
    text = "\n".join(lines)
    read = [(s["name"], s["labels"]["minute"], s["value"]) for s in M.parse_exposition(text)]
    return read == written and len(read) == 20, text + f"\n\n{len(read)} samples written and read back unchanged"
