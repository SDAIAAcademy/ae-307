"""Helpers of the AE-307 labs: the Mihwar lab cluster (an emulator), the job replay, the serving
and gateway simulators, the priority and preemption model of lab 4.2, and the small functions
every notebook uses.

    import mihwar as M
    K = M.Cluster.load("1.2")        # a supplied state
    K.apply(manifest_text)           # as kubectl apply -f
    K.get("pods")                    # as kubectl get pods -A

Environment: MIHWAR_QUICK=1 shortens the replays; MIHWAR_STRICT=1 (solution runs) turns the
safety net off, so an unfinished exercise stops the run."""

from __future__ import annotations

import gzip
import json
import os
import sys
from pathlib import Path

from .cel import CelError, Quantity, evaluate as cel, parse_quantity
from . import nodes, priority, queues, serving
from .cluster import DRIVER, PLUGIN_RESOURCE, ApplyError, Cluster, Forbidden, fmt_gi, table

if "ipykernel" not in sys.modules:
    os.environ.setdefault("MPLBACKEND", "Agg")  # a script run draws no window
    # A script whose output goes to a file on Windows would otherwise write in the local code
    # page, which has no check marks, and stop at the first one.
    for _stream in (sys.stdout, sys.stderr):
        try:
            _stream.reconfigure(encoding="utf-8")
        except (AttributeError, ValueError):
            pass

LABS = Path(__file__).resolve().parents[1]
DATA = LABS / "data"
QUICK = os.environ.get("MIHWAR_QUICK", "0") == "1"
STRICT = os.environ.get("MIHWAR_STRICT", "0") == "1"
_WRITE_REF = os.environ.get("MIHWAR_WRITE_REF", "0") == "1"

__all__ = [
    "serving", "queues", "nodes", "priority", "Cluster", "ApplyError", "Forbidden", "CelError", "Quantity", "cel", "parse_quantity", "table", "fmt_gi",
    "DRIVER", "PLUGIN_RESOURCE", "DATA", "QUICK", "pick", "attempt", "reference", "load_json", "load_jsonl",
    "read_text", "parse_exposition", "STRICT", "expect_refused", "show", "pct", "close",
]


def pick(full, quick):
    """The full value, or the small one in quick mode."""
    return quick if QUICK else full


def load_json(name: str):
    return json.loads((DATA / name).read_text(encoding="utf-8"))


def load_jsonl(name: str):
    """Rows of a JSON Lines file under data/ (plain or .gz)."""
    opener = gzip.open if name.endswith(".gz") else open
    with opener(DATA / name, "rt", encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


def read_text(name: str) -> str:
    return (DATA / name).read_text(encoding="utf-8")


def reference(name: str):
    """The reference result of an exercise, written by the trainer's solution run."""
    return json.loads((DATA / "reference" / f"{name}.json").read_text(encoding="utf-8"))


def attempt(name: str, fn, *args, **kwargs):
    """Run an exercise function. If it is not written yet, say so and return the reference
    result, so that every later cell still runs."""
    try:
        result = fn(*args, **kwargs)
    except NotImplementedError:
        if STRICT:
            raise
        print(f"[safety net] {fn.__name__} is not written yet: using the reference result '{name}'")
        return reference(name)
    if _WRITE_REF:
        path = DATA / "reference" / f"{name}.json"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(result, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    return result


def expect_refused(fn, *args, **kwargs) -> str:
    """Call fn and return the refusal message; fail if the cluster accepted the request."""
    try:
        fn(*args, **kwargs)
    except ApplyError as e:
        print(e)
        return str(e)
    raise AssertionError("the cluster accepted a request it should have refused")


def pct(x: float) -> str:
    return f"{100 * x:.1f}%"


def close(a: float, b: float, rel: float = 0.10) -> bool:
    """True when a is within rel (10% by default) of b."""
    return abs(a - b) <= rel * abs(b)


def show(fig=None):
    """Show a matplotlib figure in a notebook; close it quietly in a script run."""
    import matplotlib.pyplot as plt

    if "inline" in plt.get_backend().lower() or "ipympl" in plt.get_backend().lower():
        plt.show()
    else:
        plt.close("all")


def parse_exposition(text: str) -> list:
    """Samples of a Prometheus text exposition: [{"name", "labels", "value"}]. Lab 1.4 writes its own."""
    import re

    out = []
    for line in text.splitlines():
        m = re.fullmatch(r'(\w+)\{(.*)\}\s+(\S+)', line)
        if m and not line.startswith("#"):
            out.append({"name": m.group(1), "labels": dict(re.findall(r'(\w+)="([^"]*)"', m.group(2))), "value": float(m.group(3))})
    return out
