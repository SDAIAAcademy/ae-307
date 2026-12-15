"""Platform lab cluster: a deterministic emulator of the parts of a Kubernetes control plane the
labs touch. It accepts the same manifests a real cluster does (for the kinds listed in KINDS),
places pods on nodes, allocates simulated accelerators through device classes and resource
claims, applies device taints, and runs admission policies. Nothing here talks to a network:
every lab runs on a laptop processor or in Colab, and the same manifests can be applied to a
real cluster by the route described in labs/cluster/README.md."""

from __future__ import annotations

import copy
import hashlib
from pathlib import Path

import yaml

from .cel import CelError, Quantity, evaluate, parse_quantity

DRIVER = "gpu.sim.platform.example"
PLUGIN_RESOURCE = "sim.platform.example/gpu"
MEM_ANNOTATION = "sim.platform.example/device-memory"
LAZY_ANNOTATION = "sim.platform.example/device-memory-lazy"
QUEUE_LABEL = "kueue.x-k8s.io/queue-name"
REQUIRED_TOPOLOGY = "kueue.x-k8s.io/podset-required-topology"
RACK_LABEL = "platform.example/rack"

# kind -> (served apiVersion, plural, namespaced)
KINDS = {
    "Namespace": ("v1", "namespaces", False),
    "Node": ("v1", "nodes", False),
    "Pod": ("v1", "pods", True),
    "Service": ("v1", "services", True),
    "ConfigMap": ("v1", "configmaps", True),
    "Deployment": ("apps/v1", "deployments", True),
    "Job": ("batch/v1", "jobs", True),
    "ResourceSlice": ("resource.k8s.io/v1", "resourceslices", False),
    "DeviceClass": ("resource.k8s.io/v1", "deviceclasses", False),
    "ResourceClaim": ("resource.k8s.io/v1", "resourceclaims", True),
    "ResourceClaimTemplate": ("resource.k8s.io/v1", "resourceclaimtemplates", True),
    "DeviceTaintRule": ("resource.k8s.io/v1", "devicetaintrules", False),
    "ValidatingAdmissionPolicy": ("admissionregistration.k8s.io/v1", "validatingadmissionpolicies", False),
    "ValidatingAdmissionPolicyBinding": ("admissionregistration.k8s.io/v1", "validatingadmissionpolicybindings", False),
    "InferenceService": ("serving.kserve.io/v1beta1", "inferenceservices", True),
    "ResourceFlavor": ("kueue.x-k8s.io/v1beta2", "resourceflavors", False),
    "ClusterQueue": ("kueue.x-k8s.io/v1beta2", "clusterqueues", False),
    "LocalQueue": ("kueue.x-k8s.io/v1beta2", "localqueues", True),
    "ScaledObject": ("keda.sh/v1alpha1", "scaledobjects", True),
    "HorizontalPodAutoscaler": ("autoscaling/v2", "horizontalpodautoscalers", True),
    "InferencePool": ("inference.networking.k8s.io/v1", "inferencepools", True),
}
_SINGULAR = {k: v[1][:-1] if not v[1].endswith("ies") else v[1][:-3] + "y" for k, v in KINDS.items()}
_SINGULAR["DeviceClass"] = "deviceclass"
_ALIASES = {"po": "Pod", "deploy": "Deployment", "ns": "Namespace", "no": "Node", "isvc": "InferenceService"}
for _k, (_v, _plural, _n) in KINDS.items():
    _ALIASES[_k.lower()] = _k
    _ALIASES[_plural] = _k

# Fields the API server would refuse: a strict schema for the kinds participants write by hand.
_REQUEST_KEYS = {"deviceClassName", "selectors", "allocationMode", "count", "adminAccess", "tolerations", "capacity"}
_SPEC_KEYS = {
    "DeviceClass": {"selectors", "config", "extendedResourceName"},
    "ResourceClaim": {"devices"},
    "ResourceClaimTemplate": {"spec", "metadata"},
    "DeviceTaintRule": {"deviceSelector", "taint"},
    "ValidatingAdmissionPolicy": {"failurePolicy", "matchConstraints", "validations", "variables", "paramKind", "matchConditions", "auditAnnotations"},
    "ValidatingAdmissionPolicyBinding": {"policyName", "validationActions", "matchResources", "paramRef"},
}


class ApplyError(Exception):
    """What kubectl would print when the API server refuses a manifest."""


class Forbidden(ApplyError):
    """An admission policy denied the request."""


def _name(obj):
    return obj.get("metadata", {}).get("name", "")


def _ns(obj):
    return obj.get("metadata", {}).get("namespace", "default")


def _group(kind):
    version = KINDS[kind][0]
    return version.split("/")[0] if "/" in version else ""


def _short(kind):
    g = _group(kind)
    return _SINGULAR[kind] + (f".{g}" if g else "")


def fmt_gi(n_bytes: float) -> str:
    return f"{n_bytes / 2**30:.0f}Gi"


def table(rows, columns=None, title=None):
    """Print a list of dicts as an aligned table and return the rows."""
    if title:
        print(title)
    if not rows:
        print("No resources found.")
        return rows
    columns = columns or list(rows[0].keys())
    widths = [max(len(str(c)), *(len(str(r.get(c, ""))) for r in rows)) for c in columns]
    print("   ".join(str(c).upper().ljust(w) for c, w in zip(columns, widths)).rstrip())
    for r in rows:
        print("   ".join(str(r.get(c, "")).ljust(w) for c, w in zip(columns, widths)).rstrip())
    return rows


class Registry:
    """An artefact registry holding model weights as OCI artefacts (emulated)."""

    def __init__(self, data: dict | None = None):
        data = data or {}
        self.repos = copy.deepcopy(data.get("repositories", {}))
        self.pull_megabytes_per_second = data.get("pull_megabytes_per_second", 120)

    def tags(self, repo):
        r = self.repos[repo]
        return [{"tag": t, "digest": d, **r["manifests"][d]} for t, d in sorted(r["tags"].items())]

    def retag(self, repo, tag, digest):
        if digest not in self.repos[repo]["manifests"]:
            raise KeyError(digest)
        self.repos[repo]["tags"][tag] = digest

    def resolve(self, ref: str) -> dict:
        """'oci://host/repo:tag' or 'oci://host/repo@sha256:...' -> the manifest with its digest."""
        if not str(ref).startswith("oci://"):
            raise ApplyError(f'storageUri "{ref}": this registry serves oci:// references only')
        path = ref[len("oci://"):]
        if "@" in path:
            repo, digest = path.split("@", 1)
            pinned = True
        else:
            repo, _, tag = path.rpartition(":")
            if not repo or "/" in tag:
                repo, tag = path, "latest"
            digest, pinned = self.repos.get(repo, {}).get("tags", {}).get(tag), False
        entry = self.repos.get(repo, {}).get("manifests", {}).get(digest)
        if entry is None:
            raise ApplyError(f'storageUri "{ref}": manifest unknown in the registry')
        return {"repository": repo, "digest": digest, "pinned": pinned, **entry}


class Driver:
    """The simulated device driver: it publishes devices and reports their health."""

    def __init__(self, cluster):
        self.cluster = cluster

    def report_fault(self, device: str, reason: str = "uncorrectable-memory-errors"):
        """The driver sees a fault and publishes a taint with effect None: a report, not an action."""
        for sl in self.cluster._kind("ResourceSlice"):
            for dev in sl["spec"]["devices"]:
                if dev["name"] == device:
                    dev.setdefault("taints", []).append({"key": f"{DRIVER}/unhealthy", "value": reason, "effect": "None"})
                    self.cluster._event("Warning", f"device/{device}", "DeviceFault", f"driver {DRIVER} reports {reason}; taint published with effect None")
                    self.cluster._reconcile()
                    return
        raise KeyError(f"no device named {device}")


class Cluster:
    def __init__(self, name="platform-lab"):
        self.name = name
        self.objects: dict[tuple, dict] = {}
        self.log: list[dict] = []
        self.now = 0
        self._serial = 0
        self.quiet = False
        self.registry = Registry()
        self.driver = Driver(self)

    # ---------------------------------------------------------------- loading
    @classmethod
    def load(cls, state: str):
        """Start from a supplied state: labs/data/states/<state>.yaml."""
        root = Path(__file__).resolve().parents[1] / "data"
        self = cls()
        reg = root / "registry.yaml"
        if reg.exists():
            self.registry = Registry(yaml.safe_load(reg.read_text(encoding="utf-8")))
        self.quiet = True
        self.apply((root / "states" / f"{state}.yaml").read_text(encoding="utf-8"), admit=False)
        self.quiet = False
        self.log.clear()
        return self

    # ---------------------------------------------------------------- store
    def _key(self, kind, name, ns=None):
        return (kind, (ns or "default") if KINDS[kind][2] else "", name)

    def _kind(self, kind, ns=None):
        objs = [o for (k, n, _), o in self.objects.items() if k == kind and (ns is None or n == ns or not KINDS[kind][2])]
        return sorted(objs, key=lambda o: o.get("_serial", 0))

    def _find(self, kind, name, ns=None):
        return self.objects.get(self._key(kind, name, ns))

    def _event(self, etype, obj, reason, message):
        self.log.append({"t": self.now, "type": etype, "object": obj, "reason": reason, "message": message})

    def _say(self, text):
        if not self.quiet:
            print(text)

    @staticmethod
    def kind_of(word: str) -> str:
        k = _ALIASES.get(word) or _ALIASES.get(word.lower())
        if not k:
            raise ApplyError(f'error: the server doesn\'t have a resource type "{word}"')
        return k

    # ---------------------------------------------------------------- apply
    def apply(self, manifests, admit=True, dry_run=False):
        """Apply one or more YAML documents (text, a dict or a list of dicts).
        Prints one line per object as kubectl does; raises ApplyError or Forbidden."""
        if isinstance(manifests, str):
            try:
                docs = [d for d in yaml.safe_load_all(manifests) if d]
            except yaml.YAMLError as e:
                raise ApplyError(f"error: the manifest is not valid YAML: {e}") from None
        else:
            docs = manifests if isinstance(manifests, list) else [manifests]
        results = []
        for doc in docs:
            if not isinstance(doc, dict):
                raise ApplyError("error: a manifest must be a YAML mapping with apiVersion, kind and metadata")
            doc = copy.deepcopy(doc)
            kind = self._validate(doc)
            if admit:
                self._admit(kind, doc)
            key = self._key(kind, _name(doc), _ns(doc))
            verb = "configured" if key in self.objects else "created"
            if not dry_run:
                if verb == "created":
                    self._serial += 1
                    doc["_serial"] = self._serial
                else:
                    doc["_serial"] = self.objects[key]["_serial"]
                    if "status" in self.objects[key] and kind != "Node":
                        doc["status"] = self.objects[key]["status"]
                self.objects[key] = doc
            line = f"{_short(kind)}/{_name(doc)} {verb}" + (" (dry run)" if dry_run else "")
            results.append(line)
            self._say(line)
        if not dry_run:
            self._reconcile()
        return results

    def _validate(self, doc) -> str:
        kind = doc.get("kind")
        if kind not in KINDS:
            raise ApplyError(f'error: no matches for kind "{kind}" (this lab cluster serves: {", ".join(sorted(KINDS))})')
        served = KINDS[kind][0]
        if doc.get("apiVersion") != served:
            raise ApplyError(f'error: resource mapping not found for kind "{kind}" in version "{doc.get("apiVersion")}": this cluster serves {served}')
        if not _name(doc):
            raise ApplyError(f"error: {kind}: metadata.name is required")
        if KINDS[kind][2]:
            doc.setdefault("metadata", {}).setdefault("namespace", "default")
            if not self._find("Namespace", _ns(doc)) and _ns(doc) not in ("default", "kube-system"):
                raise ApplyError(f'Error from server (NotFound): namespaces "{_ns(doc)}" not found')
        if kind in _SPEC_KEYS:
            unknown = set(doc.get("spec", {})) - _SPEC_KEYS[kind]
            if unknown:
                raise ApplyError(f'Error from server (BadRequest): strict decoding error: unknown field "spec.{sorted(unknown)[0]}" in {kind}')
        if kind in ("ResourceClaim", "ResourceClaimTemplate"):
            spec = doc.get("spec", {}) if kind == "ResourceClaim" else doc.get("spec", {}).get("spec", {})
            requests = (spec.get("devices") or {}).get("requests", [])
            if not requests:
                raise ApplyError(f'The {kind} "{_name(doc)}" is invalid: spec.devices.requests: Required value')
            for i, r in enumerate(requests):
                stray = set(r) - {"name", "exactly", "firstAvailable"}
                if stray:
                    hint = ' (in resource.k8s.io/v1 it belongs under "exactly")' if stray & _REQUEST_KEYS else ""
                    raise ApplyError(f'Error from server (BadRequest): strict decoding error: unknown field "spec.devices.requests[{i}].{sorted(stray)[0]}"{hint}')
                ex = r.get("exactly") or {}
                if not r.get("name") or not ex.get("deviceClassName"):
                    raise ApplyError(f'The {kind} "{_name(doc)}" is invalid: spec.devices.requests[{i}]: name and exactly.deviceClassName are required')
                for s in ex.get("selectors", []):
                    self._check_cel((s.get("cel") or {}).get("expression", ""), f"spec.devices.requests[{i}].exactly.selectors")
        if kind == "DeviceClass":
            for s in doc.get("spec", {}).get("selectors", []):
                self._check_cel((s.get("cel") or {}).get("expression", ""), "spec.selectors")
        if kind == "DeviceTaintRule":
            taint = doc.get("spec", {}).get("taint", {})
            if taint.get("effect") not in ("NoSchedule", "NoExecute", "None"):
                raise ApplyError(f'The DeviceTaintRule "{_name(doc)}" is invalid: spec.taint.effect: Unsupported value: "{taint.get("effect")}": supported values: "NoExecute", "NoSchedule", "None"')
            if not taint.get("key"):
                raise ApplyError(f'The DeviceTaintRule "{_name(doc)}" is invalid: spec.taint.key: Required value')
        if kind == "Deployment":
            tpl = doc.get("spec", {}).get("template", {})
            sel = doc.get("spec", {}).get("selector", {}).get("matchLabels")
            if not sel or not tpl.get("spec", {}).get("containers"):
                raise ApplyError(f'The Deployment "{_name(doc)}" is invalid: spec.selector.matchLabels and spec.template.spec.containers are required')
            labels = tpl.get("metadata", {}).get("labels", {})
            if any(labels.get(k) != v for k, v in sel.items()):
                raise ApplyError(f'The Deployment "{_name(doc)}" is invalid: spec.template.metadata.labels: Invalid value: `selector` does not match template `labels`')
        if kind == "InferenceService":
            uri = doc.get("spec", {}).get("predictor", {}).get("model", {}).get("storageUri")
            if not uri:
                raise ApplyError(f'The InferenceService "{_name(doc)}" is invalid: spec.predictor.model.storageUri: Required value')
            self.registry.resolve(uri)
        return kind

    @staticmethod
    def _check_cel(expr, where):
        if not str(expr).strip():
            raise ApplyError(f"{where}: cel.expression: Required value")
        probe = {"driver": DRIVER, "attributes": {DRIVER: {"model": "", "index": 0, "rack": ""}}, "capacity": {DRIVER: {"memory": "0"}}}
        try:
            evaluate(expr, device=_device_view(probe))
        except CelError as e:
            raise ApplyError(f"{where}: Invalid value: {e}") from None

    # ---------------------------------------------------------------- admission policies
    def _admit(self, kind, doc):
        group, plural = _group(kind), KINDS[kind][1]
        ns_obj = self._find("Namespace", _ns(doc)) or {"metadata": {"name": _ns(doc), "labels": {}}}
        for binding in self._kind("ValidatingAdmissionPolicyBinding"):
            policy = self._find("ValidatingAdmissionPolicy", binding["spec"].get("policyName", ""))
            if not policy:
                continue
            rules = policy["spec"].get("matchConstraints", {}).get("resourceRules", [])
            if not any((group in r.get("apiGroups", []) or "*" in r.get("apiGroups", [])) and (plural in r.get("resources", []) or "*" in r.get("resources", [])) for r in rules):
                continue
            want = binding["spec"].get("matchResources", {}).get("namespaceSelector", {}).get("matchLabels", {})
            have = ns_obj.get("metadata", {}).get("labels", {}) or {}
            if any(have.get(k) != v for k, v in want.items()):
                continue
            for v in policy["spec"].get("validations", []):
                try:
                    ok = bool(evaluate(v["expression"], object=doc, namespaceObject=ns_obj))
                    why = v.get("message", f"failed expression: {v['expression'].strip()}")
                except CelError as e:
                    ok, why = False, f"expression error: {e}"
                if ok:
                    continue
                actions = binding["spec"].get("validationActions", ["Deny"])
                text = f"ValidatingAdmissionPolicy '{_name(policy)}' with binding '{_name(binding)}' denied request: {why}"
                if "Deny" in actions:
                    self._event("Warning", f"{_short(kind)}/{_name(doc)}", "PolicyDenied", text)
                    raise Forbidden(f'Error from server (Forbidden): {plural}{"." + group if group else ""} "{_name(doc)}" is forbidden: {text}')
                self._event("Warning", f"{_short(kind)}/{_name(doc)}", "PolicyAudit", f"{'/'.join(actions)} only, request allowed: {why}")
                if "Warn" in actions:
                    self._say(f"Warning: {why}")

    # ---------------------------------------------------------------- verbs
    def delete(self, kind, name, ns="default"):
        kind = self.kind_of(kind)
        key = self._key(kind, name, ns)
        if key not in self.objects:
            raise ApplyError(f'Error from server (NotFound): {KINDS[kind][1]} "{name}" not found')
        del self.objects[key]
        self._say(f'{_short(kind)} "{name}" deleted')
        self._reconcile()

    def label(self, kind, name, labels: dict, ns="default"):
        kind = self.kind_of(kind)
        obj = self._find(kind, name, ns)
        if not obj:
            raise ApplyError(f'Error from server (NotFound): {KINDS[kind][1]} "{name}" not found')
        obj.setdefault("metadata", {}).setdefault("labels", {}).update(labels)
        self._say(f"{_short(kind)}/{name} labeled")
        self._reconcile()

    def raw(self, kind, name, ns="default"):
        """The stored object, as `kubectl get -o yaml` would return it."""
        obj = self._find(self.kind_of(kind), name, ns)
        if obj is None:
            raise ApplyError(f'Error from server (NotFound): {kind} "{name}" not found')
        return {k: v for k, v in copy.deepcopy(obj).items() if not k.startswith("_")}

    def events(self, n=12, show=True):
        rows = [{"type": e["type"], "object": e["object"], "reason": e["reason"], "message": e["message"]} for e in self.log[-n:]]
        return table(rows) if show else rows

    def get(self, what, ns=None, show=True):
        """`kubectl get <what>`: prints a table and returns its rows. Also: get("devices")."""
        if what == "devices":
            rows = self._device_rows()
        else:
            kind = self.kind_of(what)
            rows = [self._row(kind, o) for o in self._kind(kind, ns)]
        return table(rows) if show else rows

    def _row(self, kind, o):
        st = o.get("status", {})
        if kind == "Pod":
            return {"namespace": _ns(o), "name": _name(o), "status": st.get("phase", "Pending"), "node": st.get("node", ""), "devices": ",".join(st.get("devices", [])), "message": st.get("message", "")}
        if kind == "Node":
            alloc = st.get("allocatable", {})
            return {"name": _name(o), "labels": ",".join(f"{k.split('/')[-1]}={v}" for k, v in sorted(o["metadata"].get("labels", {}).items())), "cpu": alloc.get("cpu", ""), "memory": alloc.get("memory", ""), PLUGIN_RESOURCE: alloc.get(PLUGIN_RESOURCE, 0)}
        if kind == "Deployment":
            pods = self._owned(o)
            return {"namespace": _ns(o), "name": _name(o), "ready": f"{sum(p['status'].get('phase') == 'Running' for p in pods)}/{o['spec'].get('replicas', 1)}"}
        if kind == "Job":
            pods = self._owned(o)
            ready = sum(p["status"].get("phase") == "Running" for p in pods)
            want = o["spec"].get("parallelism", 1)
            if st.get("complete"):
                state = "Complete"
            elif QUEUE_LABEL in o["metadata"].get("labels", {}) and not st.get("admitted"):
                state = "Suspended"
            elif ready == want:
                state = "Running"
            elif ready:
                state = "Stuck"
            else:
                state = "Pending"
            racks = sorted({(self._find("Node", p["status"]["node"]) or {}).get("metadata", {}).get("labels", {}).get(RACK_LABEL, "") for p in pods if p["status"].get("node")})
            return {"namespace": _ns(o), "name": _name(o), "queue": o["metadata"].get("labels", {}).get(QUEUE_LABEL, ""), "state": state, "workers": f"{ready}/{want}", "racks": ",".join(r for r in racks if r), "message": st.get("message", "")}
        if kind == "ResourceClaim":
            alloc = st.get("allocation")
            state = "allocated,reserved" if alloc and st.get("reservedFor") else ("allocated" if alloc else "pending")
            return {"namespace": _ns(o), "name": _name(o), "state": state, "devices": ",".join(f"{d['pool']}/{d['device']}" for d in alloc or []), "reserved for": ",".join(st.get("reservedFor", []))}
        if kind == "InferenceService":
            return {"namespace": _ns(o), "name": _name(o), "ready": st.get("ready", "False"), "weights": st.get("digest", "")[:19], "pinned": st.get("pinned", ""), "url": st.get("url", "")}
        if kind == "DeviceTaintRule":
            t = o["spec"]["taint"]
            return {"name": _name(o), "selector": ",".join(f"{k}={v}" for k, v in o["spec"].get("deviceSelector", {}).items()), "taint": f"{t['key']}={t.get('value', '')}:{t['effect']}", "evicted": st.get("evicted", 0)}
        row = {"name": _name(o)}
        if KINDS[kind][2]:
            row = {"namespace": _ns(o), **row}
        return row

    def describe(self, kind, name, ns="default"):
        kind_ = self.kind_of(kind)
        obj = self.raw(kind_, name, ns)
        print(yaml.safe_dump({"kind": kind_, "metadata": obj.get("metadata", {}), "status": obj.get("status", {})}, sort_keys=False, allow_unicode=True).rstrip())
        mine = [e for e in self.log if e["object"].endswith("/" + name)]
        if mine:
            table([{"type": e["type"], "reason": e["reason"], "message": e["message"]} for e in mine[-6:]], title="Events:")

    # ---------------------------------------------------------------- devices
    def devices(self):
        """Every published device with its node, attributes, capacity and taints (driver and rules)."""
        out = []
        rules = self._kind("DeviceTaintRule")
        for sl in self._kind("ResourceSlice"):
            node = sl["spec"].get("nodeName", "")
            pool = sl["spec"].get("pool", {}).get("name", node)
            for dev in sl["spec"].get("devices", []):
                attrs = {k: next(iter(v.values())) for k, v in dev.get("attributes", {}).items()}
                cap = {k: v.get("value") for k, v in dev.get("capacity", {}).items()}
                d = {"node": node, "pool": pool, "name": dev["name"], "driver": sl["spec"]["driver"], "attributes": attrs, "capacity": cap}
                taints = [dict(t, source="driver") for t in dev.get("taints", [])]
                for r in rules:
                    sel = r["spec"].get("deviceSelector") or {}
                    if not sel:
                        continue
                    if sel.get("driver", d["driver"]) != d["driver"] or sel.get("pool", pool) != pool or sel.get("device", dev["name"]) != dev["name"]:
                        continue
                    if sel.get("deviceClassName") and not self._class_matches(sel["deviceClassName"], d):
                        continue
                    taints.append(dict(r["spec"]["taint"], source=f"rule/{_name(r)}"))
                d["taints"] = taints
                out.append(d)
        return out

    def _selectors_match(self, selectors, dev):
        view = _device_view({"driver": dev["driver"], "attributes": {dev["driver"]: dev["attributes"]}, "capacity": {dev["driver"]: dev["capacity"]}})
        try:
            return all(bool(evaluate(s["cel"]["expression"], device=view)) for s in selectors or [])
        except CelError:
            return False

    def _class_matches(self, class_name, dev):
        dc = self._find("DeviceClass", class_name)
        return bool(dc) and self._selectors_match(dc.get("spec", {}).get("selectors", []), dev)

    def _holders(self):
        """device key -> list of holders ('claim', ns/name) or ('pod', ns/name)."""
        held: dict[tuple, list] = {}
        for c in self._kind("ResourceClaim"):
            for d in c.get("status", {}).get("allocation") or []:
                held.setdefault((d["pool"], d["device"]), []).append(("claim", f"{_ns(c)}/{_name(c)}"))
        for p in self._kind("Pod"):
            for d in p.get("status", {}).get("plugin_devices", []):
                held.setdefault(tuple(d), []).append(("pod", f"{_ns(p)}/{_name(p)}"))
        return held

    def _device_rows(self):
        held, used = self._holders(), self._device_use()
        rows = []
        for d in self.devices():
            key = (d["pool"], d["name"])
            rows.append({
                "node": d["node"], "device": d["name"], "model": d["attributes"].get("model", ""),
                "memory": d["capacity"].get("memory", ""),
                "taints": ",".join(f"{t['key'].split('/')[-1]}={t.get('value', '')}:{t['effect']}" for t in d["taints"]),
                "allocated to": ",".join(h[1] for h in held.get(key, [])),
                "in use": fmt_gi(used[key]) if used.get(key) else "",
            })
        return rows

    def _pods_on_device(self):
        """device key -> pods placed on it, oldest first."""
        out: dict[tuple, list] = {}
        for p in self._kind("Pod"):
            st = p.get("status", {})
            if not st.get("node"):
                continue
            keys = [tuple(d) for d in st.get("plugin_devices", [])]
            for ref in st.get("claims", []):
                c = self._find("ResourceClaim", ref, _ns(p))
                keys += [(d["pool"], d["device"]) for d in (c or {}).get("status", {}).get("allocation") or []]
            for k in keys:
                out.setdefault(k, []).append(p)
        return out

    def _device_use(self):
        use = {}
        for key, pods in self._pods_on_device().items():
            use[key] = sum(parse_quantity(p["metadata"].get("annotations", {}).get(MEM_ANNOTATION, 0)) for p in pods if p["status"].get("phase") == "Running")
        return use

    # ---------------------------------------------------------------- controllers
    def _owned(self, owner):
        ref = f"{owner['kind']}/{_name(owner)}"
        return [p for p in self._kind("Pod", _ns(owner)) if p.get("_owner") == ref]

    def _pod_from(self, owner, template):
        self._serial += 1
        digest = hashlib.sha1(f"{_ns(owner)}/{_name(owner)}/{self._serial}".encode()).hexdigest()
        suffix = "".join("bcdfghjklmnpqrstvwxz2456789"[int(c, 16) % 27] for c in digest[:5])
        meta = template.get("metadata", {})
        pod = {
            "apiVersion": "v1", "kind": "Pod",
            "metadata": {"name": f"{_name(owner)}-{suffix}", "namespace": _ns(owner), "labels": dict(meta.get("labels", {})), "annotations": dict(meta.get("annotations", {}))},
            "spec": copy.deepcopy(template.get("spec", {})), "status": {"phase": "Pending"},
            "_owner": f"{owner['kind']}/{_name(owner)}", "_serial": self._serial, "_ordinal": len(self._owned(owner)),
        }
        self.objects[self._key("Pod", _name(pod), _ns(pod))] = pod
        return pod

    def _reconcile(self):
        for _ in range(8):
            changed = False
            for isvc in self._kind("InferenceService"):
                changed |= self._reconcile_isvc(isvc)
            changed |= self._admit_jobs()
            for owner in self._kind("Deployment") + self._kind("Job"):
                want = owner["spec"].get("replicas", 1) if owner["kind"] == "Deployment" else self._job_pods_wanted(owner)
                pods = self._owned(owner)
                for _i in range(want - len(pods)):
                    self._pod_from(owner, owner["spec"]["template"])
                    changed = True
                for p in pods[want:]:
                    if owner.get("status", {}).get("complete"):
                        self._remove_pod(p, "Completed", "the job finished")
                    else:
                        self._remove_pod(p, "ScaledDown", "replica removed")
                    changed = True
            for p in self._kind("Pod"):
                if p.get("_owner"):
                    kind, name = p["_owner"].split("/", 1)
                    if not self._find(kind, name, _ns(p)):
                        self._remove_pod(p, "OwnerDeleted", "owner deleted")
                        changed = True
            for d in self._kind("Deployment"):
                if d.get("_owner") and not self._find(*d["_owner"].split("/", 1), _ns(d)):
                    del self.objects[self._key("Deployment", _name(d), _ns(d))]
                    changed = True
            self._release_claims()
            # pods of jobs submitted together reach the scheduler interleaved, not job by job
            for p in sorted(self._kind("Pod"), key=lambda p: (p.get("_ordinal", 0), p["_serial"])):
                if p["status"].get("phase", "Pending") == "Pending":
                    changed |= self._schedule(p)
            changed |= self._device_memory_check()
            changed |= self._evict_tainted()
            if not changed:
                break

    # ---------------------------------------------------------------- queue admission for jobs
    def _job_pods_wanted(self, job) -> int:
        st = job.get("status", {})
        if st.get("complete"):
            return 0
        if QUEUE_LABEL in job["metadata"].get("labels", {}) and not st.get("admitted"):
            return 0  # suspended until the queue admits the whole job
        return job["spec"].get("parallelism", 1)

    def _job_need(self, job) -> float:
        per_pod = self._requests({"spec": job["spec"]["template"]["spec"]}).get(PLUGIN_RESOURCE, 0)
        return per_pod * job["spec"].get("parallelism", 1)

    def _admit_jobs(self) -> bool:
        """All-or-nothing admission, as a job queueing controller does it: a job labelled with a
        queue starts only when its whole request fits the unused quota of its ClusterQueue."""
        changed = False
        for job in self._kind("Job"):
            st = job.setdefault("status", {})
            queue = job["metadata"].get("labels", {}).get(QUEUE_LABEL)
            if not queue or st.get("admitted") or st.get("complete"):
                continue
            lq = self._find("LocalQueue", queue, _ns(job))
            cq = self._find("ClusterQueue", (lq or {}).get("spec", {}).get("clusterQueue", "")) if lq else None
            if not cq:
                msg = f'LocalQueue "{queue}" or its ClusterQueue does not exist'
            else:
                quota = sum(parse_quantity(r.get("nominalQuota", 0)) for g in cq["spec"].get("resourceGroups", []) for fl in g.get("flavors", []) for r in fl.get("resources", []) if r.get("name") == PLUGIN_RESOURCE)
                used = sum(self._job_need(j) for j in self._kind("Job") if j.get("status", {}).get("admitted") and not j["status"].get("complete") and j["status"].get("clusterQueue") == _name(cq))
                need = self._job_need(job)
                msg = None
                if used + need > quota:
                    msg = f"couldn't assign flavors: insufficient unused quota for {PLUGIN_RESOURCE}, {int(used + need - quota)} more needed"
                else:
                    ann = job["spec"]["template"].get("metadata", {}).get("annotations", {})
                    level = ann.get(REQUIRED_TOPOLOGY)
                    if level:
                        free: dict[str, int] = {}
                        for node in self._kind("Node"):
                            v = node["metadata"].get("labels", {}).get(level)
                            if v:
                                free[v] = free.get(v, 0) + len(self._free_devices(node))
                        best = max(free.items(), key=lambda kv: (kv[1], kv[0]), default=(None, 0))
                        if best[1] < need:
                            msg = f"topology {level}: no domain has {int(need)} free devices (most free: {best[1]})"
                        else:
                            job["spec"]["template"]["spec"].setdefault("nodeSelector", {})[level] = best[0]
            if msg:
                if st.get("message") != msg:
                    st["message"] = msg
                    self._event("Normal", f"job/{_name(job)}", "Pending", msg)
                continue
            st.update(admitted=True, clusterQueue=_name(cq), message="")
            self._event("Normal", f"job/{_name(job)}", "Admitted", f"admitted by ClusterQueue {_name(cq)}: all {job['spec'].get('parallelism', 1)} workers at once")
            changed = True
        return changed

    def finish_job(self, name, ns="default"):
        """Mark a job complete (its run is over): its pods go and its quota is free again."""
        job = self._find("Job", name, ns)
        if job is None:
            raise ApplyError(f'Error from server (NotFound): jobs "{name}" not found')
        job.setdefault("status", {}).update(complete=True, message="")
        self._say(f"job.batch/{name} complete")
        self._reconcile()

    def _reconcile_isvc(self, isvc):
        predictor = isvc["spec"]["predictor"]
        model = predictor["model"]
        resolved = self.registry.resolve(model["storageUri"])
        name = f"{_name(isvc)}-predictor"
        labels = {"serving.kserve.io/inferenceservice": _name(isvc), "app": name}
        runtime = model.get("runtime", "sim-engine")
        tpl_spec = {
            "initContainers": [{"name": "modelcar", "image": f"{resolved['repository']}@{resolved['digest']}", "restartPolicy": "Always"}],
            "containers": [{"name": "engine", "image": f"registry.platform.example/runtimes/{runtime}:1.4", "args": ["--model", "/mnt/models"], "resources": copy.deepcopy(model.get("resources", {})),
                            "readinessProbe": {"httpGet": {"path": "/health", "port": 8000}}}],
            "shareProcessNamespace": True,
        }
        for k in ("nodeSelector", "resourceClaims", "tolerations"):
            if predictor.get(k):
                tpl_spec[k] = copy.deepcopy(predictor[k])
        dep = {
            "apiVersion": "apps/v1", "kind": "Deployment", "metadata": {"name": name, "namespace": _ns(isvc), "labels": labels},
            "spec": {"replicas": predictor.get("minReplicas", 1), "selector": {"matchLabels": {"app": name}},
                     "template": {"metadata": {"labels": labels, "annotations": dict(isvc["metadata"].get("annotations", {}))}, "spec": tpl_spec}},
        }
        key = self._key("Deployment", name, _ns(isvc))
        old = self.objects.get(key)
        isvc["status"] = {
            "ready": "True", "digest": resolved["digest"], "pinned": "digest" if resolved["pinned"] else "tag (mutable)",
            "url": f"http://{_name(isvc)}.{_ns(isvc)}.platform.example",
            "created": [f"deployment.apps/{name}", f"service/{name}", f"httproute.gateway.networking.k8s.io/{_name(isvc)}"],
        }
        image = tpl_spec["initContainers"][0]["image"]
        if old is not None and old["spec"]["template"]["spec"] == tpl_spec and old["spec"]["replicas"] == dep["spec"]["replicas"]:
            return False
        self._serial += 1
        dep["_serial"] = old["_serial"] if old else self._serial
        dep["_owner"] = f"InferenceService/{_name(isvc)}"
        if old:
            for p in self._owned(old):
                self._remove_pod(p, "Rollout", f"template changed; weights {resolved['digest'][:19]}")
        self.objects[key] = dep
        self._event("Normal", f"inferenceservice/{_name(isvc)}", "Reconciled", f"{name} serves weights {resolved['digest'][:19]} ({resolved.get('note', '')})")
        return True

    def _remove_pod(self, pod, reason, message):
        self._event("Normal" if reason in ("ScaledDown", "OwnerDeleted", "Rollout", "Completed") else "Warning", f"pod/{_name(pod)}", reason, message)
        self.objects.pop(self._key("Pod", _name(pod), _ns(pod)), None)
        who = f"pod/{_name(pod)}"
        for ref in pod.get("status", {}).get("claims", []):
            c = self._find("ResourceClaim", ref, _ns(pod))
            if c is None:
                continue
            c["status"]["reservedFor"] = [r for r in c["status"].get("reservedFor", []) if r != who]
            if c.get("_owner") == who:
                del self.objects[self._key("ResourceClaim", ref, _ns(pod))]

    def _release_claims(self):
        # a claim nobody reserves any more is deallocated, as the claim controller does
        for c in self._kind("ResourceClaim"):
            st = c.setdefault("status", {})
            if st.get("allocation") and not st.get("reservedFor"):
                st.pop("allocation")
                self._event("Normal", f"resourceclaim/{_name(c)}", "Deallocated", "no pod reserves the claim any more")

    # ---------------------------------------------------------------- scheduling
    def _schedule(self, pod) -> bool:
        reasons: dict[str, int] = {}
        nodes = self._kind("Node")
        for node in nodes:
            why = self._fit(pod, node)
            if why is None:
                self._bind(pod, node)
                return True
            reasons[why] = reasons.get(why, 0) + 1
        msg = f"0/{len(nodes)} nodes are available: " + ", ".join(f"{n} {w}" for w, n in sorted(reasons.items())) + "."
        if pod["status"].get("message") != msg:
            pod["status"].update(phase="Pending", message=msg)
            self._event("Warning", f"pod/{_name(pod)}", "FailedScheduling", msg)
        return False

    @staticmethod
    def _requests(pod):
        total: dict[str, float] = {}
        for c in pod["spec"].get("containers", []):
            res = c.get("resources") or {}
            for k, v in {**(res.get("limits") or {}), **(res.get("requests") or {})}.items():
                total[k] = total.get(k, 0) + parse_quantity(v)
        return total

    def _node_used(self, node):
        used: dict[str, float] = {}
        for p in self._kind("Pod"):
            if p["status"].get("node") == _name(node):
                for k, v in self._requests(p).items():
                    used[k] = used.get(k, 0) + v
        return used

    def _free_devices(self, node, tolerations=()):
        held = self._holders()
        out = []
        for d in self.devices():
            if d["node"] != _name(node) or held.get((d["pool"], d["name"])):
                continue
            if any(t["effect"] in ("NoSchedule", "NoExecute") and not _tolerated(t, tolerations) for t in d["taints"]):
                continue
            out.append(d)
        return out

    def _fit(self, pod, node):
        """None when the pod fits the node, otherwise the reason, worded as the scheduler words it."""
        labels = node["metadata"].get("labels", {})
        if any(labels.get(k) != v for k, v in (pod["spec"].get("nodeSelector") or {}).items()):
            return "node(s) didn't match Pod's node affinity/selector"
        for t in node.get("spec", {}).get("taints", []):
            if t.get("effect") in ("NoSchedule", "NoExecute") and not _tolerated(t, pod["spec"].get("tolerations", [])):
                return f"node(s) had untolerated taint {{{t['key']}: {t.get('value', '')}}}"
        alloc, used, want = node.get("status", {}).get("allocatable", {}), self._node_used(node), self._requests(pod)
        for k, v in want.items():
            if k != PLUGIN_RESOURCE and used.get(k, 0) + v > parse_quantity(alloc.get(k, 0)) + 1e-9:
                return f"Insufficient {k}"
        n_plugin = int(want.get(PLUGIN_RESOURCE, 0))
        if n_plugin and len(self._free_devices(node)) < n_plugin:
            return f"Insufficient {PLUGIN_RESOURCE}"
        plan = self._plan_claims(pod, node)
        if isinstance(plan, str):
            return plan
        pod["_plan"] = plan
        return None

    def _plan_claims(self, pod, node):
        """Which devices each of the pod's claims would get on this node, or the reason it cannot."""
        plan, taken = [], set()
        for ref in pod["spec"].get("resourceClaims", []):
            if ref.get("resourceClaimName"):
                claim = self._find("ResourceClaim", ref["resourceClaimName"], _ns(pod))
                if not claim:
                    return f'resourceclaim "{ref["resourceClaimName"]}" not found'
                spec, cname, owned = claim["spec"], _name(claim), False
                alloc = claim.get("status", {}).get("allocation")
                if alloc:
                    if any(d["node"] != _name(node) for d in alloc):
                        return "resourceclaim is allocated on another node"
                    plan.append((cname, None, owned, spec))
                    continue
            else:
                tpl = self._find("ResourceClaimTemplate", ref.get("resourceClaimTemplateName", ""), _ns(pod))
                if not tpl:
                    return f'resourceclaimtemplate "{ref.get("resourceClaimTemplateName")}" not found'
                spec, cname, owned = tpl["spec"]["spec"], f"{_name(pod)}-{ref['name']}", True
            chosen = []
            for r in spec["devices"]["requests"]:
                ex = r["exactly"]
                if not self._find("DeviceClass", ex["deviceClassName"]):
                    return f'deviceclass "{ex["deviceClassName"]}" not found'
                cands = [d for d in self._free_devices(node, ex.get("tolerations", []))
                         if (d["pool"], d["name"]) not in taken and self._class_matches(ex["deviceClassName"], d) and self._selectors_match(ex.get("selectors"), d)]
                count = len(cands) if ex.get("allocationMode") == "All" else int(ex.get("count", 1))
                if len(cands) < count or count == 0:
                    return "cannot allocate all claims"
                for d in cands[:count]:
                    taken.add((d["pool"], d["name"]))
                    chosen.append({"request": r["name"], "driver": d["driver"], "pool": d["pool"], "device": d["name"], "node": d["node"]})
            plan.append((cname, chosen, owned, spec))
        return plan

    def _bind(self, pod, node):
        st = pod["status"]
        st.update(phase="Running", node=_name(node), message="")
        n_plugin = int(self._requests(pod).get(PLUGIN_RESOURCE, 0))
        if n_plugin:
            st["plugin_devices"] = [[d["pool"], d["name"]] for d in self._free_devices(node)[:n_plugin]]
        st["claims"] = []
        for cname, chosen, owned, spec in pod.pop("_plan", []):
            claim = self._find("ResourceClaim", cname, _ns(pod))
            if claim is None:
                self._serial += 1
                claim = {"apiVersion": "resource.k8s.io/v1", "kind": "ResourceClaim", "metadata": {"name": cname, "namespace": _ns(pod)}, "spec": copy.deepcopy(spec), "status": {}, "_serial": self._serial}
                if owned:
                    claim["_owner"] = f"pod/{_name(pod)}"
                self.objects[self._key("ResourceClaim", cname, _ns(pod))] = claim
            cst = claim.setdefault("status", {})
            if chosen is not None:
                cst["allocation"] = chosen
                self._event("Normal", f"resourceclaim/{cname}", "Allocated", ", ".join(f"{d['pool']}/{d['device']}" for d in chosen))
            cst.setdefault("reservedFor", []).append(f"pod/{_name(pod)}")
            st["claims"].append(cname)
        devs = [d[1] for d in st.get("plugin_devices", [])]
        for cname in st["claims"]:
            devs += [d["device"] for d in self._find("ResourceClaim", cname, _ns(pod))["status"].get("allocation", [])]
        st["devices"] = devs
        self._event("Normal", f"pod/{_name(pod)}", "Scheduled", f"assigned to {_name(node)}" + (f" with {', '.join(devs)}" if devs else ""))

    # ---------------------------------------------------------------- device memory and taints
    def _device_memory_check(self) -> bool:
        changed = False
        caps = {(d["pool"], d["name"]): parse_quantity(d["capacity"].get("memory", 0)) for d in self.devices()}
        for key, pods in self._pods_on_device().items():
            crashed = [p for p in pods if p["status"].get("phase") == "CrashLoopBackOff"]
            running = [p for p in pods if p["status"].get("phase") == "Running"]
            everyone = [parse_quantity(p["metadata"].get("annotations", {}).get(MEM_ANNOTATION, 0)) for p in running + crashed]
            if crashed and sum(everyone) <= caps.get(key, 0):  # memory is free again: the restart succeeds
                for p in crashed:
                    p["status"].update(phase="Running", message="")
                    self._event("Normal", f"pod/{_name(p)}", "Started", "restarted: device memory is available again")
                changed = True
                continue
            need = [parse_quantity(p["metadata"].get("annotations", {}).get(MEM_ANNOTATION, 0)) for p in running]
            if not running or sum(need) <= caps.get(key, 0):
                continue
            lazy = [p for p in running if p["metadata"].get("annotations", {}).get(LAZY_ANNOTATION) == "true"]
            victim = lazy[0] if lazy and len(running) > 1 else running[-1]
            msg = f"device out of memory on {key[1]}: {' + '.join(fmt_gi(n) for n in need)} asked of {fmt_gi(caps.get(key, 0))}"
            victim["status"].update(phase="CrashLoopBackOff", message=msg)
            self._event("Warning", f"pod/{_name(victim)}", "DeviceOutOfMemory", msg)
            changed = True
        return changed

    def _evict_tainted(self) -> bool:
        changed = False
        tainted = {(d["pool"], d["name"]): [t for t in d["taints"] if t["effect"] == "NoExecute"] for d in self.devices()}
        for key, pods in self._pods_on_device().items():
            for t in tainted.get(key, []):
                for p in pods:
                    if self._find("Pod", _name(p), _ns(p)) is None:
                        continue
                    self._remove_pod(p, "DeviceTaintEviction", f"device {key[1]} has taint {t['key']}={t.get('value', '')}:NoExecute ({t['source']})")
                    if t["source"].startswith("rule/"):
                        rule = self._find("DeviceTaintRule", t["source"][5:])
                        rule.setdefault("status", {})["evicted"] = rule.get("status", {}).get("evicted", 0) + 1
                    changed = True
        return changed


def _tolerated(taint, tolerations) -> bool:
    for tol in tolerations or []:
        if tol.get("effect") and tol["effect"] != taint.get("effect"):
            continue
        if tol.get("operator", "Equal") == "Exists":
            if not tol.get("key") or tol["key"] == taint["key"]:
                return True
        elif tol.get("key") == taint["key"] and tol.get("value", "") == taint.get("value", ""):
            return True
    return False


def _device_view(dev):
    """The `device` variable of a selector: attributes and capacity by driver domain."""
    return {
        "driver": dev["driver"],
        "attributes": dev["attributes"],
        "capacity": {dom: {k: Quantity(v) for k, v in caps.items()} for dom, caps in dev["capacity"].items()},
    }
