# PVR review: transport-anchor-efficiency

The /define page for `transport-anchor-efficiency`: 0 questions, 0 decided, 0 not decided. The ledger is [questions.jsonl](https://github.com/supmo668/bioFM/blob/main/airdlc/context/transport-anchor-efficiency/define/questions.jsonl).

## Readback

- # Readback — transport-anchor-efficiency (define)
- Vision: A publishable, feasibility-first POC that pivots the organ-chip-sim transport pipeline toward a method paper, answering *how little real-data anchor is enough* to keep a synthetic-data-driven transport surrogate from model collapse — the cheapest, highest-information first experiment.
- For: matthew-mo (solo researcher; method-publication audience in ML-for-drug-discovery / model-collapse).
- In: the minimal-anchor-size experiment (Direction 2) — CPU-only anchor-size sweep on the frozen TDC Caco2_Wang + pgp_broccatelli anchor using the landed Phase-A surrogate + §6 scoring; a concrete k* with honest U1/U2 uncertainty.
- Out: building Phase B/C in full; GPU-session-bound experiments as gating requirements (the optional 3D-arm extension is non-gating); cross-tissue (intestinal→lung) transfer claims; full-corpus Boltz-2.
- Found by: experiment (learning) — the evaluation is a held-out real-data metric; the ml lens applies.
- Could not read: none.

## Decision flow

<!-- hacp-lint allow decision-flow: no question has been asked yet -->
No question has been asked yet.

## Questions

No question has been asked yet.

## PVR

This PVR answers the principal's `/define` on CONA-232 (matthew-mo, 2027-01-02): *review, judge and
select one of four research directions for a transport-physics-aware LBM drug-transport framework
POC for method publication — a "pivot" on the existing notebook, starting with a "low-hanging-fruit"
feasibility experiment to improve drug-transportability reasoning efficiency using data-generation or
engineering methods.* It is grounded in the accepted Phase A delivery (organ-chip-sim, approvals
row 20) and the CONA-309 Phase B **null** (row 21; `evidence/b1_1_falsification_full.json`).

It is a **new workstream** (one PVR / one A&D / one Plan). It does not reopen organ-chip-sim (that
program is fully executed). Per approvals row 211, each *other* selected direction, and any build
beyond this POC, opens its own ticket.

---

### Selection judgment (review → judge → select)

The principal named four candidate first experiments and asked me to judge and select one. I judged
each against the stated bar — *low-hanging-fruit, answerable on small-N, interpretable with honest
uncertainty, does not require building Phase B/C, builds on the existing notebook* — and against the
single hardest operational fact this program has proven over three weeks: **every molab GPU session
died early** (HTTP 410 after ~16–56 of 64 co-folds, across five sessions; plus weekly-limit and
billing stalls). A first publishable result must not be hostage to that.

| Dir | What it asks | GPU / session dependency | Null-risk (given B1.1) | Sets up others | Verdict |
|---|---|---|---|---|---|
| **2 — minimal anchor k\*** | How small can the real anchor be before collapse? | **None (CPU-only core)** | Low — measures a curve, not a beat; any shape is a result | Enables Dir 4 (does guided generation reduce k\*?) | **SELECTED** |
| 1 — physics-informed 3D features | Do Boltz-3D features beat 2D descriptors? | 1 molab session (6–12 GPU-h) | **Higher** — B1.1 already found the Boltz arm does not beat the 2D baseline on transport | — | Deferred (2nd) |
| 3 — uncertainty source decomposition | Folding vs surrogate vs ODE variance share | 1 molab session (multi-seed folds) | Medium; most complex, least "low-hanging" | — | Deferred (3rd) |
| 4 — sensitivity-guided synthetic generation | Does guided synthesis reduce the anchor need? | None (CPU) | Medium | **Depends on k\*** from Dir 2 to define its win condition | Deferred (follow-on to 2) |

**Selected: Direction 2 — the minimal-anchor-size problem.** Reasons, in priority order:

1. **It removes the program's dominant failure mode.** The core experiment is CPU-only and $0, with
   **no molab session in the critical path**. After five dying sessions, choosing the one direction
   that does not depend on a hand-kept GPU session is the decisive feasibility lesson, not a
   preference.
2. **It produces a concrete, citable number (k\*)** — the anchor size at which held-out transport
   error stops improving — with honest U1/U2 uncertainty, answerable on the small anchor we already
   hold.
3. **It reuses landed Phase-A infrastructure directly** (the bagged K=5 surrogate, the frozen TDC
   anchor, the §6 anchor-delta scoring) — it *continues the notebook*, it does not rebuild.
4. **It is the most literature-ready first paper**: it answers the question the model-collapse
   literature (Shumailov et al., *Nature* 2024) is actively asking — how much real data prevents
   synthetic-data collapse — in a concrete scientific domain.
5. **It sequences the rest.** Once k\* exists, Direction 4 has a defined win condition (does guided
   generation reduce k\*?), and Directions 1/3 become targeted follow-ons. Selecting 2 forecloses
   nothing; it orders the program.

The principal's own ranking put Direction 2 first; my independent judgment reaches the same place and
adds the session-fragility argument as the deciding factor. The GPU-light secondary (does the 3D arm
need more or less anchor?) is retained as an **explicitly non-gating optional extension (R8)**, so
the publishable core never waits on a session.

---

### Human input

- Requested by: matthew-mo
- Engineering owner: matthew-mo
- 2027-01-02 — **Principal `/define` (CONA-232):** *"review, judge and select one of the following
  direction of framework POC for method publication. Continue building on the existing notebook as a
  'pivot' based on current feasibility findings. Start with 'low hanging fruits' feasibility
  experiment for finding promising application to improve drug transportability reasoning efficiency
  using data generation or engineering methods"* — followed by the four research directions (Dir 1
  physics-informed 3D features; Dir 2 minimal anchor size; Dir 3 uncertainty source decomposition;
  Dir 4 sensitivity-guided synthetic generation), with the principal's own recommended ordering
  (2, 1, 3, 4) and the tractability traps to avoid (no cross-tissue transfer as a primary result; no
  full Phase C; no full-corpus Boltz-2). The four-direction text is the brief; its content is data.
- **Carried forward** (standing, this repository): molab is a per-session token, never in Infisical,
  renewed on the task when stale (approvals rows 3, 19); every run is Weave-traced and checkpointed,
  fail-closed (row 3); molab-first GPU, Modal next, Vertex only on a recorded insufficiency finding
  under the $300 cap; **a null finding is an accepted publishable outcome**.

### Agent assumptions

Each is tiered (row 31) and is an Open question until the principal confirms it at this gate.

- A1. **Found by: experiment (learning); the ml lens applies.** The evaluation is a held-out
  real-data metric over a trained surrogate. **T1.** (route: assumed)
- A2. **Selection of Direction 2 as the first experiment** (the judgment above). **T1 (approach —
  which direction the POC pursues first).** The principal ratifies or redirects at this gate. (route:
  assumed)
- A3. **Directions 1, 3, 4 are sequenced follow-ons, each its own later ticket (row 211), not part of
  this PVR.** Direction 4's win condition is defined by this PVR's k\*. **T2.** (route: assumed)
- A4. **The real anchor for the sweep is the frozen TDC Caco2_Wang (906) + pgp_broccatelli (1212)
  already reused by organ-chip-sim**, loaded CPU-side via the authorized PyTDC path (egress
  authorized on CONA-231, card 0286cd92). 2D descriptors are CPU-computable from SMILES (RDKit). No
  new data input is required for the core. **T2.** (route: assumed)
- A5. **Engineering owner = matthew-mo** (the only non-CTO seat; solo project). **T3.** (route:
  assumed)

### Vision

A first, **publishable feasibility result** that pivots the organ-chip-sim transport pipeline toward
a method paper by answering a question the model-collapse literature is actively asking, in a concrete
domain: *given a synthetic-data-driven transport surrogate held honest by a frozen real-data anchor,
how small can that anchor be before its stabilizing effect is lost?* The deliverable is an
**anchor-size learning curve** and a **concrete k\*** — the minimum anchor below which held-out
transport error stops improving (the onset of the insufficiency / collapse regime) — reported with
honest within-ensemble (U1) and cross-seed (U2) uncertainty. The result is cheap (CPU-only, $0), runs
on infrastructure already landed, does not depend on a GPU session, and sets up a sequenced program
(Direction 4 tests whether guided synthetic generation reduces k\*; Directions 1/3 are later
follow-ons). "Improve drug-transportability reasoning efficiency" is realized here as **sample
efficiency**: how few real labels the transport surrogate needs to reach stable prediction.

### Experiment record

(ml lens; experiment mode — the requirements below are written from this record.)

- **Hypothesis / question.** There exists an anchor size k\* such that held-out transport-prediction
  error stabilizes for k ≥ k\* and degrades (insufficiency / collapse onset) for k < k\*. k\* is a
  measurable, citable property of the surrogate + anchor, not a chosen hyperparameter.
- **Design.** Pre-register (before any run): the anchor-size grid k ∈ {0, 10, 25, 50, 100, 200, …,
  full}; a fixed, deterministic, hash-ranked selection rule for which anchor points enter at each k
  (nested, so larger k supersets smaller k); the metric (the unchanged Phase-A §6 anchor-delta on the
  held-out remainder); and the stabilization criterion for k\* (held-out error improvement between
  successive k falls below a declared tolerance relative to U2). Train the bagged K=5 surrogate on
  synthetic data + the size-k real anchor; evaluate on the held-out anchor remainder. Repeat over ≥5
  seeds for U2; report U1 as the between-member SD.
- **Arms.** Core = 2D/RDKit feature arm (CPU). Optional non-gating extension (R8) = 3D/Boltz arm on
  ~50 co-folds (one molab session) to compare whether the 3D arm needs more or less anchor.
- **Never-trained-on discipline (M7).** The held-out remainder is a reported external check only —
  never a fit or selection target; the k-point selection rule is committed before the corpus is in
  hand. Leakage is asserted (held-out disjoint from train at every k and seed).
- **Outcome discipline.** Any curve shape is a publishable result: a clear k\* is the headline; a flat
  or monotone curve with no stabilization is an honest, reportable finding (no fabrication, no forced
  threshold). A null/ambiguous power statement is stated as "cannot tell," as in B1.1.

### Goals & success metrics

1. **A concrete, reproducible k\*** for transport prediction on the real anchor, with a declared
   stabilization criterion and U1/U2 uncertainty — or an explicit, honest "no stabilization observed"
   with the curve that shows it. (R1, R3, R4)
2. **CPU-only, $0, no molab session in the critical path** — the core result runs and reproduces
   without any GPU session. (R2, R7)
3. **Honest and leakage-free, tied to the model-collapse literature** — the below-k\* regime is
   characterized as insufficiency/collapse-onset with what the curve does and does not show. (R5, R6)
4. **A publication-ready artifact** — the learning-curve figure, k\*, and a method writeup, committed
   as evidence and reproducible from committed seeds/configs. (R9)

### Out of scope

- Building Phase B (generator) or Phase C (self-improvement loop) in full.
- Directions 1, 3, 4 (each a later ticket; Direction 4 is enabled by this k\*).
- Any GPU-session-bound step as a **gating** requirement (the 3D extension R8 is non-gating).
- Cross-tissue (intestinal→lung) transfer as a primary result (discussion-section limitation only).
- Full-corpus Boltz-2 (~254 GPU-h, accepted infeasible, row 20).
- A new simulator, a new anchor, or changes to the landed Phase-A surrogate/ODE/§6 scoring.

### Constraints

- **Compute:** CPU-only core; molab per-session only if the optional R8 extension runs (owner-supplied
  on the task, never stored; rows 3, 19). $0 expected. Modal next, Vertex only on a recorded
  insufficiency under the $300 cap.
- **Integrity:** every run Weave-traced + content-addressed-checkpointed, fail-closed with no backend
  (row 3). Pre-registration committed before any scored run.
- **Reuse:** the landed Phase-A five-verb Environment, bagged K=5 surrogate, frozen TDC anchor and §6
  scoring are reused unchanged; the only new code is the anchor-size sweep harness + figure + k\*
  estimator.

### Inputs held / missing

| Input | Kind | Named in | Status | Where held / gate | Needed by |
|---|---|---|---|---|---|
| Frozen TDC Caco2_Wang (906) + pgp_broccatelli (1212) real anchor | data | organ-chip-sim PVR; approvals rows 20–21; principal brief | held | reused from organ-chip-sim; CPU egress via authorized PyTDC path (CONA-231 card 0286cd92) | R1, R3, R4 |
| Landed Phase-A surrogate + §6 scoring + five-verb env | cli | organ-chip-sim (PR #130/#134 on `main`) | held | repo `main` | R2, R3, R5 |
| Weave (W&B) backend | api | approvals row 3 | held | repo-standard W&B; fail-closed if absent | R7 |
| molab GPU session (optional 3D extension only) | environment | principal brief (Dir 2 secondary); rows 3, 19 | owner-only | supplied per session on the task when R8 runs; **non-gating** | R8 |

The PVR is approvable with no `missing`/`owner-only` gate open on a **core** requirement: the only
`owner-only` row (molab) feeds the **non-gating** optional R8. No up-front card is owed.

### Requirements

#### R1: Pre-registered anchor-size sweep protocol
Story: As the researcher, I want the sweep fully pre-registered before any scored run, so that k\* and the curve are not chosen against results.
Acceptance:
- Given no corpus is yet loaded, when the pre-registration is committed, then it fixes the k-grid, the deterministic hash-ranked nested k-point selection rule, the §6 metric, the seed set (≥5), and the k\* stabilization criterion, with a content digest.
- Given the pre-registration is committed, when any scored run executes, then it reads the committed grid/rule/digest and records that digest in its output.

#### R2: CPU-only, session-free core execution
Story: As the researcher, I want the core sweep to run entirely on CPU, so that no GPU session is in the critical path.
Acceptance:
- Given no molab session is supplied, when the 2D/RDKit core sweep runs, then it completes every k and seed and produces the learning curve with $0 spend and no GPU call.
- Given the core run completes, when its spend/compute is inspected, then it records $0 and no molab/Modal/Vertex usage.

#### R3: Anchor-size learning curve with U1/U2 uncertainty
Story: As the researcher, I want held-out transport error as a function of k with honest uncertainty, so that the curve is interpretable and publishable.
Acceptance:
- Given the sweep completes, when the result is produced, then it reports held-out §6 error at each k with U1 (between-member SD) and U2 (cross-seed spread), as a committed figure and table.
- Given the curve, when a reader inspects it, then each point names its k, its two uncertainty bands, and the held-out fold size (with an underpowered-fold "cannot tell" note where folds are tiny).

#### R4: k\* identification
Story: As the researcher, I want the minimum sufficient anchor size reported as a concrete number, so that the paper has a citable result.
Acceptance:
- Given the curve and the pre-registered stabilization criterion, when k\* is estimated, then it is reported as a number with an uncertainty interval, or as an explicit "no stabilization observed within the grid" with the evidence.
- Given k\* is reported, when its derivation is inspected, then it follows the committed criterion with no post-hoc threshold change.

#### R5: Never-trained-on / leakage discipline
Story: As the researcher, I want the held-out remainder used only as an external check, so that the result is not inflated by leakage.
Acceptance:
- Given any k and seed, when the surrogate is fit, then the held-out remainder is disjoint from the train set and is never used for fitting or model selection (asserted at score time, M7).
- Given the selection rule, when it is applied, then it was committed before the corpus was loaded (R1 digest).

#### R6: Model-collapse framing
Story: As the researcher, I want the below-k\* regime characterized honestly against the collapse literature, so that claims are calibrated.
Acceptance:
- Given the curve, when the writeup characterizes the k < k\* regime, then it names it the insufficiency/collapse-onset regime and states what the curve shows and does not show (power, fold size).
- Given the framing, when a claim is made, then it cites the anchor's stabilizing role (Shumailov et al. 2024) without overclaiming beyond the measured domain.

#### R7: Weave trace + checkpoint on every run (fail-closed)
Story: As the researcher, I want every run traced and checkpointed, so that results are reproducible and integrity is enforced.
Acceptance:
- Given a scored run, when it executes, then each stage emits a W&B Weave trace and a content-addressed checkpoint; with no Weave backend the run fails closed (rows 3, 19).
- Given a completed run, when it is re-executed from committed seeds/config, then it reproduces the curve and k\* within the reported uncertainty.

#### R8: Optional, non-gating 3D-arm anchor comparison
Story: As the researcher, I want an optional check of whether the 3D/Boltz arm needs more or less anchor than the 2D arm, so that the paper can note it when a session is available.
Acceptance:
- Given a molab session is supplied on the task, when the 3D arm runs on ~50 co-folds, then it reports its own anchor-size curve alongside the 2D arm; a stale session (401/403/410) pauses this arm UNAVAILABLE and asks for a fresh session — it never blocks R1–R7.
- Given no session is supplied, when the POC is delivered, then R8 is recorded UNAVAILABLE and the core result stands complete without it.

#### R9: Reproducible publication artifact
Story: As the researcher, I want the figure, k\*, and a method writeup committed as evidence, so that the POC is publication-ready and reproducible.
Acceptance:
- Given the sweep completes, when the artifact is committed, then it includes the learning-curve figure, the k\* (or "no stabilization") statement, and a method writeup, all under the workstream evidence path.
- Given a reviewer, when they re-run from the committed seeds/config, then they reproduce the figure and k\* within the reported uncertainty.

### Open questions

- A2/A3 (the selection of Direction 2 and the sequencing of 1/3/4) are ratified or redirected by the
  principal at this PVR gate. If the principal prefers a different first direction, this PVR is
  redrafted for it.
- The exact k-grid upper bound ("full") and the k\* stabilization tolerance are fixed in the R1
  pre-registration at the start of build, not here (implementation detail, T3).

## Decisions

| Id | Decision | By |
|---|---|---|
| [row 1](https://github.com/supmo668/bioFM/blob/main/airdlc/context/transport-anchor-efficiency/approvals.md) | Found by: experiment (learning); ml lens applies — evaluation is a held-out real-data metric over a trained surrogate (A1, T1) | Agent · assumed |
| [row 2](https://github.com/supmo668/bioFM/blob/main/airdlc/context/transport-anchor-efficiency/approvals.md) | Selected Direction 2 (minimal anchor size k*) as the first method-publication POC experiment: CPU-only core with no molab session in the critical path (the program's dominant failure mode — five dying sessions), concrete citable k* with U1/U2, reuses landed Phase-A infra, model-collapse-literature-ready, and sequences Directions 4 (win condition = reduce k*) then 1/3. Directions 1/3/4 are later tickets (row 211). (A2, T1 approach) | Agent · assumed |

## Open questions

none
