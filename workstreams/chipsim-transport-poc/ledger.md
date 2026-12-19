# Experiment ledger — chipsim-transport-poc

Unit of cost: trials. Budget 20, trip-wire 40. The money ceiling is the $300 **Vertex AI
escalation cap** (§4 of the PVR), not a budget: expected irreversible cloud spend on the
planned molab-first path is $0. A row is added when an experiment finishes. Passing either
trip-wire stops the work for a fresh §1–§3 diagnosis before any further experiment.

This ledger is also the record of record for **insufficiency findings**. No GPU leg moves
off molab without a row here naming the leg, which test it failed (fit: >32 GB VRAM at
batch size 1 after standard memory reductions; finish: >12 h projected wall clock or a
session limit that checkpoint-resume cannot carry; availability: runner down or quota
refused), and the measurement behind it. Cost alone is never a reason.

## GPU runner ladder (escalation order)

Updated per the principal directive on HACA-158 (2026-12-19): a free-tier middle rung was
added between molab and Vertex. A recorded insufficiency finding escalates **one rung at a
time**, in this order:

1. **molab 32 GB** — the default runner for every GPU leg it can carry. No row needed; $0.
2. **Modal hackathon free tier** — tried **only after** a recorded insufficiency finding
   against molab, **before** Vertex. Credentials in Infisical `dev` `/hackathon`
   (`MODAL_TOKEN_ID2` / `MODAL_TOKEN_SECRET2`). **$30 is a hard cap** (free tier); $0 real
   spend. Each escalation to this rung records its own ledger row.
3. **Vertex AI** — only if the Modal rung is *also* insufficient. `$300` cap, `tools/spend
   check --cap 300` halts and asks; `VertexRunner` cannot be constructed without an
   `InsufficiencyFinding` parsed from this file (A&D §4.2).

Cost ordering is molab (free) → Modal hackathon (free, $30 cap) → Vertex ($300 cap, paid).
Cost is never the trigger to leave a rung; only a measured fit / finish / availability
insufficiency escalates.

*Build note:* the production runner policy code (`runners/policy.select`, `runners/vertex`)
on this branch implements the molab → Vertex path only; the Modal middle rung is recorded
here as policy but is **not yet wired into `select`**. It was never reachable in this
ticket — the only GPU leg run (the sanity case below) fit molab, so nothing escalated.
Wiring the Modal rung into the runner surface is a runner-code change the CTO reserved
(HACA-662 close); it rides a follow-up or the CTO's next A&D touch, not this POC branch.

## Experiments

| # | hypothesis | change | cost | result | rules out | running cost |
|---|---|---|---|---|---|---|
| 1 | Does one Boltz-2 affinity co-fold of the worst-case panel protein (ABCB1, 1280 aa) fit the 32 GB molab runner and finish in a workable time? | 5-compound sanity case (PVR acceptance item 3): 1 warm-up + 5 ABCB1 co-folds on the live PAIR molab sandbox (RTX PRO 6000 Blackwell), Boltz-2 2.2.1, batch 1, `--no_kernels` pure-PyTorch triangle path (conservative upper bound on VRAM **and** wall clock). `measured`. | 1 trial | **FIT PASS.** Peak VRAM 30 573 MiB ≈ **29.9 GiB at peak** (mean 30 402 MiB), i.e. ~2.1 GiB under the 32 GiB runner on the conservative path. Per-compound wall **229.5 s mean** (221.8–232.7 s, sd 4.4 s, ddof 1); warm-up 65.2 s / 3 035 MiB. MSA via `--use_msa_server`; first compound tagged MSAGEN vs cached were indistinguishable in wall time at this scale (all ~230 s). All 6 runs `rc=0` with populated affinity + confidence (real co-folds, not triangle-layer crashes). Evidence: `evidence/boltz_sanity_results.jsonl`, `evidence/boltz_sanity_measure.log`, `evidence/boltz_sanity_run_measure.py`. | A fit-insufficiency escalation for a single worst-case co-fold: none is justified (30.0 GiB < 32 GiB on the worst-case memory path). Does **not** rule out a *finish* finding for a full-corpus pass (that pass is gated behind this sanity case and not run in this POC). | 1 |
| 2 | Does the full-corpus Boltz-2 LBM feature pass pass the fit and finish tests on molab? (T23 decision — gated before any full-corpus pass starts) | Measured the two previously-unmeasured panel proteins on the live PAIR molab sandbox (RTX PRO 6000 Blackwell): warm-up + 2 co-folds each of ABCG2 (655 aa) and SLC15A1 (708 aa), same Boltz-2 2.2.1 batch-1 `--no_kernels` conservative path as experiment 1. Projected the full-corpus one-shot pass (2077 distinct molecules × the 3-panel, cache-once) from all three measured per-protein rates. `measured` co-fold cost + `derived` projection. | 1 trial | **FIT PASS, FINISH FAIL.** Measured mean per co-fold: ABCG2 **102.6 s / 15.3 GiB** peak, SLC15A1 **107.3 s / 16.5 GiB** peak (vs ABCB1 229.5 s / 29.9 GiB, experiment 1); MSAGEN vs MSACACHE indistinguishable in wall at this scale; all 5 runs `rc=0` with real affinity + confidence. Per-molecule panel = 229.5 + 102.6 + 107.3 = **439.4 s**. Full corpus = 2077 × 439.4 s = 912 633 s = **253.5 h ≈ 10.6 days serial**, **21× over the 12 h finish threshold**. Fit passes: max peak 29.9 GiB (ABCB1) < the 32 GiB molab policy VRAM; ABCG2/SLC15A1 well under. Cache-once shrink confirmed (2128 records dedup to 2077 distinct compounds; the ≤20 T25 trials then cost $0 GPU) — but the shrink does not rescue finish. Even 3-way concurrency on the physical 96 GiB card is ≈ 3.5 days (≈ 7× over). Evidence: `evidence/t23_results.jsonl`, `evidence/t23_measure.log`, `evidence/t23_sample_output_ABCG2_C0.json`, `evidence/t23_measure_run.py`, `evidence/t23_setup_env.sh`. | A molab full-corpus pass within the 12 h finish budget: ruled out by 21×. A fit-insufficiency path: ruled out (all three panel members fit under 32 GiB). | 2 |

## Insufficiency findings

Experiment 1 (the single-protein sanity co-fold) passed the fit test and measured no finish or
availability failure, so it recorded no finding. Experiment 2 (T23) projects the full-corpus
one-shot pass from the measured per-protein co-fold cost and **fails the finish test** against the
12 h threshold (253.5 h serial, 21× over) while passing the fit test (29.9 GiB < 32 GiB). The
finish-insufficiency finding for the `corpus_pass` leg is recorded below. Its only wired escalation
rung is Vertex AI, whose projected cost for this leg exceeds the $300 `SpendGuard` cap, so running
it is a board spend decision, not an automatic escalation; expected molab spend remains $0.

<!-- Written in the format of chipsim_transport.runners.insufficiency.append_finding. A leg
     escalates from molab to Vertex AI only with a row here, naming the measurement behind it.
     Cost is never a finding kind. Verified parseable by parse_findings(). -->

| leg | kind | measured_at | evidence |
|---|---|---|---|
| corpus_pass | finish | 2026-12-19T16:33:00 | Full-corpus one-shot LBM pass projected from measured per-protein co-fold wall on the live PAIR molab sandbox (ABCB1 229.5 s / ABCG2 102.6 s / SLC15A1 107.3 s = 439.4 s per molecule across the 3-panel) over 2077 distinct molecules = 912 633 s = 253.5 h serial, 21x over the 12 h finish threshold; fit passes (max peak 29.9 GiB < 32 GiB). Even 3-way concurrency on the physical 96 GiB card is ~3.5 days (7x over). Evidence: ledger experiment 2 and workstreams/chipsim-transport-poc/evidence/t23_results.jsonl + t23_measure.log. The next wired rung (Vertex) exceeds the $300 SpendGuard cap for this leg, so running it is a board spend decision; expected molab spend $0. |
