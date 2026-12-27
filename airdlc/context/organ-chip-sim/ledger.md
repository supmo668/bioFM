# Experiment ledger — organ-chip-sim (first environment)

Unit of cost: trials. Budget 20, trip-wire 40 (to be approved at the PVR gate). The money
ceiling is the $300 Vertex escalation cap; expected irreversible cloud spend on the planned
molab-first path is $0. A row is added when an experiment finishes. Passing the trip-wire
stops the work for a fresh §1–§3 diagnosis before any further experiment.

This ledger is also the record of record for insufficiency findings: no GPU leg moves off
molab without a row naming the leg, the test it failed (fit >32 GiB @ batch 1 / finish >12 h
or a session limit checkpoint-resume cannot carry / availability), and the measurement. Cost
alone is never a reason to escalate.

## Experiments

| # | hypothesis | change | cost | result | rules out | running cost |
|---|---|---|---|---|---|---|
| E1 | The Boltz-2 LBM co-fold loop runs on the live 32 GB molab session and yields real per-compound GPU time + VRAM (P5.1, R6 item 1). | Drove `MolabRunner._execute`/`_boltz_sandbox_driver` (T22) on `sb-6ae0944233986aa9` for the 5-compound sanity case × the 3-member panel (ABCB1/ABCG2/SLC15A1), 16 real co-folds. | 0 trials ($0) | **Measured.** Per compound ≈ 440.8 s (7.3 min) over 3 panel folds (ABCB1 229.7 s, ABCG2 102.9 s, SLC15A1 108.2 s); peak VRAM 29.9 GiB (ABCB1, batch 1). 4-scalar schema parsed per member. All 16 folds succeeded (every raw row `ok: true`); the never-fabricate boundary is enforced by the driver/`_execute` raise-on-failure paths and their hermetic tests, not by an observed failure. Evidence: `evidence/p5_1_boltz_measurement.{md,json}`. | Rules out "the LBM arm cannot run on molab" and "per-compound cost is unknown". Confirms the arm is functional on live GPU. | 0 / 20 (trip-wire 40) |
| E2 | The full-corpus Boltz-2 pass fits and finishes inside one owner-supplied 32 GB / 12 h molab session (P5.2, R6 item 2). | Projected the full pass from E1's per-compound figure over the 2077-distinct-compound frozen anchor (Caco2_Wang 906 + pgp_broccatelli 1212 − 41 shared, ingest M-1); confirmed the S3 cache-once shrink empirically (resume skipped every cached pair). | 0 trials ($0) | **FIT passes, FINISH fails (finding F1).** Peak 29.9 GiB < 32 GiB (≈2.1 GiB headroom). Full pass 2077 × 440.8 s ≈ 254.3 GPU-h ≈ 22 consecutive 12 h sessions. Cache-once makes P5.4 trials free but does not shrink the one-shot pass. | Rules out "the full corpus pass finishes in one molab session". | 0 / 20 (trip-wire 40) |

## Insufficiency findings

### F1 — corpus-pass finish infeasible on molab (leg `CORPUS_PASS`), 2026-12-27

- **Leg:** `GpuLeg.CORPUS_PASS` (the full-corpus Boltz-2 LBM feature pass, P5.3).
- **Test it failed:** **finish ≤ 12 h per session.** Measured per-compound cost 440.8 s (E1) ×
  2077 distinct anchor compounds ≈ 254.3 GPU-hours ≈ 22 consecutive 12 h molab sessions.
- **Test it passed (inferred, not measured on 32 GiB):** **fit ≤ 32 GiB @ batch 1** — peak
  29.9 GiB (ABCB1, 1280 aa) measured on the RTX PRO 6000 (~96 GiB visible) and read against the
  32 GiB nominal contract, ~2.1 GiB headroom (≈7 % of nominal). So this is a *finish*, not a
  *fit*, failure; the fit side is an inference against the nominal cap, not a measurement on a
  32 GiB card.
- **Not an escalation trigger.** Per the ledger rule and approvals row 3: cost/slowness is never a
  reason to escalate, and a long pass is not a runner-**availability** finding (the session probes
  `READY`). The pass is checkpoint-resumable (S3), so if it is to be carried it is carried across
  many sessions, never by a billed Vertex escalation. Recorded as a legitimate A&D **K-2** finding.
- **Second, independent blocker (not a GPU finding): rr-4 corpus unreachable.** The frozen-anchor
  TDC data is served from Harvard Dataverse, which returns **HTTP 403 "Access Denied"** to the
  container (PyTDC + urllib) and to the molab sandbox alike (cloud-egress WAF block); no cached
  `.tab` exists in the repo. `TransportEnv.reset`/`score`/`_anchor_delta` cannot load the corpus
  here, so the live two-arm sanity, the corpus pass (P5.3) and the scored trials (P5.4) are blocked
  on corpus provisioning regardless of GPU budget. This is a data-availability blocker for the
  **owner/CTO** (supply the `.tab` files, or open egress to Dataverse), not a Vertex escalation.
- **Consequence for P5.4:** the LBM-vs-baseline delta cannot be produced at corpus scale on molab
  in budget. Whether to report that as an honest corpus-scale non-result (R6/A&D K-2, publishable)
  or to run a pre-registered **bounded** anchor sized to the session budget (a change to the frozen
  anchor, requiring A&D sign-off) is a design decision escalated to the CTO.
