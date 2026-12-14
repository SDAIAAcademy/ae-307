# %% [markdown]
# # Lab 4.4 · Three hosting options and the bill
#
# Day 4 · Session 4 (Cloud, on-premises or sovereign) · 25 min.
#
# The letter assistant needs five accelerators now and eight in a year. The authority can own them, rent them
# from a provider inside the Kingdom, or rent them from a global cloud. You fill the cost model
# from price sheets, find the utilisation at which owning beats renting, write a day's showback
# per tenant with energy per thousand tokens, strike the options the classification register
# forbids, and choose the scenario you will defend in the capstone.
#
# The price sheets are synthetic, in Saudi riyals. They are not quotations.
#
# AI policy: an assistant may check your arithmetic after you have done it; it does not fill the model.
#
# **Tasks**
# - [ ] Compute the on-premises cost per accelerator-month · 6 min
# - [ ] Price the same fleet in the cloud and at the sovereign provider · 4 min
# - [ ] Find the break-even utilisation · 5 min
# - [ ] Write showback per tenant with energy per thousand tokens · 6 min
# - [ ] Remove the options the register forbids and choose the capstone scenario · 4 min
# - [ ] ✱ Stretch · A one-year reservation in the cloud price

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

import csv, io, json
import labcluster as M

prices = M.load_json("price_sheets.json")
sizing = M.load_json("sizing_inputs.json")
reference = M.load_json("reference/cost.json")
HOURS = prices["hours_per_month"]
op, cloud, sovereign = prices["on_premises"], prices["cloud"], prices["sovereign"]
print(json.dumps({k: v for k, v in prices.items() if k != "_note"}, indent=1))

# %% [markdown]
# ## 1 · Owning: cost per accelerator-month
#
# An owned server costs the same every month whether it works or not, plus electricity that
# grows with use. Per server and month:
#
# - amortisation: purchase price over the amortisation months
# - maintenance: a share of the purchase price per year, over 12
# - staff: the share of an engineer the server needs, times the monthly cost
# - electricity: power in kW (idle, plus the difference to full times utilisation) x PUE x
#   hours in the month x price per kWh
#
# ✏️ **Exercise** · Return the cost per *accelerator* and month at a utilisation between 0 and 1.

# %%
def on_premises(utilisation: float) -> float:
    # BEGIN SOLUTION
    fixed = op["server_capex"] / op["amortisation_months"] + op["server_capex"] * op["maintenance_share_of_capex_per_year"] / 12 + op["staff_fte_per_server"] * op["staff_cost_per_fte_month"]
    kw = op["server_power_kw_idle"] + (op["server_power_kw_full"] - op["server_power_kw_idle"]) * utilisation
    return (fixed + kw * op["pue"] * HOURS * op["electricity_per_kwh"]) / op["accelerators_per_server"]
    # END SOLUTION

# %%
own_60 = M.attempt("d4_4_on_premises_60", on_premises, 0.6)
print(f"on-premises at 60% utilisation: {own_60:,.0f} SAR per accelerator-month (reference {reference['on_premises_per_accelerator_month_at_60']:,.0f})")
assert M.close(own_60, reference["on_premises_per_accelerator_month_at_60"])

def own(u):       # the reference curve, so that later cells run whatever the state of the exercise
    fixed = op["server_capex"] / op["amortisation_months"] + op["server_capex"] * op["maintenance_share_of_capex_per_year"] / 12 + op["staff_fte_per_server"] * op["staff_cost_per_fte_month"]
    return (fixed + (op["server_power_kw_idle"] + (op["server_power_kw_full"] - op["server_power_kw_idle"]) * u) * op["pue"] * HOURS * op["electricity_per_kwh"]) / op["accelerators_per_server"]

print(f"idle all month: {own(0):,.0f} SAR; full all month: {own(1):,.0f} SAR")

# %% [markdown]
# **Look at** the last line. An owned accelerator costs almost the same idle as busy.
# Electricity is a few percent of it.

# %% [markdown]
# ## 2 · Renting: the cloud and the sovereign provider
#
# Rented by the hour, an accelerator costs its rate for the hours it is on. With the autoscaling
# of Day 3 it is on for about the utilised share of the month. The sovereign provider also
# offers a committed price per month, used or not.
#
# ✏️ **Exercise** · Return the on-demand cost per accelerator and month at a utilisation, for a
# rate per accelerator-hour.

# %%
def on_demand(rate_per_hour: float, utilisation: float) -> float:
    # BEGIN SOLUTION
    return rate_per_hour * HOURS * utilisation
    # END SOLUTION

# %%
cloud_60 = M.attempt("d4_4_cloud_60", on_demand, cloud["on_demand_per_accelerator_hour"], 0.6)
assert M.close(cloud_60, reference["cloud_on_demand_per_accelerator_month_at_60"])

def rent(rate, u):
    return rate * HOURS * u

options = {
    "authority data centre (owned)": own,
    "sovereign provider, committed": lambda u: sovereign["committed_per_accelerator_month"],
    "sovereign provider, on demand": lambda u: rent(sovereign["on_demand_per_accelerator_hour"], u),
    "global cloud, on demand": lambda u: rent(cloud["on_demand_per_accelerator_hour"], u),
}
M.table([{"option": name, **{f"at {int(u * 100)}%": round(f(u)) for u in (0.15, 0.3, 0.6, 0.9)}} for name, f in options.items()], title="SAR per accelerator-month, by utilisation")

# %% [markdown]
# ## 3 · The break-even utilisation
#
# ✏️ **Exercise** · Return the utilisation, to 3 decimals, at which `rent_cost(u)` equals
# `own_cost(u)`. Below it renting is cheaper; above it owning is. Both are functions of `u`;
# halving the interval between 0 and 1 sixty times is enough.

# %%
def break_even(rent_cost, own_cost) -> float:
    # BEGIN SOLUTION
    lo, hi = 0.0, 1.0
    for _ in range(60):
        mid = (lo + hi) / 2
        if rent_cost(mid) < own_cost(mid):
            lo = mid
        else:
            hi = mid
    return round(lo, 3)
    # END SOLUTION

# %%
be_cloud = M.attempt("d4_4_break_even_cloud", break_even, options["global cloud, on demand"], own)
be_sovereign = M.attempt("d4_4_break_even_sovereign", break_even, options["sovereign provider, on demand"], own)
print(f"owning beats the global cloud on demand above {M.pct(be_cloud)} utilisation (reference {M.pct(reference['break_even_utilisation_cloud_vs_on_premises'])})")
print(f"owning beats the sovereign provider on demand above {M.pct(be_sovereign)} utilisation")
assert M.close(be_cloud, reference["break_even_utilisation_cloud_vs_on_premises"]) and be_sovereign < be_cloud

# %% [markdown]
# **Look at** where the letter assistant is. Day 3 ended with a fixed fleet one third used.

# %% [markdown]
# ## 4 · Showback and energy
#
# Showback tells each tenant what its use cost, without charging it. One day of the letter assistant on five
# owned accelerators, shared between the three clinics by the output tokens each generated.

# %%
day = M.load_jsonl("traffic_day.jsonl.gz")
tokens = {}
for r in day:
    tokens[r["tenant"]] = tokens.get(r["tenant"], 0) + r["output_tokens"]
FLEET = 5
capacity_tokens = FLEET * sizing["engine"]["output_tokens_per_second_at_that_concurrency"] * 86400
utilisation = sum(tokens.values()) / capacity_tokens
print("output tokens of the day:", {k: f"{v:,}" for k, v in tokens.items()})
print(f"utilisation of five accelerators over the day: {M.pct(utilisation)}")

# %% [markdown]
# ✏️ **Exercise** · Return a dict per tenant with `sar` (its share of the fleet's cost for the
# day, by output tokens, rounded to 2 decimals) and `sar_per_1000_tokens` (rounded to 4). The
# fleet's cost for the day is `fleet x cost_per_accelerator_month x 12 / 365`.

# %%
def showback(tokens: dict, fleet: int, cost_per_accelerator_month: float) -> dict:
    # BEGIN SOLUTION
    day_cost = fleet * cost_per_accelerator_month * 12 / 365
    total = sum(tokens.values())
    return {t: {"sar": round(day_cost * n / total, 2), "sar_per_1000_tokens": round(day_cost / total * 1000, 4)} for t, n in tokens.items()}
    # END SOLUTION

# %%
bill = M.attempt("d4_4_showback", showback, tokens, FLEET, own(utilisation))
dev = sizing["device"]
watts = dev["power_watts_idle"] + (dev["power_watts_full"] - dev["power_watts_idle"]) * utilisation
kwh_day = FLEET * watts / 1000 * 24 * op["pue"]
wh_per_1000 = kwh_day * 1000 / sum(tokens.values()) * 1000
M.table([{"tenant": t, "output tokens": f"{tokens[t]:,}", "SAR for the day": b["sar"], "SAR per 1,000 tokens": b["sar_per_1000_tokens"]} for t, b in bill.items()])
print(f"\nenergy: {kwh_day:.1f} kWh for the day including cooling, {wh_per_1000:.2f} Wh per 1,000 output tokens")
full_wh = dev["power_watts_full"] * op["pue"] / sizing["engine"]["output_tokens_per_second_at_that_concurrency"] / 3.6
print(f"the same fleet fully used: {full_wh:.2f} Wh per 1,000 output tokens")
assert M.close(sum(b["sar"] for b in bill.values()), FLEET * own(utilisation) * 12 / 365, 0.01)

# %% [markdown]
# **Look at** the two energy figures. An idle accelerator still draws power, so every token
# generated on a fleet that is mostly idle carries the idle hours with it. Utilisation is an
# energy figure as much as a cost figure.

# %% [markdown]
# ## 5 · What the register allows, and the choice
#
# Price is the second filter. The classification register is the first.
#
# ✏️ **Exercise** · Return the list of hosting zones in which the namespace `letters` may be
# processed, from the register rows (`namespace`, `permitted_zones` separated by `;`).

# %%
register = list(csv.DictReader(io.StringIO(M.read_text("classification_register.csv"))))

def permitted_zones(register: list, namespace: str) -> list:
    # BEGIN SOLUTION
    row = next(r for r in register if r["namespace"] == namespace)
    return row["permitted_zones"].split(";")
    # END SOLUTION

# %%
zones = M.attempt("d4_4_zones", permitted_zones, register, "letters")
zone_of = {"authority data centre (owned)": "authority-dc", "sovereign provider, committed": "sovereign-cloud", "sovereign provider, on demand": "sovereign-cloud", "global cloud, on demand": "global-cloud"}
rows = []
for name, f in options.items():
    allowed = zone_of[name] in zones
    rows.append({"option": name, "allowed for the letter assistant": "yes" if allowed else "no: Restricted data", "SAR a month, 5 accelerators at today's use": round(5 * f(utilisation)),
                 "8 accelerators at 60%": round(8 * f(0.6))})
M.table(rows)
assert zones == ["authority-dc", "sovereign-cloud"]
allowed = [r for r in rows if r["allowed for the letter assistant"] == "yes"]
cheapest_now = min(allowed, key=lambda r: r["SAR a month, 5 accelerators at today's use"])
cheapest_later = min(allowed, key=lambda r: r["8 accelerators at 60%"])
print(f"\ncheapest permitted option at today's use: {cheapest_now['option']}")
print(f"cheapest permitted option for 8 accelerators at 60%: {cheapest_later['option']}")

# %% [markdown]
# ✏️ **Exercise** · Choose the scenario you will defend in the capstone. Return a dict with
# `option` (one of the permitted names above), `utilisation_assumed` (a number between 0 and 1)
# and `reason` (one or two sentences that name a number from this lab).

# %%
def capstone_scenario() -> dict:
    # BEGIN SOLUTION
    return {"option": "sovereign provider, on demand", "utilisation_assumed": 0.23,
            "reason": "At 23% utilisation renting by the hour inside the Kingdom costs about half of owning; revisit when utilisation passes the break-even of 47%."}
    # END SOLUTION

# %%
scenario = M.attempt("d4_4_scenario", capstone_scenario)
print(scenario)
assert scenario["option"] in [r["option"] for r in allowed], "that option is not permitted for Restricted data"
assert 0 < scenario["utilisation_assumed"] <= 1 and len(scenario["reason"]) > 30
print("\n✅ a permitted option, an assumed utilisation and a reason: the first page of the capstone's capacity and cost plan")

# %% [markdown]
# ## ✱ Stretch
#
# The price sheet has a one-year reserved rate for the global cloud. A reserved accelerator is
# paid for every hour of the year. Add it to `options`, find its break-even against owning, and
# say for which of the authority's data assets it could be used at all.

# %% [markdown]
# ## Check yourself
#
# 1. Why does the owned accelerator cost nearly the same at 15% and at 90% utilisation?
# <details><summary>Answer</summary>Amortisation, maintenance and staff do not depend on use, and they are most of the cost. Electricity is the only part that moves.</details>
#
# 2. The global cloud is the cheapest row at low utilisation. Why is it not the answer?
# <details><summary>Answer</summary>Patient letters are Restricted and the register permits only the authority's data centre and the provider inside the Kingdom. Classification removes the option before price is compared.</details>
#
# 3. What would move your choice from renting to owning?
# <details><summary>Answer</summary>Utilisation above the break-even for a sustained period, which a second tenant on the same fleet (the nightly indexing run, training) can provide; or a requirement that only the authority's own site meets, such as Secret data.</details>
#
# ## Carry forward
#
# The capstone's capacity and cost plan starts from your scenario, the replica counts of lab 4.3
# and the showback table.
