# %% [markdown]
# # Lab 1.4 · A utilisation panel per tenant
#
# Day 1 · Session 4 (Accelerator metrics) · 25 min.
#
# The platform lead, who owns the platform, is told every week that the platform is full. You scrape
# the simulated accelerator exporter for one day, parse its text format yourself, and build a
# panel per tenant. It shows who holds devices and who uses them, and it turns up one label
# that must never leave the cluster.
#
# AI policy: an assistant may explain an error; it does not write the code.
#
# **Tasks**
# - [ ] Scrape once and parse the exposition format · 6 min
# - [ ] Collect the day and compute utilisation per device · 5 min
# - [ ] Build the panel per tenant: device-hours held and utilisation · 6 min
# - [ ] Find the device that is held and idle · 4 min
# - [ ] Find the label that carries personal data and drop it · 4 min
# - [ ] ✱ Stretch · Energy per tenant from the power metric

# %%
import os, sys, subprocess
from pathlib import Path

IN_COLAB = "google.colab" in sys.modules
if IN_COLAB:
    REPO_URL = "https://github.com/SDAIAAcademy/ae-307.git"
    if not Path("/content/ae-307").exists():
        subprocess.run(["git", "clone", "-q", REPO_URL, "/content/ae-307"], check=True)
    os.chdir("/content/ae-307/labs")
else:
    while not Path("_tools").exists() and Path.cwd() != Path.cwd().parent:
        os.chdir("..")  # solutions/ notebooks run from labs/
sys.path.insert(0, os.getcwd())

import re
import labcluster as M

scrapes = M.load_jsonl("metrics_day.jsonl.gz")   # 96 scrapes, one every 15 minutes
print(len(scrapes), "scrapes;", "the first lines of scrape 40:\n")
print("\n".join(scrapes[40]["text"].splitlines()[:6]))

# %% [markdown]
# ## 1 · Parse the exposition format
#
# A metrics endpoint answers in plain text: comment lines that start with `#`, then one sample
# per line, `name{label="value",...} number`. This is the standard, machine-readable format the
# conformance checklist asks an accelerator metrics solution to expose.
#
# ✏️ **Exercise** · Return one dict per sample: `{"name": ..., "labels": {...}, "value": float}`.
# Skip comment lines and empty lines.

# %%
def parse_exposition(text: str) -> list:
    # BEGIN SOLUTION
    samples = []
    for line in text.splitlines():
        if not line or line.startswith("#"):
            continue
        m = re.fullmatch(r'(\w+)\{(.*)\}\s+(\S+)', line)
        labels = dict(re.findall(r'(\w+)="([^"]*)"', m.group(2)))
        samples.append({"name": m.group(1), "labels": labels, "value": float(m.group(3))})
    return samples
    # END SOLUTION

# %%
try:
    one = parse_exposition(scrapes[40]["text"])
except NotImplementedError:
    if M.STRICT:
        raise
    one = None
    print("[safety net] parse_exposition is not written yet: the cells below use M.parse_exposition")
parse = parse_exposition if one is not None else M.parse_exposition
one = parse(scrapes[40]["text"])
util = [s for s in one if s["name"] == "accelerator_utilization_ratio"]
assert len(util) == 8 and util[2]["labels"]["device"] == "gpu-2" and 0 <= util[2]["value"] <= 1
print(len(one), "samples in one scrape;", sorted({s["name"] for s in one}))

# %% [markdown]
# ## 2 · Utilisation per device over the day
#
# ✏️ **Exercise** · From all scrapes, return `{device: mean utilisation}` for the metric
# `accelerator_utilization_ratio`, rounded to 3 decimals.

# %%
day = [parse(s["text"]) for s in scrapes]

def utilisation_per_device(day) -> dict:
    # BEGIN SOLUTION
    total = {}
    for samples in day:
        for s in samples:
            if s["name"] == "accelerator_utilization_ratio":
                total.setdefault(s["labels"]["device"], []).append(s["value"])
    return {d: round(sum(v) / len(v), 3) for d, v in sorted(total.items())}
    # END SOLUTION

# %%
per_device = M.attempt("d1_4_per_device", utilisation_per_device, day)
M.table([{"device": d, "mean utilisation": M.pct(u)} for d, u in per_device.items()])
platform = sum(per_device.values()) / len(per_device)
assert len(per_device) == 8 and 0.30 < platform < 0.50, platform
print(f"\nThe platform that is 'full' computed {M.pct(platform)} of the day.")

# %% [markdown]
# ## 3 · The panel per tenant
#
# A device is *held* in a scrape when its `namespace` label is not empty. One scrape stands for
# a quarter of an hour.
#
# ✏️ **Exercise** · Return `{namespace: {"device_hours_held": h, "utilisation_while_held": u}}`:
# the hours of device time each namespace held, and the mean utilisation over those samples
# (3 decimals).

# %%
def panel_per_tenant(day) -> dict:
    # BEGIN SOLUTION
    held = {}
    for samples in day:
        for s in samples:
            ns = s["labels"].get("namespace")
            if s["name"] == "accelerator_utilization_ratio" and ns:
                held.setdefault(ns, []).append(s["value"])
    return {ns: {"device_hours_held": len(v) * 0.25, "utilisation_while_held": round(sum(v) / len(v), 3)} for ns, v in sorted(held.items())}
    # END SOLUTION

# %%
panel = M.attempt("d1_4_panel", panel_per_tenant, day)
M.table([{"tenant": ns, "device-hours held": r["device_hours_held"], "utilisation while held": M.pct(r["utilisation_while_held"])} for ns, r in panel.items()])
assert panel["imaging-train"]["device_hours_held"] == 62.0 and panel["letters"]["device_hours_held"] == 48.0, panel
total_held = sum(r["device_hours_held"] for r in panel.values())
print(f"\nheld: {total_held:.0f} of {8 * 24} device-hours ({M.pct(total_held / 192)})")

import matplotlib.pyplot as plt
fig, ax = plt.subplots(figsize=(7, 2.6))
names = list(panel)
ax.barh(names, [panel[n]["device_hours_held"] for n in names], color="#c9d6df", label="held")
ax.barh(names, [panel[n]["device_hours_held"] * panel[n]["utilisation_while_held"] for n in names], color="#1b8354", label="used")
ax.set_xlabel("device-hours in one day"); ax.legend(); fig.tight_layout()
M.show(fig)

# %% [markdown]
# **Look at** the gap between held and used for each tenant. A queue (day 2) decides who may
# hold; this panel says whether holding was worth it.

# %% [markdown]
# ## 4 · Held and idle
#
# ✏️ **Exercise** · Return a list of `{"device", "namespace", "pod", "hours_held", "utilisation"}`
# for every (device, pod) pair that was held for at least 20 hours with a mean utilisation
# under 5% (3 decimals).

# %%
def held_and_idle(day) -> list:
    # BEGIN SOLUTION
    pairs = {}
    for samples in day:
        for s in samples:
            l = s["labels"]
            if s["name"] == "accelerator_utilization_ratio" and l.get("namespace"):
                pairs.setdefault((l["device"], l["namespace"], l["pod"]), []).append(s["value"])
    out = []
    for (device, ns, pod), v in sorted(pairs.items()):
        if len(v) * 0.25 >= 20 and sum(v) / len(v) < 0.05:
            out.append({"device": device, "namespace": ns, "pod": pod, "hours_held": len(v) * 0.25, "utilisation": round(sum(v) / len(v), 3)})
    return out
    # END SOLUTION

# %%
idle = M.attempt("d1_4_idle", held_and_idle, day)
M.table(idle)
assert [i["device"] for i in idle] == ["gpu-5"] and idle[0]["pod"] == "notebook-imaging-0"
print("\n✅ one 48 GiB device was held all day by a notebook and computed about 1% of the time")

# %% [markdown]
# ## 5 · A label that must not be there
#
# Every label value becomes a time series and is copied to every system that stores metrics.
#
# ✏️ **Exercise** · Return the sorted names of labels, over all samples of the day, whose values
# look like a medical record number (`MRN-` followed by digits).

# %%
def labels_with_record_numbers(day) -> list:
    # BEGIN SOLUTION
    bad = set()
    for samples in day:
        for s in samples:
            for k, v in s["labels"].items():
                if re.fullmatch(r"MRN-\d+", v):
                    bad.add(k)
    return sorted(bad)
    # END SOLUTION

# %%
bad = M.attempt("d1_4_bad_labels", labels_with_record_numbers, day)
series = {(s["name"], tuple(sorted(s["labels"].items()))) for samples in day for s in samples if any(k in bad for k in s["labels"])}
print("labels carrying record numbers:", bad, "·", len(series), "time series created by them in one day")
assert bad == ["patient_mrn"]
relabel = {"action": "labeldrop", "regex": "patient_mrn"}
print("the scrape configuration gets:", relabel, "and the engine team is asked to stop emitting the label")
print("✅ per-tenant metrics carry no personal data")

# %% [markdown]
# ## ✱ Stretch
#
# `accelerator_power_watts` is in every scrape. Compute the energy of the day per tenant in
# kilowatt-hours (watts x 0.25 h per sample / 1000), and the energy drawn by devices nobody held.

# %% [markdown]
# ## Check yourself
#
# 1. The platform computed under a third of the day and is "full". How can both be true?
# <details><summary>Answer</summary>Full means held: devices are allocated to pods. Utilisation means computing. A device held by an idle notebook is unavailable and unused at once.</details>
#
# 2. Is 97% utilisation proof that a tenant's device is well used?
# <details><summary>Answer</summary>No. Utilisation says the device was busy, not that the work was needed or efficient. It is the first question, not the last: day 4 uses goodput for that.</details>
#
# 3. Why is dropping the label at scrape time not enough?
# <details><summary>Answer</summary>The engine still emits it, so any other collector reads it. Drop it at the scrape to stop the copy today, and remove it at the source.</details>
#
# ## Carry forward
#
# Utilisation returns in lab 4.4, where it decides between owning and renting. Splitting a bill
# between tenants is showback, taught in AE-312.
