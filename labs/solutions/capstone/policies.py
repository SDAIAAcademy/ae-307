"""Trainer's reference for the two measured policies of the capstone audit."""

import math

SCALE_DOWN_DELAY_MIN = 20        # the knee of the sweep in lab 3.4


def expander(pending: dict, groups: list) -> dict:
    return {g["name"]: math.ceil(pending[g["accelerator"]] / g["devices_per_node"]) for g in groups if pending.get(g["accelerator"], 0) > 0}


def picker(replicas: list, request: dict, weight: float = 0.1):
    def score(r):
        return r.n_queued + r.n_running / r.slots - (weight if r.has_prefix(request["prefix_id"]) else 0.0)
    return min(replicas, key=lambda r: (score(r), r.id))
