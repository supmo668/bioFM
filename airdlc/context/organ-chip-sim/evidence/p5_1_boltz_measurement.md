# P5.1 — the measured Boltz-2 co-fold loop (live molab, 2026-12-27)

**Leg:** `GpuLeg.SANITY_PROBE` (the 5-compound sanity case). **Runner:** `MolabRunner`
on the owner-supplied session `sb-6ae0944233986aa9.sb.molab.run` (probe `READY`, HTTP 200).
**Boltz-2:** 2.2.1 / torch 2.15.0+cu132, provisioned in `/marimo/cona306_lbm` (own venv,
py3.12, public weights — rr-5). **Actual GPU:** RTX PRO 6000 Blackwell (~96 GiB visible); the
runner's nominal contract is `MOLAB_VRAM_GB = 32.0`, against which the fit test below is read.

Driven through the **real** `MolabRunner._execute` → `_boltz_sandbox_driver` code path (T22),
not a bespoke script: one real Boltz-2 co-fold per (compound, panel member), four scalars
extracted from Boltz's own output JSON. No value is fabricated, imputed or defaulted; a failed
fold raises. Per-pair results are cached on the sandbox, **content-addressed** over
`sha256(model_version‖cid‖smiles‖sequence)` with `__<gene>` in the filename (a changed input or a
bumped model version re-keys and re-folds, never serving a stale scalar), which is how the resumed
pass re-paid for nothing. Each fold is a **single stochastic draw** from Boltz-2 (no seed pinned),
which the cache then freezes as the compound's feature value for the pass; a re-fold would differ,
so the per-compound scalars are single-draw, not variance-characterised.

## Boltz output schema parsed (the T22 feature contract)

Per panel member, in order: `affinity_pred` (`affinity_*.json:affinity_pred_value`),
`affinity_probability` (`affinity_*.json:affinity_probability_binary`),
`iptm` (`confidence_*.json:iptm`), `complex_plddt` (`confidence_*.json:complex_plddt`).
Row width = 4 × 3 panel members = 12. All 16 folds parsed all four scalars on the sandbox and the
driver accepted each as finite (a missing or non-finite scalar raises; none did).

**What the committed record supports.** The committed `p5_1_boltz_measurement.json` records, per
fold, `gene/ok/wall_s/peak_mib/ligand` — the timing and VRAM claims below are therefore
independently auditable from it; the extracted feature **values** live in the sandbox's per-pair
cache files (not committed), so the "four finite scalars parsed" claim is auditable from the code
path (`_extract` raises on a missing/non-finite scalar) and its hermetic tests, not from the
committed JSON. One representative committed row vector appears in the T22 implementation commit
(`0bfcdb15`): `[2.009, 0.284, 0.819, 0.790]`.

## Measured per-compound GPU time + peak VRAM

16 co-folds, **all successful** (5 sanity compounds × 3 panel members + a standalone
T22-test fold); the raw record holds 16 rows, every one `ok: true`, and no fold failed.
Raw record: [`p5_1_boltz_measurement.json`](p5_1_boltz_measurement.json).

| Panel member | UniProt | n folds | wall mean (s) | wall min/max (s) | peak VRAM (MiB / GiB) |
|---|---|---|---|---|---|
| ABCB1 (P-gp) | P08183 | 6 | 229.7 | 220.6 / 233.3 | 30573 / 29.9 |
| ABCG2 (BCRP) | Q9UNQ0 | 5 | 102.9 | 102.1 / 103.2 | 15747 / 15.4 |
| SLC15A1 (PepT1) | P46059 | 5 | 108.2 | 106.4 / 110.4 | 17005 / 16.6 |

**Per compound (sum of the three panel-member means): ≈ 440.8 s (7.3 min).
Peak VRAM per co-fold: 29.9 GiB**, set by the ABCB1 (1280 aa) complex at batch 1; the two
smaller transporters peak at ~15–17 GiB. VRAM is dominated by protein length, not the ligand.

MSA is generated once per protein sequence and cached by Boltz (`--cache`); the per-fold wall
time is dominated by the structure/affinity prediction of the complex, which is re-done per
ligand, so MSA caching does not shrink the per-compound cost. The per-pair feature cache (S3)
shrinks **re-runs** (trials) to zero GPU, not the one-shot corpus pass.

### The never-fabricate boundary (proven by the code path + hermetic tests)

No fold failed in the recorded run — 16/16 rows are `ok: true`. The guarantee that a real
failure is never silently replaced by a plausible-looking number is therefore established not
by an observed failure in this run but by the **code path and its hermetic tests**:

- the driver's `_extract` raises on a missing output scalar or an unrequested feature (it has no
  mapping for a feature it was not asked for, so a typo fails loudly rather than dropping a column);
- `_cofold` raises on a non-zero `boltz predict` exit, recording the failure to the pair's raw
  record (`ok: false`, return code, stderr tail) — never a number;
- `MolabRunner._execute` raises on a non-finite value, a malformed row or an empty result rather
  than passing it to the LBM arm.

These paths are covered by hermetic unit tests (`tests/test_runners.py`, the never-fabricate
boundary) that go red the moment a raise is replaced by a fabricated return — so the invariant is
enforced by construction, not by having happened to see it fire.

**Forward design for P5.3/P5.4 (a property of the code, not a measured result).** If any
per-compound fold does fail at corpus scale, `BoltzArm.featurize` returns an UNAVAILABLE block for
the whole corpus — it refuses to impute the gap — so a corpus pass needs either a per-compound
skip-and-record policy or those inputs pre-screened. A design point for the corpus pass, grounded
in what the code does.

## P5.2 — projection of the full-corpus pass (no GPU)

Corpus = union of TDC `Caco2_Wang` (906 distinct molecules) + `pgp_broccatelli` (1212), 41
shared ⇒ **2077 distinct compounds** (ingest.py M-1 counts; the local load could not be re-run —
see rr-4 blocker below — so the documented counts are used).

- **FIT (≤ 32 GiB @ batch 1): PASSES — inferred, not measured on 32 GiB hardware.** The
  29.9 GiB peak was measured on the RTX PRO 6000 Blackwell actually behind the session
  (~96 GiB visible), then read against the **nominal 32 GiB contract** (`MOLAB_VRAM_GB`); it was
  not measured on a 32 GiB card. On that reading it fits with ~2.1 GiB headroom (≈7 % of the
  32 GiB nominal). The largest panel member (ABCB1, 1280 aa) is the binding case. A 32 GiB card
  could fragment or reserve differently, so this is a fit *inference* against the nominal cap,
  not a fit *measurement*.
- **FINISH (≤ 12 h per molab session): FAILS for the full corpus.**
  2077 × 440.8 s ≈ **915,500 s ≈ 254.3 GPU-hours**. A 12 h session carries ≈ 98 compounds ⇒
  the full pass needs **≈ 22 consecutive 12 h sessions**.
- **Cache-once shrink (S3): confirmed empirically** — the resumed sanity job skipped every
  already-cached pair and re-issued GPU work only for the uncached ones. This makes P5.4's trials
  free, but does **not** shrink the one-shot corpus pass (one co-fold per compound regardless).

This is the **A&D K-2** outcome ("Boltz-2 per-compound cost makes the corpus pass infeasible on
32 GB … a measured fit/finish failure is a legitimate finding"): the pass *fits* but does not
*finish* within a single owner-supplied session. Per the ledger's escalation rule and approvals
row 3, a slow/large pass is **not** an availability finding and does **not** justify a billed
Vertex escalation; it is carried, if at all, by checkpoint-resume across many sessions.

## Blockers that stop P5.3/P5.4 here (measured)

1. **rr-4 — the frozen-anchor corpus is unreachable from this environment.** TDC fetches its data
   from Harvard Dataverse; every attempt (container PyTDC `requests`, container `urllib`, and the
   molab sandbox's own `urllib`) returns **HTTP 403 "Access Denied"** — an edge/WAF block of the
   cloud egress IPs. No cached `.tab` exists in the repo (`data/tdc/caco2_wang.tab` and
   `.cache/caco2_wang.tab` are both the 393-byte Access-Denied page). `TransportEnv.reset`/`score`
   and `_anchor_delta` all call `_load_corpus`, so the live two-arm sanity, the corpus pass and the
   scored trials cannot run locally until the corpus is provisioned another way (owner supplies the
   `.tab` files, or egress to Dataverse is opened).
2. **K-2 finish-infeasibility** (above) — independent of (1), the full-corpus pass does not fit a
   session budget.

The LBM arm itself is **proven functional on live GPU** (16 real co-folds, correct schema, and a
never-fabricate boundary enforced by the code path and its hermetic tests). What is blocked is the
*corpus-scale* pass and the two-arm delta, by (1) and (2).
