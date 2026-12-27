<!-- hacp-render: delivery -->
# Delivery review — organ-chip-sim

<!-- review-pdf: delivery.pdf -->
> **PDF:** delivery.pdf (attached) · **Markdown source:** [delivery.md](https://github.com/supmo668/bioFM/blob/main/airdlc/context/organ-chip-sim/review/delivery.md)

## Ask

> Accept or reject the delivery of **organ-chip-sim Phase A** (the first runnable transport Environment); **3 criteria not met** (criteria 2, 6, 7).
> Criterion 2 is **not met**: a positive, null, or negative verdict would each have met it, but the delta is `UNAVAILABLE` — no verdict was produced, because the corpus pass is budget-infeasible (A&D §K-2 anticipated this as a legitimate recorded finding, F1). `UNAVAILABLE` is not an accepted null. Criteria 6 and 7 are Phase B/C, out of scope for this delivery by design.

## Bottleneck decision

<!-- hacp-lint allow bottleneck: the delivery's one decision is the principal's accept/reject; Q1/Q2 are already-decided assumed design decisions recorded at blueprint review, not the open decision here -->

> **Accept or reject.** Not met: **2** (the LBM-vs-baseline corpus-scale delta is `UNAVAILABLE` — a measured feasibility non-result, A&D §K-2 finding F1 + the rr-4 corpus data block), **6** and **7** (Phase B/C spikes, out of scope). The recommended call is **accept**: Phase A delivers the runnable environment, the honest arm measurement, the leakage-safe anchor, the $0 compute path and the developer surface. A real bounded delta, if wanted, is a separate motion (A&D amendment + corpus data), not this delivery.

## Try it

Backend/engine delivery — no hosted UI. Proof of work:

- **Developer surface, and the figures (P4.1):** the marimo notebook [`organ_chip_sim_env.py`](https://github.com/supmo668/bioFM/blob/main/projects/chipsim-transport/notebooks/organ_chip_sim_env.py) is the figure-bearing surface — it renders the environment's inputs, a matplotlib apical/basolateral transport-trajectory plot, the prediction with its within-ensemble uncertainty (U1), and the anchor-delta surface with the LBM arm shown honestly `UNAVAILABLE`. It runs from the repo (`uv run marimo edit`).
- **Report (P4.2):** [`report.py`](https://github.com/supmo668/bioFM/blob/main/projects/chipsim-transport/chipsim_transport/report.py) is a **Markdown prose report** (not a figure renderer by design): it emits the `TransportOutcome` with its within-ensemble uncertainty (U1) and the mandatory intestinal→lung limitation, and the null / `UNAVAILABLE` path reads as a method-validation contribution with no lung or clinical claim. By construction it refuses three things — a report on synthetic features, a report missing its limitation section, and a null dressed as a trend (covered by `tests/test_env_report.py`).
- **On "the report with its figures."** The acceptance asks for proof of work *runnable from the repo* — met: the notebook carries the figures and `report.py` emits the prose, both runnable above. There is **no pre-rendered *results* figure for criterion 2** (a LBM-vs-baseline delta distribution or verdict bar), because that delta is `UNAVAILABLE` — the corpus-scale result was never produced ([ledger F1](https://github.com/supmo668/bioFM/blob/main/airdlc/context/organ-chip-sim/ledger.md); see **Limits**). No such figure exists, and rendering one would fabricate a biological result the project forbids ("no number is fabricated").
- **Measurement ledger + evidence:** [`ledger.md`](https://github.com/supmo668/bioFM/blob/main/airdlc/context/organ-chip-sim/ledger.md) (experiments E1/E2, finding F1) and [`evidence/p5_1_boltz_measurement.md`](https://github.com/supmo668/bioFM/blob/main/airdlc/context/organ-chip-sim/evidence/p5_1_boltz_measurement.md).
- **Landed:** [PR #130](https://github.com/supmo668/bioFM/pull/130) (Phases 1–4) and [PR #134](https://github.com/supmo668/bioFM/pull/134) (Phase 5 P5.1/P5.2 + sealed-R6 re-gate); sealed suite 61/61 green.

## Structure visual

```mermaid
flowchart TD
  classDef existing fill:#f1f5f9,stroke:#94a3b8,color:#334155
  classDef new fill:#dcfce7,stroke:#16a34a,color:#14532d
  classDef decision fill:#e0f2fe,stroke:#0284c7,color:#0c4a6e
  before["Before: landed chipsim-transport surrogate pipeline"]:::existing --> after["After: five-verb transport Environment + within-ensemble U1; LBM arm UNAVAILABLE, an honest non-result"]:::new
  after --> call{accept or reject}:::decision
```

Switch this block to Preview to see the diagram.
*Legend:* grey **existing** · green **new** · blue **decision** · rhombus **choice**. Arrows mean "becomes, then goes to".
<!-- diagram-inspected: yes -->

## Success criteria and evidence

```mermaid
flowchart TD
  classDef df-decided fill:#dcfce7,stroke:#16a34a,color:#14532d
  classDef df-open fill:#fef3c7,stroke:#d97706,color:#78350f
  classDef df-recommended fill:#dbeafe,stroke:#2563eb,stroke-width:3px,color:#1e3a8a
  classDef df-blocked fill:#fee2e2,stroke:#dc2626,stroke-dasharray:5 3,color:#7f1d1d
  m["decided: criteria 1,3,4,5,8 met"]:::df-decided -->|leads to| q{"open: accept or reject the delivery"}:::df-open
  q ==>|recommended| r["recommended: accept"]:::df-recommended
  q -.->|proposed| b["blocked: bounded LBM delta"]:::df-blocked
  click m href "https://github.com/supmo668/bioFM/actions/runs/52083124310"
```

Switch this block to Preview to see the diagram.
*Legend:* green **decided** · amber **open** · blue, 3 px border **recommended** · red, dashed border **blocked** · rhombus **choice** · thick arrow **recommended path** · dashed arrow **needs or proposed**. Arrows mean "leads to".
<!-- diagram-inspected: yes -->

| # | Criterion | Requirements | Evidence | Status |
|---|---|---|---|---|
| 1 | **Phase A — a runnable environment exists.** The environment emits a transport outcome end-to-end through all five verbs on a held-out compound, with a finite prediction and a finite uncertainty | [R1](../PVR.md#r1-environment-computes-a-transport-outcome), [R2](../PVR.md#r2-honest-bounded-uncertainty-and-stated-tissue-gap) | [sealed suite 61/61](https://github.com/supmo668/bioFM/actions/runs/52083124310) | met |
| 2 | **Phase A — the biological-model arm is measured honestly.** The LBM-vs-baseline delta on the frozen anchor's scaffold split is reported with its uncertainty; a positive, null, or negative result is each an accepted, recorded outcome | [R3](../PVR.md#r3-lbm-vs-baseline-delta-on-the-frozen-anchor), [R4](../PVR.md#r4-frozen-never-trained-on-anchor) | [ledger F1](https://github.com/supmo668/bioFM/blob/main/airdlc/context/organ-chip-sim/ledger.md) | not met |
| 3 | **Phase A — the anchor stays honest.** The frozen held-out set is never trained on, and a leakage check proves it | [R4](../PVR.md#r4-frozen-never-trained-on-anchor), [R5](../PVR.md#r5-deterministic-replay) | [sealed suite 61/61](https://github.com/supmo668/bioFM/actions/runs/52083124310) | met |
| 4 | **Phase A — compute stays within the free-tier envelope.** The measured run executes on the molab-first path at $0 irreversible spend, Vertex reached only on a ledger-recorded insufficiency finding under the $300 cap, molab treated as a session token | [R6](../PVR.md#r6-molab-first-0-expected-compute-with-recorded-escalation-session-token-at-runtime) | [ledger E1/E2](https://github.com/supmo668/bioFM/blob/main/airdlc/context/organ-chip-sim/ledger.md) | met |
| 5 | **Phase A — no overclaim.** Uncertainty is within-ensemble only and the intestinal→lung gap is stated wherever a result is reported | [R2](../PVR.md#r2-honest-bounded-uncertainty-and-stated-tissue-gap), [R7](../PVR.md#r7-observability-and-checkpointed-runs) | [notebook](https://github.com/supmo668/bioFM/blob/main/projects/chipsim-transport/notebooks/organ_chip_sim_env.py) | met |
| 6 | **Phase B — the generator is feasibility-proven before it is built.** A spike shows (or falsifies) that a BLM-driven generator produces a runnable environment matching a held-out reference better than a fixed baseline; only on a passing spike does Phase B earn a build ticket | [R8](../PVR.md#r8-feed-forward-generator--feasibility-proven-before-build-phase-b-spike-gated), [R9](../PVR.md#r9-generator-reuses-the-phase-a-engines-and-anchor-phase-b) | none | not met |
| 7 | **Phase C — the self-improvement loop is feasibility-proven before it is built.** A spike shows (or falsifies) that the loop improves the held-out frozen-anchor metric across rounds without collapse under minimal anchoring; only on a passing spike does Phase C earn a build ticket | [R10](../PVR.md#r10-async-self-improvement-loop--feasibility-proven-before-build-phase-c-spike-gated), [R11](../PVR.md#r11-minimal-anchoring-is-enforced-in-the-loop-phase-c) | none | not met |
| 8 | **The developer surface shows the work.** Each phase's inputs, outputs, parameters and the anchor metric are inspectable on a local presentative surface as the phase emits numbers | [R12](../PVR.md#r12-the-developer-surface-shows-the-work) | [notebook](https://github.com/supmo668/bioFM/blob/main/projects/chipsim-transport/notebooks/organ_chip_sim_env.py) | met |

## Evidence

<!-- infographic: fallback no .ig figure authored; the measured Boltz-2 cost stands as a table -->
| Measured (P5.1 live molab, Boltz-2) | Value |
|---|---|
| Per-compound co-fold cost (3-member panel) | 440.8 s (7.3 min) |
| Peak VRAM (ABCB1, batch 1) | 29.9 GiB (< 32 GiB nominal) |
| Full-corpus projection (2077 compounds) | ≈ 254.3 GPU-h ≈ 22 × 12 h sessions |
| Planned cloud spend | $0 (0 / 20 trials, trip-wire 40) |

## Limits

- **The LBM-vs-baseline corpus-scale delta is `UNAVAILABLE` (criterion 2).** The corpus pass is budget-infeasible on molab (F1, A&D §K-2: 254 GPU-h) and the frozen-anchor TDC corpus is unreachable (rr-4: Harvard Dataverse returns HTTP 403 to the container and the molab sandbox alike). The environment runs fully on the RDKit fallback arm; no number is fabricated.
- **What ran, and what did not.** P5.1 (the live two-arm measurement, E1) and P5.2 (the full-corpus projection and the fit/finish decision, E2) ran on the live session. **P5.3** (the full-corpus Boltz-2 feature pass) and **P5.4** (≤20 scored trials and the verdict) **did not run** — both are blocked by finding F1 (the corpus pass is finish-infeasible at ≈254 GPU-h), so no scored corpus-scale verdict exists. 0 / 20 trials consumed ($0).
- **Intestinal→lung transfer gap.** The frozen anchor's source domain is intestinal, not lung; this limitation is stated wherever a result is reported.
- **Phase B and Phase C are not built** (criteria 6–7); each earns a build ticket only on a passing spike (separate tickets).
- The two design decisions behind Phase A — the five-verb façade (D-1) and the bagged K=5 ensemble (D-2) — were taken as assumed agent decisions at blueprint review and are recorded in the [approval log](../approvals.md); the build shipped on them.

<details><summary>How criterion 2 was measured, and the two paths from here</summary>

F1 measured per-compound cost on 16 real co-folds over the 5-compound sanity case × the 3-member panel (E1), then projected the full pass (E2): fit passes (29.9 GiB), finish fails (254 GPU-h). Cost/slowness is never an escalation trigger (approvals row 3), so no Vertex. rr-4 blocks even a bounded run from loading real anchor data. **Accept** ships Phase A with the honest non-result (the recommended call). **A real bounded delta** would require both an A&D amendment resizing the frozen anchor (governed) and the owner supplying the corpus data — a separate motion, not this delivery.

</details>

## Links

- [ledger](https://github.com/supmo668/bioFM/blob/main/airdlc/context/organ-chip-sim/ledger.md) · [PVR](../PVR.md) · [A&D](../AND.md) · [PR #130](https://github.com/supmo668/bioFM/pull/130) · [PR #134](https://github.com/supmo668/bioFM/pull/134)

## Open questions

- accept or reject the delivery · the recommended call is accept ([ledger F1](https://github.com/supmo668/bioFM/blob/main/airdlc/context/organ-chip-sim/ledger.md)) · Owner: matthew-mo · Blocks: Phase A acceptance
