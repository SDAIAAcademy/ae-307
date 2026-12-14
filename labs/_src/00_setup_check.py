# %% [markdown]
# # Setup check
#
# Run this notebook once before day 1. It needs no key and no account: no lab calls a model.
# It imports the helper package, loads one supplied cluster state and reads every data file.
# Every line should end with ✅.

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

# %%
problems = []

def check(label, fn):
    try:
        print(f"✅ {label}: {fn()}")
    except Exception as e:  # noqa: BLE001
        problems.append(label)
        print(f"❌ {label}: {type(e).__name__}: {e}")

check("Python", lambda: sys.version.split()[0])
check("PyYAML", lambda: __import__("yaml").__version__)
check("matplotlib", lambda: __import__("matplotlib").__version__)
check("helper package", lambda: __import__("labcluster").__name__)

# %%
import labcluster as M

check("cluster state 1.1", lambda: f"{len(M.Cluster.load('1.1').get('devices', show=False))} simulated accelerators")
check("recorded week of jobs", lambda: f"{len(M.load_jsonl('jobs_week.jsonl'))} jobs")
check("recorded day of letters", lambda: f"{len(M.load_jsonl('traffic_day.jsonl.gz'))} requests")
check("mixed trace", lambda: f"{len(M.load_jsonl('trace_mixed.jsonl.gz'))} requests")
check("exporter scrapes", lambda: f"{len(M.load_jsonl('metrics_day.jsonl.gz'))} scrapes")
check("classification register", lambda: f"{len(M.read_text('classification_register.csv').splitlines()) - 1} assets")
check("price sheets", lambda: ", ".join(k for k in M.load_json('price_sheets.json') if not k.startswith('_') and k != 'hours_per_month'))
check("engine profiles", lambda: ", ".join(k for k in M.serving.profiles() if not k.startswith('_')))

# %%
assert not problems, f"fix before day 1: {problems}"
print("\nAll set. Open D1_1_create_single_node.ipynb on day 1.")
