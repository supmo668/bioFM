# PVR review: organ-chip-sim

The /define page for `organ-chip-sim`: 0 questions, 0 decided, 0 not decided. The ledger is [questions.jsonl](https://github.com/supmo668/bioFM/blob/main/workstreams/organ-chip-sim/define/questions.jsonl).

## Readback

- Vision: A hardened, runnable in-silico drug-transport Environment (five-verb configure/reset/step/observe/score) over the chipsim-transport surrogate (RDKit + Boltz-2 arms), judged against a frozen real-data anchor (TDC Caco2_Wang + Pgp) — the first concrete, biologically-inspired "lab-on-a-chip" environment of the organ-chip-sim initiative.
- For: matthew-mo (solo researcher) and the organ-chip-sim programme; downstream, the feed-forward environment generator and the self-improvement loop that build on a working first environment.
- In: a computing environment that emits transport outcomes over a learned surrogate; a frozen never-trained-on real-data anchor scored for drift; molab-first free-tier GPU path; honest within-ensemble uncertainty; a null finding is a publishable outcome.
- Out: the feed-forward NL-spec generator and the async self-improvement loop (both deferred to spike-gated follow-on tickets, approvals row 211); literal multi-body molecular dynamics; any claim of lung fidelity (intestinal→lung is an explicit limitation).
- Found by: experiment (learning) — the brief leaves the method open and the transport leg is a model trained on data ("a drug transport model based on synthetic data & biological simulation models"); `ml` lens set at PVR approval by `define-page intake-tag`.
- Could not read: none.

## Decision flow

<!-- hacp-lint allow decision-flow: no question has been asked yet -->
No question has been asked yet.

## Questions

No question has been asked yet.

## PVR

First workstream of the "From Vision to Environment" initiative (CONA-231, ws CONA-232).
Selected by `/create` over 5 candidates (`workstreams/organ-chip-sim/SELECTION.md`): a
`refine` of the chipsim-transport-poc surfaces, weighted 108.0. Experiment mode (the method
is open and the transport leg is learned). New scope is closed under approvals row 211:
scope arriving after approval opens a new ticket.

### Human input

- Requested by: matthew-mo
- Engineering owner: matthew-mo
- 2026-12-22 — Vision stated by matthew-mo (CONA-231, verbatim extract): a large initiative whose
  first comprehensive stage is "multiple feasibility studies driven by deep data collection &
  research feasibility analysis on in silico method inspired by biomimic system engineering of the
  concept 'Lab-on-a-chip'"; "a viable drug transport model based on synthetic data, & biological
  simulation models … start with available data as reference, but derive methodology to build the
  environment … without data constraints, to be a fully autonomously improve method that ride on
  the capabilities of BLM (biological language models)"; tools named: "GXL dataset search &
  curation, undermind paper research, all publicly available datasets" (institutional email
  mangyinm@alumni.cmu.edu); success criterion: "a strong feasible direction or feed-forward system
  to create and generate an in-silico environment of a biologically inspired constructed physical
  environment (such as various Organ-on-chip devices)"; packaging vision: "an end-to-end sandbox
  developer interface for generating an environment from scratch, and ability to carry out async
  self-improvement through background simulations and use of biological models"; constraints:
  "solo research project, free tier compute via molab (32GB GPU), modal should be leveraged first
  by not incurring high bills. Before Vertex GCP is required… No immediate urgency."
- Carried forward from chipsim-transport-poc (the direct predecessor, same programme): the board's
  standing envelope — molab-first GPU, Vertex only on a recorded insufficiency finding under a $300
  cap, "a null finding is an accepted publishable outcome."

### Agent assumptions

All tiered per approvals row 31 (T1 outcome-changing, T2 approach, T3 implementation). Each is an
Open question until the principal confirms it at the PVR gate.

- A1. Found by: experiment (learning) — the brief leaves the method open and the transport leg is a
  trained model. `ml` lens set at PVR approval by `define-page intake-tag`. **T1.** Outcome: sets the
  review lens and the sealed-TDD contract. (route: assumed)
- A2. **The "without data constraints / fully autonomous" framing is reframed to "minimal labeled
  anchor + synthetic generation."** This is a feasibility fact, not a preference: fully-synthetic
  retraining with no external anchor is proven to collapse (Shumailov et al., Nature
  s41586-024-07566-y; Seddik). A small frozen, never-trained-on real-data set (TDC Caco2_Wang + Pgp)
  is required to keep any later self-improvement loop honest. **T1.** Outcome: changes the stated
  vision; the principal may reject and instead pursue the data-free direction as an explicit research
  risk (that is the deferred self-improvement-loop spike, not this environment). (route: assumed)
- A3. **Scope is the first runnable environment only.** The feed-forward generator and the async
  self-improvement loop (the packaging vision) are deferred to spike-gated follow-on tickets (both
  routed to spike by `/create`, confidence 2 < floor 4). **T1.** Outcome: scope boundary. (route: assumed)
- A4. "Environment of a biologically-inspired constructed physical system" is realized as the
  five-verb Environment contract (configure/reset/step/observe/score) already drafted in
  `projects/lung-on-chipsim/chipsim/sandbox/env.py`, made to actually compute a transport outcome
  over the learned surrogate — not literal multi-body molecular dynamics. **T2.** Outcome: approach. (route: assumed)
- A5. "From scratch" means assemble existing open engines/models (surrogate + Boltz-2 + RDKit),
  not invent a new simulator. **T2.** (route: assumed)
- A6. "GXL dataset search" is read as Google Dataset Search (GXL alone is a graph file format). **T3.**
  Confirmable at the gate. (route: assumed)
- A7. Engineering owner is matthew-mo (no separate build lead set). **T3.** (route: assumed)
- A8. The non-LBM baseline is an RDKit physicochemical-descriptor model (cheap, $0). **T2.** (route: assumed)
- A9. Vertex dollar figures are agent estimates; the gate approves the ceiling, not the estimate. **T2.**

### Vision

A hardened, **runnable in-silico drug-transport Environment**: feed it a compound (SMILES) plus
barrier/device parameters, and it computes a transport outcome (passive permeability, with an efflux
signal) over a learned surrogate whose feature arms are a cheap RDKit physicochemical model and the
Boltz-2 biological-model affinity arm. The environment exposes the five verbs
configure/reset/step/observe/score, reports honest within-ensemble uncertainty, and is judged every
run against a **frozen, never-trained-on real-data anchor** (TDC Caco2_Wang passive permeability +
Pgp efflux). It is the first concrete environment of the organ-chip-sim programme — the thing the
later feed-forward generator and self-improvement loop will stand on — and it converts the lung
pre-print's central lesson ("nothing was run") into a working, measured environment. The
intestinal→lung tissue gap is stated as an explicit limitation, not papered over. A defensible null
finding (the biological-model arm does not beat the cheap baseline on the held-out anchor) is an
accepted, publishable outcome.

### Experiment record

#### 1. Decompose
- **What must be found & how judged:** whether the environment can emit a transport outcome whose
  held-out accuracy on the frozen anchor (TDC Caco2_Wang scaffold split; Pgp as a binary efflux
  sanity signal) is measurable and honest, and whether the Boltz-2 biological-model arm beats the
  RDKit baseline on that anchor. Judged by held-out regression error (e.g. Spearman/RMSE on logPapp)
  and calibration of the reported uncertainty — not by any lung claim.
- **Given:** the chipsim-transport surrogate + feature-arm protocol + frozen eval harness + @stage
  trace/checkpoint seam; the open anchor datasets; the 32 GB molab runner (one Boltz-2 co-fold
  proven to fit at 29.9 GiB / ~230 s). **Free to change:** the surrogate head, the feature
  representation, the env's step/observe/score wiring, the ensemble/uncertainty method, the split.
- **Parts that could cause failure:** (a) the prewired env never emits numbers; (b) the Boltz-2
  affinity *value* ranks close analogues poorly (only its binary binder probability is trustworthy —
  blm-feasibility.md f3), so the LBM arm may not beat the baseline; (c) throughput (~hundreds of
  co-folds/day/GPU) caps how much Boltz-2 feature coverage is affordable; (d) the anchor is
  intestinal, so any lung reading is invalid.
- **Smallest sanity case (seconds):** score one held-out compound through configure→reset→step→
  observe→score with the RDKit arm only (no GPU), asserting a finite logPapp and a finite uncertainty
  come back. That is the sanity case for everything else.

#### 2. The trial loop and its bottleneck
- **One trial, end to end:** featurize a compound set (RDKit arm: ms/compound, measured; Boltz-2 arm:
  ~230 s/compound, measured on molab), train/refit the surrogate head (seconds–minutes, estimated),
  score the frozen anchor (seconds). **The Boltz-2 feature pass is the bottleneck** (co-fold VRAM +
  wall clock), by two-to-three orders of magnitude over every other leg.
- **Trials in the brief's size:** the brief has no urgency; the size is the trial budget below.
- **Decision on the bottleneck (made on a measured figure — plan item 2):** default is to **shrink**
  it — cache Boltz-2 features once per compound (content-addressed via the @stage checkpoint seam),
  so the co-fold cost is paid once and every surrogate/ensemble trial reuses it; a full-corpus Boltz-2
  pass is gated behind its own finish-test measurement and is not assumed. Removing it (drop the LBM
  arm) is the null-result fallback; accepting it (spend the budget on few long passes) is rejected
  because the RDKit arm makes cheap trials available.

#### 3. Formulation as hypotheses
- **Input & scaling:** SMILES → RDKit descriptors (standard scaling) and/or Boltz-2 affinity/binder
  features. *Hypothesis:* these features carry enough signal for passive permeability. *Fails if:* the
  held-out error is no better than a mean predictor. *Cheapest test:* RDKit-arm-only surrogate on the
  anchor scaffold split (minutes, no GPU).
- **Output & range:** logPapp (continuous, cm/s in log space) + a binary efflux signal. *Hypothesis:*
  a single regression head + a classifier head suffice. *Fails if:* calibration is degenerate.
  *Cheapest test:* fit on the anchor, inspect residual + calibration plots (minutes).
- **Objective:** regression loss on logPapp with an ensemble for uncertainty. *Hypothesis:* a small
  ensemble gives honest within-ensemble uncertainty (never cross-tissue uncertainty). *Test:*
  ensemble spread vs held-out error on the anchor (minutes).
- **Difficulty order / held-out:** scaffold split (not random) is "held-out" — generalisation to
  unseen chemotypes. *Hypothesis:* scaffold split is the honest test. *Test:* compare random vs
  scaffold split error (minutes).
- **Candidate methods (none chosen before item 2):** RDKit-descriptor regressor (baseline);
  Boltz-2-feature-augmented regressor (LBM arm). The reasoning BLMs (BioReason etc.) are an *auxiliary*
  role only (they output biology reasoning/labels, not transport values — blm-feasibility.md f6) and
  are **out of scope** for this environment.
- **Domain reference:** `reference/REFERENCE-LENS-ML.md` applies (a learned transport model). Its
  checks M1–M8 apply as hypotheses, cited by id in the A&D (not copied here); cheapest tests are the
  held-out split (I-series) and leakage checks. Carried to `/design`.

#### 4. Size, budget and trip-wire
- **Size:** trials, as in the predecessor PoC. **Budget: 20 trials. Trip-wire: 40** (a 2× multiple;
  reason: matches the PoC's envelope and stops runaway tuning for a fresh §1–§3 diagnosis). The
  principal approves these at the gate.
- When the ledger's running cost passes the trip-wire, work stops for a written §1–§3 re-diagnosis
  before any further experiment.

#### 5. Envelope and ledger
- **Envelope (no ruling needed):** any §3 choice up to the budget on the molab-first path; expected
  irreversible cloud spend $0. **Outside the envelope (needs a ruling):** escalating a GPU leg off
  molab (requires a measured, ledger-recorded insufficiency finding — fit >32 GB @ batch 1 / finish
  >12 h / availability), any Vertex spend (under the $300 cap with halt-and-ask), or adding the
  deferred generator/loop scope.
- **Ledger:** `workstreams/organ-chip-sim/ledger.md`, one row per finished experiment, unit = trials,
  same shape as the predecessor; it is also the record of record for insufficiency findings.

#### First five work items (top two fixed)
1. **Measure the loop.** Time the full trial on the machine we have: RDKit-arm featurize rate, surrogate
   refit time, anchor-score time; confirm the Boltz-2 co-fold figure (~230 s) still holds. Executes;
   read code while it runs.
2. **Decide the bottleneck** on that figure: confirm shrink-by-caching (content-addressed Boltz-2
   feature cache) and re-measure the effective per-trial cost with the cache warm.
3. Cheapest §3 test first: RDKit-arm-only surrogate on the anchor scaffold split (minutes, no GPU).
4. Calibration + ensemble-uncertainty check on the anchor.
5. Boltz-2-feature-augmented surrogate on the same split; compute the LBM-vs-baseline delta.

The plan's first two work items are the measurement and the bottleneck decision.

### Goals & success metrics

1. The environment emits a transport outcome end-to-end through all five verbs on a held-out compound,
   with a finite prediction and a finite uncertainty (R1, R2).
2. The LBM-vs-baseline delta on the frozen anchor's scaffold split is reported with its uncertainty —
   a positive, null, or negative result each being an accepted, recorded outcome (R3, R4).
3. The anchor stays honest: the frozen held-out set is never trained on, and a leakage check proves it
   (R4, R5).
4. The whole measured run executes on the molab-first free-tier path at $0 irreversible spend, Vertex
   reached only on a ledger-recorded insufficiency finding under the $300 cap (R6).
5. Uncertainty is within-ensemble only and the intestinal→lung gap is stated as an explicit limitation
   wherever a result is reported (R2, R7).

### Out of scope (YAGNI)

- The feed-forward NL-spec → runnable-environment generator (deferred spike/ticket).
- The async self-improvement / active-learning loop (deferred spike/ticket).
- Any lung-tissue fidelity claim; literal multi-body molecular dynamics; wet-lab or new data collection;
  the reasoning-BLM (BioReason) arm as a transport-value source; a hosted multi-user UI (a local marimo
  presentative surface is allowed but is the runner-up refinement, not this scope).

### Constraints

- Solo project; molab 32 GB GPU is the default runner; Modal/Vertex only on a recorded insufficiency
  finding; $300 Vertex cap with halt-and-ask; expected irreversible spend $0.
- Open, citable data only (TDC CC BY 4.0; BindingDB CC BY 4.0 / CC BY-SA 3.0); Boltz-2 is MIT; the
  reasoning-BLM licences (BioReason CC BY-NC-SA, ESM3 restricted) are irrelevant while those models are
  out of scope.
- A null finding is a publishable outcome; honesty (no fabricated rows, within-ensemble uncertainty
  only) is a hard constraint carried from the predecessor's sealed suite.

### Inputs held / missing

| Input | Kind | Named in | Status | Where held / gate | Needed by |
|---|---|---|---|---|---|
| TDC `Caco2_Wang` (passive permeability) | data | CONA-231 vision ("available datasets"); dataset-feasibility.md | held | public, TDC (PyTDC), CC BY 4.0 | R1, R3, R4 |
| TDC `Pgp` efflux flag | data | dataset-feasibility.md | held | public, TDC, CC BY 4.0 | R3, R4 |
| Boltz-2 weights/runtime (affinity arm) | data | CONA-231 ("Boltz"); blm-feasibility.md | held | public, MIT (jwohlwend/boltz) | R3 |
| molab 32 GB GPU runner | environment | CONA-231 constraints; predecessor PoC | owner-only | Infisical `/dev/molab` (`MOLAB_M8_TOKEN`,`MOLAB_M8_URL`); the predecessor noted a stale/410 credential | R1, R3, R6 |
| W&B `WANDB_API_KEY` (Weave observability) | credential | predecessor R7 (wildcard-ml) | held | Infisical `/dev/AI`, CTO-bindable | R6 |
| BindingDB (richer affinity, optional) | data | dataset-feasibility.md | held | public, CC BY 4.0 / BY-SA 3.0 | — |

The molab credential is `owner-only` and the predecessor flagged a 410; its refresh is gated at the
PVR card (humanAction: refresh the molab sandbox token in Infisical `/dev/molab` if stale). The PVR is
not approved while this depended-on row lacks an answered gate.

### Requirements

#### R1: Environment computes a transport outcome
Story: As a researcher, I want to configure the environment with a compound and barrier parameters and get a transport prediction back, so that I have a runnable in-silico chip environment rather than a prewired stub.
Acceptance:
- Given a compound SMILES and a valid barrier/device config, when I call configure then reset then step then observe, then the environment returns a finite passive-permeability prediction (logPapp).
- Given the same call, when I call observe, then a finite within-ensemble uncertainty accompanies the prediction.
- Given a malformed SMILES, when I configure, then the environment raises a typed error and emits no prediction.

#### R2: Honest, bounded uncertainty and stated tissue gap
Story: As a reviewer, I want every reported outcome to carry within-ensemble uncertainty and an explicit intestinal→lung limitation, so that no result overclaims fidelity.
Acceptance:
- Given a scored prediction, when I read score output, then it reports an uncertainty derived only from the ensemble spread, never a cross-tissue term.
- Given any result surface (score output, report, figure), when it is produced, then it carries the stated limitation that the anchor is intestinal and does not transfer to lung except as a passive-permeability prior.

#### R3: LBM-vs-baseline delta on the frozen anchor
Story: As a researcher, I want the Boltz-2 affinity arm compared against the RDKit baseline on a held-out scaffold split, so that I learn whether the biological model adds transport signal.
Acceptance:
- Given the frozen anchor scaffold split, when both arms are scored, then the environment reports each arm's held-out error and the delta with its uncertainty.
- Given a run where the LBM arm does not beat the baseline, when the result is recorded, then it is accepted as a valid null/negative finding (no failure state, no fabrication).

#### R4: Frozen never-trained-on anchor
Story: As a reviewer, I want the held-out anchor to be frozen and provably never trained on, so that the reported accuracy is honest.
Acceptance:
- Given the sealed allocation, when training runs, then no record in the frozen anchor appears in any training or calibration bucket.
- Given a completed run, when a leakage check runs, then it passes (the frozen anchor's records are disjoint from all trained-on records) or the run is rejected.

#### R5: Deterministic replay
Story: As a reviewer, I want the same config and seed to reproduce the same scores, so that results are auditable.
Acceptance:
- Given a fixed config and seed, when the scoring run is repeated, then it reproduces the same scores exactly.

#### R6: molab-first, $0-expected compute with recorded escalation
Story: As the owner, I want every GPU leg to run on the free molab runner by default and escalate only on a measured insufficiency, so that I incur no surprise bills.
Acceptance:
- Given a GPU leg that fits molab, when it runs, then it runs on molab and records $0 irreversible spend.
- Given a GPU leg that does not fit/finish/avail on molab, when it escalates, then a ledger insufficiency row (fit/finish/availability + measurement) exists before any Vertex spend, and spend halts and asks at the $300 cap.

#### R7: Observability and checkpointed runs
Story: As the owner, I want runs traced and checkpointed so I can follow along and resume, so that a long feature pass is not lost.
Acceptance:
- Given a scored run, when it executes, then each pipeline stage emits a W&B Weave trace and a content-addressed checkpoint that a re-run reuses.

### Open questions

- Q1 (confirm A2, **T1**): accept the reframing to "minimal labeled anchor + synthetic generation" (the data-free/fully-autonomous direction becomes the deferred self-improvement-loop spike, not this environment)? Recommended: **accept** — fully-synthetic retraining is proven to collapse.
- Q2 (confirm A3, **T1**): accept scoping this workstream to the first runnable environment, deferring the feed-forward generator and the self-improvement loop to spike-gated follow-on tickets? Recommended: **accept**.
- Q3 (confirm A6, **T3**): "GXL dataset search" = Google Dataset Search? Recommended: **yes**.
- Q4 (input gate): is the molab credential in Infisical `/dev/molab` current, or does the sandbox token need refreshing (predecessor saw a 410)? Recommended: **refresh if stale**; otherwise the first GPU leg blocks.
- Q5 (confirm A7): engineering owner matthew-mo? Recommended: **yes**.

## Decisions

| Id | Decision | By |
|---|---|---|
| [row 1](https://github.com/supmo668/bioFM/blob/main/workstreams/organ-chip-sim/approvals.md) | Found by: experiment (learning) | Agent · assumed |
| [row 2](https://github.com/supmo668/bioFM/blob/main/workstreams/organ-chip-sim/approvals.md) | define run in experiment mode (PVR body is the experiment record); ml lens applies (M1-M8) | Agent · delegated |

## Open questions

none
