"""The two policies the audit measures. Both start as the weak baseline; replace them.

CAPSTONE: expander  decides which node group grows (lab 3.4)
CAPSTONE: picker    decides which replica gets a request (lab 4.1)
"""

import labcluster as M

SCALE_DOWN_DELAY_MIN = 10        # CAPSTONE: choose it from a sweep and say why in your plan

_round_robin = M.serving.round_robin()


def expander(pending: dict, groups: list) -> dict:
    """pending: {accelerator type: devices not covered}; return {group name: nodes to add}."""
    return M.nodes.ignore_type(pending, groups)          # CAPSTONE: scale by accelerator type


def picker(replicas: list, request: dict):
    """Return the replica that serves this request."""
    return _round_robin(replicas, request)               # CAPSTONE: read the queue and the prefix cache
