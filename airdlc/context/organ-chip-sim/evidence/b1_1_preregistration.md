# B1.1 Phase B spike — pre-registration of the bounded-anchor falsification (CONA-309)

Status: **pre-registered BEFORE the corpus is in hand.** This document fixes the verify
protocol — the held-out subset, its size N, the metric, the pass-bar and the null rule — and is
committed while the frozen-anchor corpus is still unreachable (the authorised PyTDC/Dataverse path
is in an origin outage, see `b1_1_phase_b_spike_scoping.md`). Committing it now is the strongest
possible pre-registration: no data had been loaded and no result had been seen when the rule and N
were chosen, so the held-out subset cannot have been selected against an outcome.

Authority: approvals row 21 (principal accepted "Bounded anchor + provision", card `9fb1a9b9` on
CONA-232, 2026-12-28). Reopens no scope (approvals row 211). This finalises CONA-309's own verify
protocol; it designs no generator and builds no loop.

## The claim being falsified (PVR goal 6, R8/R9)

From a target/NL specification, can a BLM-driven generator compose a *runnable* environment — of
the Phase A five-verb, frozen-anchor-judged shape (R9) — that matches a held-out reference **better
than a fixed baseline**?

The spike reuses the Phase A `chipsim-transport` engines **unchanged** (AND §2/§3 five-verb shape,
§6 frozen-anchor scoring). The two things being compared are two *environment configurations*:

- **Treatment arm** — the environment configuration **composed by the BLM generator** from the NL
  specification (the BLM text-reasoning leg runs on GPU; see "Compute envelope").
- **Baseline arm** — a **fixed RDKit baseline** environment configuration, declared here, composed
  by no model.

Each arm is instantiated as the Phase A five-verb env, run, and scored against the bounded
held-out anchor by the unchanged §6 metric. The falsification question is whether the treatment
arm's anchor match **beats** the baseline arm's.

## Pre-registered held-out subset (the bounded anchor)

The bounded anchor is a fixed, deterministic, **never-trained-on** subset of the real TDC frozen
anchor (`Caco2_Wang` permeability + `pgp_broccatelli` efflux; the whole authorised corpus, ingest
`SOURCES`). It is a declared *slice of the frozen anchor*, reused unchanged — not a new anchor.

**Selection rule (fixed here, before any data is loaded):**

1. Load the union corpus via the authorised PyTDC path and assign each row its chemical identity
   exactly as Phase A ingest does: `compound_id = canonical SMILES` (RDKit `MolToSmiles`;
   `chipsim_transport.corpus.ingest.canonical_id`). Deduplicate to distinct `compound_id`s over the
   union of both sets (one molecule = one unit, as `group_by_scaffold` already does).
2. For each distinct compound compute a **fixed content hash**:
   `key = sha256(compound_id.encode("utf-8")).hexdigest()`. The key depends only on the canonical
   SMILES string — never on the target value `Y`, the task, the measured result, or any run output.
3. Sort the distinct compounds **ascending by `key`** (lexicographic hex). Break the (vanishingly
   unlikely) tie by `compound_id` ascending.
4. Take the **first N** compounds. This set is the bounded anchor. It is frozen for the spike: the
   same rule applied to the same corpus reproduces it exactly, for any reader.

Why a content hash and not a random seed: a hash of the canonical SMILES is reproducible by anyone
holding the corpus, carries no hidden state, and cannot be re-rolled to chase a result. The rule is
declared in full above, so even the "first N" is not a free parameter once N is fixed.

**Never-trained-on discipline (R4 / §A6):** the bounded anchor is a *reported external check only*.
No surrogate, ensemble member, or generated env is fit or selected on it. It is the frozen
reference the two arms' predictions are compared against — never a training or selection target.
This is the same discipline Phase A applies to the full anchor, restricted to a declared slice.

> **Deviation (recorded 2027-01-02, reviewer-ml hold on PR #140):** as actually scored, this
> discipline is realised as scaffold-CV *within* the 64 (held-out ≠ train within each seed, and the
> protocol is symmetric across both arms), not a literal "never in any train fold, ever" reference.
> The literal complement-fold reading was infeasible (≈254 GPU-h). This does not change the verdict —
> see **§ Deviation from the literal pre-registration** below for the full reconciliation.

## Pre-registered size N = 64

N is sized so the whole bounded pass fits **one ~12 h molab session with margin**, from the
*measured* per-compound Boltz-2 cost — not a guess.

- Measured per-compound Boltz-2 co-fold cost (E1, `evidence/p5_1_boltz_measurement.json`):
  **440.82 s/compound** across the 3-member transporter panel (ABCB1 + ABCG2 + SLC15A1), peak VRAM
  29.9 GiB < 32 GiB. The co-fold is per compound, independent of task, so one featurisation serves
  both the permeability and efflux heads.
- Session budget: 12 h = 43 200 s. Reserve **25 %** for session startup + Boltz model load, the BLM
  generator (text-reasoning) leg, checkpoint I/O, and run-to-run variance → usable Boltz time
  ≈ 32 400 s ⇒ N_max ≈ 73.
- **Committed N = 64** (within the pre-registered 60–80 ballpark; approvals row 21 / card
  `9fb1a9b9`). Arithmetic: 64 × 440.82 s ≈ 28 213 s ≈ **7.84 GPU-h** for the LBM arm, leaving
  ≈ 4.16 h (≈ 35 % of the session) for the generator leg, startup and checkpoint margin.
  Conservative on both fit (29.9 GiB measured) and finish (7.84 h ≪ 12 h).

The post-selection composition (how many of the 64 fall in each task) falls out of the deterministic
rule and is **recorded, not chosen**, when the corpus is loaded. With ~2077 distinct compounds
(906 permeability + 1212 efflux − 41 shared), a hash-uniform draw of 64 gives both heads enough
held-out points for their metrics; the exact split is reported with the result.

## Pre-registered metric, pass-bar and null rule

- **Metric:** the unchanged Phase A §6 anchor-delta via `chipsim_transport.eval.harness.EvalHarness`
  — RMSE and Spearman for the permeability head, ROC-AUC for the efflux head, each with its
  registered null bar and `METRIC_DIRECTION`. ≥ 5 distinct eval seeds (`MIN_SEEDS`), each resampling
  its own split, so every reported delta carries its across-seed spread (ml-lens M8).
- **Comparison:** treatment arm (BLM-composed env) vs baseline arm (fixed RDKit env), direction-aware
  per metric, judged against the pre-registered null bar exactly as `delta()` already does.
- **Pass (the claim survives falsification):** the BLM-composed env's anchor match **beats** the
  fixed RDKit baseline on the held-out bounded anchor, by more than the null band, on the primary
  metric. A pass opens the Phase B build ticket with its **own** A&D + sealed suite (it does not land
  a feature here).
- **Null (the claim is falsified):** a non-beat — the treatment arm fails to beat the baseline beyond
  the null band — is an **accepted recorded null** (R6 / A&D K-2, publishable). It opens no build and
  fabricates nothing. This is the honest outcome, not a failure to engineer around.
- **Unavailable (neither pass nor null):** if an arm cannot run — the BLM/Boltz GPU leg has no live
  molab session, or the corpus cannot be provisioned — the harness emits **no delta** for that pair
  and records the reason (`EvalReport.unavailable`, the existing R6/§A3 design). An unavailable arm is
  **never** reported as a null: a null is a *measured* non-beat, not an untested method. The spike
  then pauses on the missing input and is resumed, not recorded as falsified.

## Honesty constraints carried over

No coding agent writes a biological number; provenance is `cited`/`derived`/`assumed`; the frozen
anchor and its units tripwire (`assert_target_units`, T4) and the leakage guards are enforced on
whatever is fetched — no value is written from a snippet. The bounded anchor is a declared slice of
the frozen anchor, reused unchanged; it is not an edit to the hash-covered Phase A evidence.

## Deviation from the literal pre-registration (recorded 2027-01-02, reviewer-ml hold on PR #140)

This section is added **after** the falsification ran, to reconcile what was scored with the
literal wording above (esp. §"Never-trained-on discipline"). It records the gap exactly so the
durable record says what the data supports. It reopens no scope (approvals row 211): it is
precision on the existing result, not a new verify protocol, and it changes no measured number and
no verdict. It is mirrored in the module docstring of `b1_1_run_falsification.py` (lines 30–38) and
the `interpretation` block of `b1_1_falsification_full.json`.

**What the wording above asserts.** The bounded anchor is read as a *never-trained-on held-out
reference* — a set the surrogate is never fit on.

**What was actually scored.** The unchanged §6 `EvalHarness` resamples a scaffold-disjoint split
**within the N=64 bounded anchor** per seed: the surrogate is fit on the anchor's own train fold and
scored on its disjoint held-out fold (held-out ≠ train within each seed; M7 re-asserted at score
time). Within any single seed no held-out compound is in that seed's train fold, but across the 5
seeds every anchor compound appears in some train fold. So the realised discipline is **scaffold-CV
within the 64**, not the literal "never in any train fold, ever" reading.

**Why the literal reading was infeasible.** The literal never-trained-on-complement reading would
fit the surrogate on the ~2013-compound corpus complement and score on the 64. That needs Boltz-2
co-fold features for the complement too — ≈254 GPU-h (≈22 molab sessions): the **K-2 infeasibility
the bounded anchor exists to avoid** (Phase A accepted it as infeasible, approvals row 20). The
committed N=64 cost model (7.84 GPU-h, §"Pre-registered size N = 64") is only arithmetically
consistent with scoring the 64 as a self-contained universe — Boltz features for exactly the 64 —
which is the CV-within-64 protocol above.

**Why the non-beat is still a fair falsification.** The deviation is **symmetric across both arms**:
the LBM (treatment) and RDKit (baseline) arms use the identical protocol, the identical per-seed
scaffold-disjoint splits and the identical seeds, scored head-to-head on the same held-out folds.
Neither arm is advantaged by the CV-within-64 choice, so the falsification question — does the
BLM-composed env **beat** the fixed baseline — is answered fairly and the verdict is unaffected.

**Which metric carries the result.** The per-task held-out folds are tiny (~5–8 points/seed), so
only **RMSE** (unbounded) has discriminating power, and there LBM is genuinely worse (0.773 vs 0.591
mean; delta +0.182 inside the ±0.498 null band). **Spearman** (null halfwidth 1.515 on a [−1,1]
metric) and **ROC-AUC** (null halfwidth 0.487 on [0,1]) are **underpowered**: a "null" verdict there
means *cannot tell*, not *does not beat*. The accepted recorded NULL rests on RMSE, the powered
metric; the other two are reported for completeness, not as three co-equal nulls.
