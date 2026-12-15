"""A deterministic model of node scaling for accelerator pods, minute by minute.

Demand is the number of devices of each accelerator type that pods ask for (data/
node_demand_day.jsonl, one row every five minutes). Node groups (data/node_groups.json) grow by
whole nodes and take minutes to provision. An *expander* decides which group grows:

    expander(pending, groups) -> {group name: nodes to add}

`pending` maps an accelerator type to the devices asked for and not covered by nodes that are
ready or already being provisioned.
"""

from __future__ import annotations

import math


def ignore_type(pending: dict, groups: list) -> dict:
    """An expander that counts pending devices and ignores their type: it grows the group with
    the smallest node first, as a least-cost rule does when every pod asks for 'one device'."""
    need = sum(pending.values())
    if need <= 0:
        return {}
    smallest = min(groups, key=lambda g: g["devices_per_node"])
    return {smallest["name"]: math.ceil(need / smallest["devices_per_node"])}


def simulate(demand: list, groups: list, *, fixed: dict | None = None, expander=None, scale_down_delay_min: int = 10) -> dict:
    """Replay a day of demand.

    fixed                  {group name: nodes} for a fleet that never changes; or
    expander               a function as described above, for an autoscaled fleet
    scale_down_delay_min   minutes a node must be unneeded before it is removed
    """
    if (fixed is None) == (expander is None):
        raise ValueError("give either fixed= or expander=")
    by_name = {g["name"]: g for g in groups}
    types = sorted({g["accelerator"] for g in groups})
    ready = {g["name"]: (fixed[g["name"]] if fixed is not None else g["min_nodes"]) for g in groups}
    provisioning: list = []                      # (ready at minute, group name)
    unneeded_since = {g["name"]: None for g in groups}
    step = demand[1]["minute"] - demand[0]["minute"] if len(demand) > 1 else 5
    horizon = demand[-1]["minute"] + step
    rows = {d["minute"]: d for d in demand}
    current = demand[0]
    idle = {t: 0.0 for t in types}
    pending_minutes = {t: 0.0 for t in types}
    node_minutes = {g["name"]: 0 for g in groups}
    events, timeline, peak_nodes = [], [], dict(ready)
    wrong_type_nodes = 0

    def capacity(t, include_provisioning=False):
        c = sum(ready[g["name"]] * g["devices_per_node"] for g in groups if g["accelerator"] == t)
        if include_provisioning:
            c += sum(by_name[n]["devices_per_node"] for _, n in provisioning if by_name[n]["accelerator"] == t)
        return c

    for minute in range(horizon):
        current = rows.get(minute, current)
        for item in [p for p in provisioning if p[0] <= minute]:
            provisioning.remove(item)
            ready[item[1]] += 1
            events.append({"minute": minute, "event": "node ready", "group": item[1]})
        if expander is not None:
            pending = {t: max(0, current[t] - capacity(t, True)) for t in types}
            if any(pending.values()):
                for name, n in (expander(dict(pending), [dict(g) for g in groups]) or {}).items():
                    g = by_name[name]
                    in_flight = sum(1 for _, x in provisioning if x == name)
                    n = max(0, min(int(n), g["max_nodes"] - ready[name] - in_flight))
                    if n and pending.get(g["accelerator"], 0) == 0:
                        wrong_type_nodes += n
                    for _ in range(n):
                        provisioning.append((minute + g["provision_minutes"], name))
                    if n:
                        events.append({"minute": minute, "event": f"scale up by {n}", "group": name})
            for g in groups:
                name, t = g["name"], g["accelerator"]
                spare = capacity(t) - current[t]
                if ready[name] > g["min_nodes"] and spare >= g["devices_per_node"]:
                    if unneeded_since[name] is None:
                        unneeded_since[name] = minute
                    if minute - unneeded_since[name] >= scale_down_delay_min:
                        ready[name] -= 1
                        unneeded_since[name] = None
                        events.append({"minute": minute, "event": "node removed", "group": name})
                else:
                    unneeded_since[name] = None
        for t in types:
            cap = capacity(t)
            served = min(cap, current[t])
            idle[t] += (cap - served) / 60
            pending_minutes[t] += current[t] - served
        for name in ready:
            node_minutes[name] += ready[name]
            peak_nodes[name] = max(peak_nodes[name], ready[name])
        if minute % step == 0:
            timeline.append({"minute": minute, **{f"demand {t}": current[t] for t in types}, **{f"devices {t}": capacity(t) for t in types}})
    device_hours = {t: sum(node_minutes[g["name"]] * g["devices_per_node"] for g in groups if g["accelerator"] == t) / 60 for t in types}
    return {
        "idle_accelerator_hours": round(sum(idle.values()), 1),
        "idle_by_type": {t: round(v, 1) for t, v in idle.items()},
        "pending_device_minutes": round(sum(pending_minutes.values())),
        "pending_by_type": {t: round(v) for t, v in pending_minutes.items()},
        "accelerator_hours_paid": round(sum(device_hours.values()), 1),
        "peak_nodes": peak_nodes,
        "nodes_of_the_wrong_type": wrong_type_nodes,
        "scale_ups": sum(1 for e in events if e["event"].startswith("scale up")),
        "events": events,
        "timeline": timeline,
    }


def headline(result: dict) -> dict:
    return {k: result[k] for k in ("accelerator_hours_paid", "idle_accelerator_hours", "pending_device_minutes", "nodes_of_the_wrong_type", "scale_ups")}
