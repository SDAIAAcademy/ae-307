# Changes

## 2027.5.1 (2026-12-24)

No outcome, slide id, lab, data or question changed.

- Capstone notes: the deadline of the follow-up task is the one on the slide. The notes no longer ask you to confirm it.

## 2027.5.0 (2026-12-22)

Two changes: a neutral site name in the lab data, and a stricter placement check in the capstone audit. No checkpoint, answer key or measured figure changed.

- Lab 2.4 and the capstone cluster: the site label of the authority's data centre is `main-dc` in both state files and in the script that writes them. It named a real city.
- Capstone audit, `restricted_placement`: it submitted deployments only, so a job without a hosting zone could pass unseen. It now also submits a job without a zone (must be refused) and a job in the authority's data centre (must be admitted). The policy therefore has to match jobs as well as deployments; the kit's README says so.
- Capstone audit, `gang_scheduling`: its two test jobs name a permitted zone, because their namespace is Restricted. The result is the same: one job runs 4/4, one waits 0/4.
- Trainer's reference: the policy matches jobs, and the evidence files come from a new run (11 of 11 checks pass).
- Notes of the Day 2 slide `a-rule-on-deployments-misses-jobs`: they say that a policy that matches deployments alone fails the capstone check.

## 2027.4.0 (2026-12-20)

The public text promises only what the course has. No lab, data, checkpoint or answer key changed.

- Removed: the supervised entry and exit checks, which had no paper in the course. Their 20% is shared between the other two parts: the capstone repository is now 75% of the result and the design review 25%. Passing still needs 70% overall and at least 60% on the capstone rubric.
- Changed: the AI policy names Lab 4.3 only as AI-off (README, Day 1).

## 2027.3.1 (2026-12-20)

- Corrections, after a check of every figure against the labs. No answer key, lab result or data changed.
- Slide, day 4: in `reading-the-queue-recovers-one-request-in-ten` the cache cuts the median wait to about a quarter (0.43 to 0.10 s), not a fifth.
- Notes, days 1 to 3: what the capstone audit checks (`sharing-is-not-secure-access`, `a-rule-on-deployments-misses-jobs`); with a borrowing limit of one the four-device jobs still run and wait longer (`the-borrower-pays-in-restarts`); why the replay has fewer cold starts than the estimate (`estimate-zero-from-the-gaps`); where the last waiting minutes come from (`the-scale-down-delay-has-a-knee`); what links lab 3.4 to lab 4.4 (`lab-3-4`); the gauges vLLM exposes (`requests-in-flight-measure-how-full-a-replica-is`); and no age is given for gang scheduling in other schedulers (`quota-is-not-placement`).
- Labs: text corrected in 1.1 (a letter takes about two and a half minutes), 1.4, 2.1 (one to four devices idle), 2.4 (one node has no zone label) and 3.4, with their solutions. No code that computes changed.
- Questions: `check-autoscaling-signal` says the pool is below its maximum, and `q-nodes-03` gives a price for waiting, so that only the key fits. Keys unchanged.

## 2027.3.0 (2026-12-20)

- Pace: one idea per press. Slides with three or more points now build in steps, and the notes say what each press shows. New on day 1: `course-map` and `course-assumes`, one screen with what the course assumes (pods, replicas, requests and limits, weights). No slide is removed; slide ids, outcomes and checkpoint keys are unchanged.
- Terms: each term is defined once, where the room first meets it, and `course.json` lists them.
- Headings and labels no longer give away what the notes ask the room to predict (for example the replays of days 2, 3 and 4).
- Words: days 1 to 3 are shorter. Detail moved from the slides to the notes; no measured figure changed.
- Questions: `q-queues-01` is worded without "cohort", which session 2 of day 2 defines, and `q-queues-04` moves to that session. Keys unchanged.
- Review fixes: "gradients" and "toleration" are defined where they first appear; the slides say again why processor load stays flat and that the 45-second start assumes weights already on the node; questions to the room no longer have their answer in a session title, an outcome or the slide before.
- Capstone: the last slide describes the repository and the follow-up task in plain words.

## 2027.2.1 (2026-12-15)

- Recalls instead of re-teaching. Day 3, session 1: `a-tag-is-a-name-a-digest-is-the-content` now recalls AE-205 for tag and digest in one line and keeps this course's point: the operator resolves a weights tag for every new pod, so replicas drift unless the storage address carries the digest. The session outcome reads "Pin weights by digest so that every replica loads the evaluated bytes". Day 2, session 4: `classification-before-placement` recalls FN-106 for classification deciding where data may be processed and keeps the cluster's part (labels, a policy, tests); the session summary follows. Day 4, session 4: the kicker of `classification-removes-options-before-price-does` names FN-106 and Lab 2.4. No figure, checkpoint or question changed.

## 2027.2.0 (2026-12-14)

- Replaced: day 4, session 2 "Priority and load shedding" is now "Priority and preemption between tenants". Shedding requests at the service is taught in AE-403; this course keeps the cluster's side: priority classes, preemption, the victims' grace period and a quota that limits the top class. Removed slides: `routing-cannot-create-capacity`, `priority-orders-the-queue-and-frees-no-slot`, `refusing-early-serves-more`, `fairness-between-tenants-is-a-number`, `check-priority-and-shedding`. Added slides: `every-device-is-held-when-the-clinics-open`, `a-priority-class-is-a-number-and-a-policy`, `ordering-the-queue-frees-no-device`, `preemption-evicted-the-job-with-a-deadline`, `a-class-for-work-with-a-deadline`, `the-grace-period-decides-what-eviction-costs`, `who-may-use-the-top-class`, `check-priority-and-preemption`.
- Lab 4.2 replaced: `D4_2_priority_preemption.ipynb` (with its solution) replays a morning on five held devices with no classes, two and three priority classes, sweeps the grace period and writes a quota scoped by priority class. `D4_2_give_interactive_traffic.ipynb` and its references are removed.
- Renamed: day 4, session 1 "Load-aware inference gateways"; day 4, session 3 "Accelerator capacity per device" (lab 4.3 "Memory, sequences per device and devices for the forecast"). Jain's index moves to the goodput slide of session 1.
- Outcomes: LO2 adds priority classes with preemption and a morning of serving demand; LO4 measures the share of each tenant served within the objective in place of "fairness between tenants".
- Questions: `q-shed-01` and `q-shed-02` removed; `q-shed-03` moves to session 1. Added 21 practice items (`q-devices-04`, `q-claims-04`, `q-sharing-04`, `q-metrics-04`, `q-metrics-05`, `q-queues-04`, `q-borrow-04`, `q-gang-04`, `q-placement-04`, `q-serving-04`, `q-autoscale-04`, `q-coldstart-04`, `q-nodes-04`, `q-routing-04`, `q-priority-01` to `q-priority-03`, `q-capacity-04`, `q-capacity-05`, `q-hosting-03`, `q-cost-03`). `q-devices-02` and `q-sharing-02` get a fourth option.
- Data and scripts: `labs/labcluster/priority.py` (priority and preemption model, PriorityClass checks, quota scope check); `labs/prepare_data.py` writes `labs/data/morning_devices.json`.
- Sources: Kubernetes, Pod Priority and Preemption; Kubernetes, Resource Quotas.
- Re-aimed: day 4, session 4 no longer splits the bill between tenants (showback is taught in AE-312). The slide `showback-and-energy-per-thousand-tokens` is replaced by `idle-accelerators-still-draw-power`: the fleet's energy for a day and per thousand tokens, today and fully used. Lab 4.4, step 4 computes that energy in place of a showback table (reference `d4_4_energy.json` replaces `d4_4_showback.json`); the session's third outcome follows. The break-even slide's notes say how it differs from AE-312's self-hosting economics.
- Questions: `q-placement-04` and `q-hosting-03` name the authority's own data centre and the course's zone labels.
- Pace: days 2 and 3 gain 34 slides so that each session has nine or ten content slides. Day 2: resource flavours, queueing strategy, slowdown, Workload conditions, borrowing and lending limits, workload priority, quotas that add up, checkpoint interval (Young), waitForPodsReady, partial admission, gradient traffic per step, topology levels, who may write placement labels, matching pods as well as workload kinds, a scheduled scan of what runs. Day 3: the operator's two modes, reconciliation, serving runtimes, tenant rights, three ways weights reach a pod, a worked autoscaling case, the KEDA trigger's total, scaling behaviour, delays in the loop, pull time, pre-pulling and image garbage collection, holding requests at zero, estimating a scale-to-zero saving, a minimum by the clock, the node autoscaler's simulation, expanders, scale-down rules for accelerator nodes, placeholder pods, provisioners without node groups. Day 1 notes give the source and feature state of device taints and DeviceTaintRule (stable since Kubernetes v1.37).
- Day 4, session 3: the kicker of `weights-once-cache-per-sequence` names AE-206 for the cache formula; `replicas-follow-from-requests-in-flight` explains "in flight" and the 25% headroom on the slide, and `capacity-starts-from-four-facts` says where each fact comes from.
- Case names: the case organisation, its shared AI platform, the letter assistant and the nightly indexing job are described in plain words instead of invented names. Names in the labs follow: namespaces `letters`, `letters-dev` and `indexer`, the domain `platform.example`, the lab package `labs/labcluster/` and environment variables that start with `LAB_`. Generated pod names and weight digests in the slides changed with them; no figure changed.
