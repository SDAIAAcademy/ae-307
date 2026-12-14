# The same objects on a real local cluster (for trainers)

The labs run on an emulator, `labs/labcluster/`, so that every participant can work on a laptop processor or in Colab with
two Python packages. The emulator accepts manifests of the real APIs and refuses what the real API server would refuse
for the fields the labs use. It is a teaching model, not a conformant cluster.

This page describes how a trainer can show the same objects on a real single-node cluster with simulated accelerators.

> **Not verified.** This route was **not run** when the course was built: the build machine had no running container
> runtime. Treat every step as a plan to rehearse before a cohort, and check each project's current release notes.
> The versions below are the ones read from the projects' release pages on 2026-11-15.

## What you need

- A container runtime and [kind](https://github.com/kubernetes-sigs/kind) (v0.33.0 read), with a node image for
  Kubernetes v1.37 so that the `resource.k8s.io/v1` API and device taints are served.
- The [dynamic resource allocation example driver](https://github.com/kubernetes-sigs/dra-example-driver): it publishes
  simulated devices in `ResourceSlice` objects and needs no hardware. This replaces the emulator's driver
  `gpu.sim.platform.example`; device names, attributes and the driver name in selectors will differ.
- [Kueue](https://kueue.sigs.k8s.io/) (v0.20.6 read) for Day 2.
- [KServe](https://kserve.github.io/website/) (v0.21.0 read) and [KEDA](https://keda.sh/) (v2.21.0 read) for Day 3.
- An implementation of the [Gateway API Inference Extension](https://github.com/kubernetes-sigs/gateway-api-inference-extension)
  (v1.6.2 read) for Day 4, session 1.
- Optionally [KWOK](https://github.com/kubernetes-sigs/kwok) (v0.8.0 read) for fake nodes when showing node scaling.

## What carries over, and what does not

| Lab | Carries over as written | Changes on a real cluster |
|---|---|---|
| 1.2, 1.3 | `DeviceClass`, `ResourceClaim`, `ResourceClaimTemplate`, `DeviceTaintRule` | The driver name and the attribute names in CEL selectors; the emulator's memory annotations (`sim.platform.example/device-memory`) have no real counterpart: a real engine simply runs out of device memory |
| 2.1 to 2.3 | `ResourceFlavor`, `ClusterQueue`, `LocalQueue`, the queue label on a job, the topology annotation | The covered resource: the labs' queues count `sim.platform.example/gpu`; with claims, Kueue counts device classes and needs its own configuration for that. The week's replay stays in Python |
| 2.4 | `ValidatingAdmissionPolicy` and its binding, the tests | Nothing in the manifests. The emulator evaluates a subset of CEL; test the expression on the real API server |
| 3.1 | `InferenceService` with an `oci://` storage address | A real registry and a real, small model artefact; the cluster must be configured for model images. Rehearse this one first |
| 3.2, 3.3 | `ScaledObject` | A metrics server, and an engine that publishes waiting and running requests under its own metric names |
| 4.1 | `InferencePool` | An endpoint picker deployment and a gateway; the picker's scoring is configuration, not a Python function |

## A first rehearsal

1. Create the cluster and install the example driver; list `resourceslices` and compare with `K.get("devices")` of
   lab 1.1.
2. Apply the claim of lab 1.2 with the selector rewritten for the example driver's attributes.
3. Install Kueue, apply `labs/data/queues_three_teams.yaml` with the covered resource adapted, and submit the two
   four-worker jobs of lab 2.3 with and without the queue label.
4. Apply the policy and binding of lab 2.4 and run its four tests with `kubectl`.

If a step differs from what the emulator shows, the emulator is wrong for that case: note it, tell the room, and report
it so that the course is corrected.

## Demonstrations on a real accelerator

The decks mark two optional demonstrations on a real accelerator node, when a trainer has one: device sharing without
memory limits (Day 1, session 3) and an engine's metrics page under load (Day 3, session 2). Neither was run when the
course was built.
