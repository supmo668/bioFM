# A&D review record — organ-chip-sim (CONA-240)

Multi-agent review of `AND.md` + `PLAN.md` (the `/design` quality gate, adapted to the artifact),
run on branch `worktree-agent/cona-240-organ-chip-sim-design`. Roster: **reviewer-design**
(plan-validity + interface fidelity against the landed engine) and **reviewer-ml** (learning
validity, the `ml` lens — M6/M7/M8; M1–M5 N/A for supervised code). Both reviews are grounded in
`projects/chipsim-transport/chipsim_transport/` and quote file:line.

## Verdict

The design is sound and well-grounded; one **CRITICAL** defect was found and fixed at design time,
plus six lower findings, all resolved in the A&D/plan before hand-off.

## Findings and dispositions

| # | Sev | Finding | Disposition |
|---|---|---|---|
| 1 | CRITICAL (design) / HIGH (ml) | R2's within-ensemble uncertainty, as first specified (K members "differ only by seed" on the same fold), yields **identically-zero SD** — the inherited `GradientBoosting*` (defaults `subsample=1.0`/`max_features=None`), `Ridge`, `LogisticRegression` are deterministic in `random_state`. Both reviewers confirmed SD=0 empirically on sklearn 1.10.0. U1 would be a vacuous constant and P1.1's check would not catch it. | **Fixed.** D-2 refined to a **bagged** ensemble (bootstrap-resampled train fold + GBT `subsample<1.0`/random `max_features`; `TransportSurrogate.fit` gains those params — D-5 exception). §2.4/P1.1 seal **`log_papp_sd > 0`** on a non-degenerate fixture. Approval row 9 (corrects row 6). Risk K-3b. |
| 2 | MEDIUM (design) | `weave_project` was not plumbed: `@stage`→`init_tracing()` reads the project from `CHIPSIM_WANDB_PROJECT`/default `chipsim-transport-poc`, with no path from `EnvConfig`. Runs would trace to the predecessor's project. | **Fixed.** §2.3/§8: `configure()` sets `CHIPSIM_WANDB_PROJECT=config.weave_project` before any `@stage`; `obs/` stays unchanged; P2.5 seals the resolved target is `organ-chip-sim`. |
| 3 | MEDIUM (design) | The anchor-delta eval seed set was unspecified; `EnvConfig` carried only a scalar `seed`, leaving R5 exact-replay of the delta undefined. | **Fixed.** `EnvConfig.anchor_seeds` is a **pinned** list (≥5, M8); §2.3/§6 use it; R5 now reproduces the `anchor_delta` value/spread/verdict exactly. |
| 4 | MEDIUM (design) | P3.1 "verify a `Delta` with a verdict is attached" is **not reachable without a GPU** — a `Delta` needs both arms, and the LBM arm is `UNAVAILABLE` pre-Phase-5; a synthetic substitute is refused. | **Fixed.** P3.1's verify scoped to the no-GPU-reachable state (fallback `ArmScore` over ≥5 seeds, null bar hash-checked, M7 re-asserted, `anchor_delta=None` + LBM `UNAVAILABLE`); verdict logic unit-tested via `EvalHarness.delta()` on fabricated scores; the real two-arm delta stays P5.4. |
| 5 | LOW (design) | `canonical_id` raises `CorpusError`, not the `MalformedCompoundError` §2 promises. | **Fixed.** §2.1/§2.3: `reset` catches `CorpusError` and re-raises `MalformedCompoundError`, so the sealed suite asserts the env's own type. |
| 6 | LOW (design) | `molab.py` probe/docstring strings still name "Infisical /dev/molab", contradicting D-3's no-Infisical ruling. | **Fixed.** §2.5/§7 and P3.2 add scrubbing those operator-facing strings to the owner-renewal framing. |
| 7 | LOW (design) | P1.4 "`dt_s` stable for `sandbox.simulate`" is undefined at config load — the stability guard depends on the predicted `papp`, absent before `reset`. | **Fixed.** P1.4 asserts stability against a stated worst-case `papp`/geometry. |

## What both reviews confirmed sound (no change needed)

- **D-1** (new five-verb façade over the landed pipeline, not the aviary `LungMembraneEnv`) is the
  defensible call; the divergence from PVR A4 is surfaced honestly as **Q1** ("Blocks: build start").
- **Interface fidelity**: the reused engine types named in §2 (`SurrogatePrediction`+`papp_cm_s`,
  `FeatureBlock.synthetic`, `Scaler→FittedScaler` with no `fit`, `EvalHarness`/`MIN_SEEDS=5`,
  `Delta`/`ArmScore.spread` ddof=1, `RunnerState`/`RunnerHealth`, `@stage.stage_name`) match the code.
- **M6** (scaler fit train-only, enforced by type) and **M7** (held-out never trained on; scaffold
  disjointness asserted at split and re-asserted at score; selection val-only; cache keyed by
  compound) hold; the one spec gap (which fold `reset` fits on) was closed (§2.3: `split.train` only,
  fold status recorded).
- **M8** (≥5 seeds + spread for the U2 delta) holds and is untouched; the K (U1) vs eval-seed (U2)
  separation is correct and does not weaken M8.
- **R5 determinism**, **R7 fail-closed tracing**, **D-3 molab** consistency with approval row 3, and
  the build-order dependency edges are all confirmed against the code.

The headline for the blueprint review (Q1, Q2) is that the first Environment is realized as a new
façade over the landed engine, and R2's honest uncertainty required a bagged ensemble (not a
seed-only one) to be non-vacuous — both now specified and sealed.
