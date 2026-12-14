"""The two observability checks of the audit. Both are yours to write.

Each takes the cluster K and returns (passed, text): a boolean, and the text that becomes
the evidence file. Keep the text free of pod names and of anything personal: tenants only.
"""

import labcluster as M


def accelerator_metrics(K):
    """CAPSTONE: a utilisation panel per tenant from the recorded scrapes (lab 1.4).

    M.load_jsonl("metrics_day.jsonl.gz") gives 96 scrapes; each has "text" in the exposition
    format. Report, per namespace, mean utilisation and peak device memory in use, and pass
    when every namespace that holds a device appears in the panel."""
    raise NotImplementedError("write checks.accelerator_metrics: a per-tenant utilisation panel from the recorded scrapes")


def ai_service_metrics(K):
    """CAPSTONE: the service's own metrics, collected in the exposition format.

    Replay a short window (M.serving.simulate), write the waiting and running gauges of each
    minute as exposition text with a namespace label, read the text back with your parser of
    lab 1.4, and pass when the values read back equal the values written."""
    raise NotImplementedError("write checks.ai_service_metrics: engine gauges written and read back in the exposition format")
