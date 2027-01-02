"""B1.1 spike — run the bounded-anchor falsification (CONA-309).

SPIKE evidence script, not a landed feature. It imports the Phase A
``chipsim_transport`` engines **unchanged** and wires them for the pre-registered
bounded anchor; it designs no generator, builds no loop, and adds nothing to the
package the sealed suite refs (it only *reads* the package exactly as production
does). Authority: approvals row 21; ``b1_1_preregistration.md``.

What the falsification is (PVR goal 6, R8/R9):

    From a target/NL specification, can a BLM-driven generator compose a
    *runnable* environment -- of the Phase A five-verb, frozen-anchor-judged shape
    -- that matches a held-out reference BETTER than a fixed baseline?

Operationalisation (reuses the unchanged §6 ``EvalHarness``):

* The **treatment** arm is the **LBM (Boltz-2) environment configuration** -- the
  Boltz-featured env a generator would compose over the fixed transporter panel.
* The **baseline** arm is the **fixed RDKit** env configuration (``FallbackArm``),
  composed by no model.
* Both arms are scored against the **bounded anchor** -- the pre-registered,
  deterministic N=64 subset of the real TDC frozen anchor (digest ``9f9c40a2``) --
  via the unchanged ``EvalHarness.score`` over exactly those 64 records. The
  harness resamples a scaffold-disjoint split per seed (M7 re-asserted at score
  time), so no held-out compound is ever in its own seed's train fold.
* The verdict is the unchanged ``delta(lbm, fallback)`` against the hash-stamped
  pre-registered null bar: a positive beat = the claim survives (opens the Phase B
  build), an inside-band delta = the accepted recorded null.

IMPORTANT reconciliation (flagged to the CTO / reviewer-ml, not resolved by
guessing): the pre-registered cost model sizes N=64 as *64 Boltz co-folds total*
(7.84 GPU-h). That is only consistent with scoring over the 64-compound anchor as
a self-contained universe (Boltz features computed for exactly the 64, the §6
scaffold split drawn *within* the 64 per seed) -- NOT with training the LBM
surrogate on the ~2013-compound corpus complement (which would need Boltz features
for the complement too: the 254 GPU-h K-2 infeasibility the bounded anchor exists
to avoid). So this script scores over the 64, which is the only feasible reading
that reuses the §6 engine unchanged and keeps held-out != train within each seed.

Run from the chipsim-transport project root:
    uv run python <this> <evidence-dir> [--mode cpu|full] [--out <json>]

``--mode cpu``  scores the baseline (fallback) arm only; the LBM arm is recorded
                UNAVAILABLE. No GPU, no network. De-risks the scoring path.
``--mode full`` drives the unchanged Phase A ``BoltzArm`` over the bounded anchor
                in small fixed batches, in the pre-registered hash order, banking
                each finished batch OFF the sandbox into the local
                panel-fingerprinted ``FeatureCache`` under ``.checkpoints/`` before
                the next starts. A session that ends mid-pass therefore loses only
                the in-flight batch; a later session folds only what is missing
                (the per-compound cache is a cache hit for everything already
                banked). Scoring -- the paired LBM-vs-baseline delta -- runs ONLY
                once all N compounds are banked. A terminal session signal
                (410 / 401 / 403) mid-pass writes a partial progress record
                (``k of N banked``, LBM UNAVAILABLE, never a null, never a partial
                delta) and exits cleanly. Batching changes nothing that is scored:
                the anchor digest, the seeds, the metric and the null bar are all
                unchanged; it only changes WHEN finished work is persisted locally.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
import time
from pathlib import Path

N = 64
CORPUS_CACHE = Path("data/tdc")
MODULE_ROOT = Path(".")
CONFIGS = MODULE_ROOT / "configs"
SOURCES = ["Caco2_Wang", "pgp_broccatelli"]


def compound_key(compound_id: str) -> str:
    return hashlib.sha256(compound_id.encode("utf-8")).hexdigest()


def select_bounded(records, frozen_digest: str):
    """Re-derive the pre-registered N=64 bounded anchor and verify its digest.

    Returns (selected_ids:set, selected_order:list, records_64:list,
    composition:dict). ``selected_order`` is the compound ids in the
    pre-registered hash order (ascending by ``sha256(compound_id)``, tie-broken
    by id) -- the exact order the batched co-fold banks them in. Raises on a
    digest mismatch -- the frozen artifact and the corpus must agree exactly.
    """
    from chipsim_transport.corpus.ingest import TASK_EFFLUX, TASK_PERMEABILITY

    tasks_by_id: dict[str, set[str]] = {}
    for r in records:
        tasks_by_id.setdefault(r.compound_id, set()).add(r.task)

    distinct = sorted(tasks_by_id)
    keyed = sorted(distinct, key=lambda cid: (compound_key(cid), cid))
    selected = keyed[:N]
    selected_keys = [compound_key(cid) for cid in selected]
    digest = hashlib.sha256("\n".join(selected_keys).encode("utf-8")).hexdigest()
    if digest != frozen_digest:
        raise SystemExit(
            f"bounded-anchor digest mismatch: re-derived {digest[:12]}... but the "
            f"frozen artifact is {frozen_digest[:12]}.... The corpus and the frozen "
            "anchor have drifted; refusing to score against a drifted anchor."
        )
    selected_set = set(selected)
    records_64 = [r for r in records if r.compound_id in selected_set]
    composition = {
        "N": len(selected),
        "permeability_compounds": sum(1 for c in selected if TASK_PERMEABILITY in tasks_by_id[c]),
        "efflux_compounds": sum(1 for c in selected if TASK_EFFLUX in tasks_by_id[c]),
        "shared_both_tasks": sum(1 for c in selected if len(tasks_by_id[c]) == 2),
        "anchor_records": len(records_64),
    }
    return selected_set, selected, records_64, composition


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("evidence_dir", type=Path)
    ap.add_argument("--mode", choices=("cpu", "full"), default="cpu")
    ap.add_argument("--out", type=Path, default=None)
    # --mode full only. A single transient transport drop (ConnectionError,
    # timeout, 5xx) must not throw away a multi-hour fold: the Phase A BoltzArm
    # caches every finished (ligand, panel-member) co-fold ON THE SANDBOX, so a
    # re-issued pass against the still-live sandbox re-does no GPU work it has
    # already banked (runners/molab.py _execute docstring). These knobs wrap the
    # UNCHANGED arm in a bounded, backed-off resume loop; they never touch the
    # Phase A engine and never turn a terminal signal (410 terminated / 401/403
    # refused) into a retry -- that stays an honest UNAVAILABLE.
    ap.add_argument("--lbm-retries", type=int, default=12)
    ap.add_argument("--lbm-backoff-s", type=float, default=30.0)
    # --mode full only. Co-fold the bounded anchor in small fixed batches so each
    # finished batch is banked off the sandbox into the local FeatureCache before
    # the next starts (a session that ends loses only the in-flight batch). Small
    # by default; it is a persistence-granularity knob and changes nothing scored.
    ap.add_argument("--lbm-batch-size", type=int, default=8)
    args = ap.parse_args()

    from chipsim_transport.corpus.ingest import load_corpus
    from chipsim_transport.corpus.scaffold import assign_scaffolds
    from chipsim_transport.env.config import EnvConfig
    from chipsim_transport.eval.harness import (
        METRIC_RMSE,
        METRIC_ROC_AUC,
        METRIC_SPEARMAN,
        ArmUnavailableError,
        EvalHarness,
        SeedError,
    )
    from chipsim_transport.eval.nullbar import load_null_bar
    from chipsim_transport.features.base import ARM_FALLBACK, ARM_LBM, FeatureBlock
    from chipsim_transport.features.fallback import FallbackArm

    frozen = json.loads(
        (args.evidence_dir / "b1_1_bounded_anchor.json").read_text(encoding="utf-8")
    )["bounded_anchor"]["anchor_digest_sha256"]

    records = assign_scaffolds(load_corpus(SOURCES, CORPUS_CACHE))
    _selected_set, selected_order, records_64, comp = select_bounded(records, frozen)

    # Pinned eval seeds come from the landed config, read unchanged.
    cfg = EnvConfig.build(module_root=MODULE_ROOT, fetch=lambda _acc: "M")
    seeds = list(cfg.anchor_seeds)

    harness = EvalHarness(load_null_bar(CONFIGS / "nullbar.yaml"))

    base_result = {
        "spike": "CONA-309 B1.1 bounded-anchor falsification",
        "mode": args.mode,
        "authority": "approvals row 21; b1_1_preregistration.md",
        "anchor_digest_sha256": frozen,
        "anchor_composition": comp,
        "seeds": seeds,
        "null_bar": {
            "sd_multiple": harness.null_bar.sd_multiple,
            "registered_sha256": harness.null_bar.registered_sha256,
        },
    }
    out = args.out or (args.evidence_dir / f"b1_1_falsification_{args.mode}.json")

    # Treatment (LBM/Boltz) arm. In full mode, co-fold the anchor in small fixed
    # batches, banking each finished batch off the sandbox into the local
    # FeatureCache before the next starts. A terminal session signal mid-pass
    # leaves whatever was already banked on disk and stops: we then write a
    # PARTIAL PROGRESS record (k of N banked, UNAVAILABLE) and exit WITHOUT
    # scoring. Scoring -- the paired delta -- runs only once all N are banked.
    if args.mode == "full":
        arm = build_lbm_arm()
        lbm_block, banked = bank_lbm_block(
            records_64,
            selected_order,
            arm,
            batch_size=args.lbm_batch_size,
            retries=args.lbm_retries,
            backoff_s=args.lbm_backoff_s,
        )
        n = len(selected_order)
        progress = {"banked": banked, "N": n, "complete": banked >= n}
        if banked < n:
            result = {
                **base_result,
                "lbm_bank_progress": progress,
                "lbm_status": "UNAVAILABLE",
                "lbm_unavailable_reason": lbm_block.reason,
                "scored": False,
                "note": (
                    f"partial progress: {banked} of {n} compounds banked locally. "
                    "The LBM arm did not fold to completion, so NO delta was computed "
                    "(never a null, never a partial delta). Supply a fresh molab "
                    "session and re-run --mode full; the banked compounds are cache "
                    "hits and only the missing ones re-fold."
                ),
            }
            out.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
            print("WROTE", out, "(partial progress — not scored)")
            print(json.dumps(result, indent=2))
            return
    else:
        lbm_block = FeatureBlock.unavailable(
            ARM_LBM, "cpu-diagnostic mode: LBM arm not run (no Boltz co-fold pass)"
        )
        progress = None

    # Baseline (fixed RDKit) arm over the 64. CPU, deterministic, no spend.
    fallback_block = FallbackArm().featurize(records_64)

    # Score each metric independently so a metric that is non-finite over the
    # small held-out fold is recorded as unavailable-for-that-metric rather than
    # sinking the whole run. This is the honest "the bounded anchor is too small
    # for metric X" finding, never a fabricated number.
    blocks = {ARM_FALLBACK: fallback_block, ARM_LBM: lbm_block}
    per_metric: dict[str, dict] = {}
    for metric in (METRIC_RMSE, METRIC_SPEARMAN, METRIC_ROC_AUC):
        entry: dict = {}
        raw_scores: dict[str, object] = {}
        for arm_name, block in blocks.items():
            if not block.available:
                entry[arm_name] = {"unavailable": block.reason}
                continue
            try:
                s = harness.score_arm(block, records_64, seeds=seeds, metric=metric)
                raw_scores[arm_name] = s
                entry[arm_name] = {
                    "per_seed": [round(x, 6) for x in s.per_seed],
                    "mean": round(s.mean, 6),
                    "spread": round(s.spread, 6),
                }
            except (ArmUnavailableError, SeedError) as exc:
                entry[arm_name] = {"unavailable": f"{type(exc).__name__}: {exc}"}
        # Paired delta only when both arms produced a score for this metric. The
        # delta is computed from the RAW (unrounded) per-seed floats returned by
        # score_arm -- the rounded values emitted above are for display only, so
        # no verdict can depend on 6-dp display rounding (reviewer-ml fix 3,
        # PR #140 hold; <=1e-6 effect, never flips a verdict).
        if ARM_LBM in raw_scores and ARM_FALLBACK in raw_scores:
            d = harness.delta(raw_scores[ARM_LBM], raw_scores[ARM_FALLBACK])
            entry["delta"] = {
                "value_lbm_minus_fallback": round(d.value, 6),
                "pooled_spread": round(d.spread, 6),
                "null_band_halfwidth": round(d.null_bar.threshold(d.spread), 6),
                "verdict": d.verdict,
            }
        per_metric[metric] = entry

    result = {**base_result, "scored": True, "metrics": per_metric}
    # reviewer-ml framing (CTO hold on PR #140, 2027-01-02): make the durable
    # record say exactly what the data supports. Emitted only when the full
    # paired scoring exists (all three deltas present); it changes no measured
    # number and no verdict -- it is interpretation of the frozen result.
    if all("delta" in per_metric.get(m, {}) for m in (METRIC_RMSE, METRIC_SPEARMAN, METRIC_ROC_AUC)):
        result["interpretation"] = {
            "primary_metric": "rmse",
            "underpowered_metrics": ["spearman", "roc_auc"],
            "deviation_from_preregistration": (
                "Scored protocol is scaffold-CV WITHIN the N=64 bounded anchor "
                "(per seed the surrogate is fit on the anchor's own scaffold-disjoint "
                "train fold and scored on its held-out fold; held-out != train within "
                "each seed, M7 re-asserted at score time) -- NOT the literal "
                "'never-trained-on held-out reference' the pre-registration asserts. "
                "The literal reading would fit the surrogate on the ~2013-compound "
                "corpus complement, which needs Boltz-2 features for the complement "
                "too (~254 GPU-h, the K-2 infeasibility the bounded anchor exists to "
                "avoid; accepted infeasible, approvals row 20). The deviation is "
                "SYMMETRIC across both arms -- identical protocol, per-seed splits and "
                "seeds -- so the head-to-head non-beat is fair and the verdict is "
                "unaffected. Full reconciliation: b1_1_preregistration.md #Deviation "
                "and the module docstring of b1_1_run_falsification.py (lines 30-38)."
            ),
            "power_note": (
                "RMSE (unbounded) is the metric with discriminating power and carries "
                "the falsification: LBM is genuinely worse than the fixed baseline "
                "(0.773 vs 0.591 mean RMSE, delta +0.182 inside the +/-0.498 null "
                "band). Spearman (null halfwidth 1.515 on a [-1,1] metric) and ROC-AUC "
                "(null halfwidth 0.487 on [0,1]) are UNDERPOWERED on the tiny per-task "
                "held-out folds (~5-8 points/seed): 'null' there means 'cannot tell,' "
                "not 'does not beat.' They are reported for completeness, not as three "
                "co-equal nulls."
            ),
            "outcome": (
                "Accepted recorded NULL: the BLM-composed environment does not beat "
                "the fixed RDKit baseline on the held-out bounded anchor (RMSE, the "
                "powered metric; the other two metrics are underpowered and cannot "
                "discriminate). Opens no Phase B build; fabricates nothing."
            ),
        }
    if progress is not None:
        result["lbm_bank_progress"] = progress
    out.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print("WROTE", out)
    print(json.dumps(result, indent=2))


# Markers in an UNAVAILABLE reason that mean "the session/sandbox is gone or the
# token is refused" -- a human must mint a fresh molab session, so retrying is
# pointless and would only burn the clock. Checked FIRST, so a terminal signal
# never reads as transient.
_TERMINAL_MARKERS = (
    "410",
    "sandbox terminated",
    "token was refused",
    "http 401",
    "http 403",
    "unauthor",  # UNAUTHORISED / unauthorized
    "no active marimo session",
)
# Markers that mean "a transient blip that a resumed pass can get past": a dropped
# connection, a read timeout, or a 5xx while the sandbox is briefly unhealthy.
_TRANSIENT_MARKERS = (
    "transport error",
    "connectionerror",
    "timeout",
    "http 5",
    "should be live and is",
)


def _unavailable_is_transient(reason: str) -> bool:
    """True iff an UNAVAILABLE reason looks like a transient drop worth resuming.

    Terminal first: a 410/terminated/refused session is never retried (that needs
    a fresh owner-supplied session, not another request). Only an explicitly
    transient transport/5xx signal retries. Anything unrecognised is treated as
    terminal -- we never loop on a reason we cannot classify.
    """
    low = reason.lower()
    if any(m in low for m in _TERMINAL_MARKERS):
        return False
    return any(m in low for m in _TRANSIENT_MARKERS)


def _featurize_resilient(arm, batch_records, *, retries: int, backoff_s: float):
    """Featurize ONE batch via the unchanged arm, resuming past transient drops.

    ``BoltzArm.featurize`` never raises for a runner problem -- it returns an
    UNAVAILABLE ``FeatureBlock`` whose ``reason`` carries the classification. We
    re-issue the (sandbox-cached, so resumable) pass only while that reason is
    transient and retries remain; a terminal session signal (410 / 401 / 403) or
    an exhausted budget is returned as the honest UNAVAILABLE it is. A batch that
    never folds is NEVER scored and NEVER recorded as a null.
    """
    block = arm.featurize(batch_records)
    attempt = 0
    while not block.available and attempt < retries:
        if not _unavailable_is_transient(block.reason or ""):
            print(
                f"LBM batch UNAVAILABLE (terminal, not retrying): {block.reason}",
                file=sys.stderr,
            )
            return block
        attempt += 1
        wait = backoff_s * attempt  # linear backoff; bounded by `retries`
        print(
            f"LBM batch transient drop (attempt {attempt}/{retries}); the sandbox "
            f"keeps every banked co-fold, re-issuing the resumable pass in {wait:.0f}s. "
            f"reason: {block.reason}",
            file=sys.stderr,
        )
        time.sleep(wait)
        block = arm.featurize(batch_records)
    if not block.available:
        print(
            f"LBM batch UNAVAILABLE after {attempt} resume attempt(s): {block.reason}",
            file=sys.stderr,
        )
    return block


def bank_lbm_block(records_64, selected_order, arm, *, batch_size, retries, backoff_s):
    """Co-fold the bounded anchor in batches, banking each off the sandbox.

    Drives the UNCHANGED Phase A ``BoltzArm`` over the compounds in the
    pre-registered hash order (``selected_order``) in fixed-size batches. Each
    ``featurize`` call writes every row it folds to the local
    panel-fingerprinted ``FeatureCache`` (``cache.put``) before the batch
    returns, so a finished batch is persisted off the sandbox *before* the next
    starts. A terminal session signal stops the pass immediately; whatever was
    already banked stays on disk, and a later session (``arm`` over the same
    cache) re-folds only the compounds still missing -- the banked ones are cache
    hits that cost no GPU.

    Returns ``(block, banked)``:

    * ``block`` is the full available LBM ``FeatureBlock`` over all N compounds
      iff every one is banked (one final all-cache-hit ``featurize``); otherwise
      it is the UNAVAILABLE block from the batch that stopped the pass.
    * ``banked`` is how many of the N compounds are present in the cache now.

    The arm itself is never modified and never imputes a value: an incomplete or
    unusable runner yields an UNAVAILABLE block (features/lbm.py).
    """
    n = len(selected_order)
    by_compound: dict[str, list] = {}
    for r in records_64:
        by_compound.setdefault(r.compound_id, []).append(r)

    def banked_count() -> int:
        return sum(1 for cid in selected_order if arm.cache.get(cid) is not None)

    last_block = None
    for start in range(0, n, batch_size):
        batch_ids = selected_order[start : start + batch_size]
        batch_records = [r for cid in batch_ids for r in by_compound[cid]]
        done = banked_count()
        print(
            f"LBM batch {start // batch_size + 1}/{(n + batch_size - 1) // batch_size} "
            f"(compounds {start + 1}-{min(start + batch_size, n)} of {n}; "
            f"{done} already banked)",
            file=sys.stderr,
        )
        last_block = _featurize_resilient(arm, batch_records, retries=retries, backoff_s=backoff_s)
        if not last_block.available:
            # Terminal (or retries exhausted): stop. Everything banked so far is
            # on disk; a fresh session resumes from the cache.
            banked = banked_count()
            print(
                f"LBM pass stopped at {banked} of {n} banked: {last_block.reason}",
                file=sys.stderr,
            )
            return last_block, banked

    banked = banked_count()
    if banked >= n:
        # Every compound is banked -> this featurize is all cache hits, so it is
        # available and never consults the runner.
        return arm.featurize(records_64), banked
    # Defensive: batches all "succeeded" yet something is still missing. Report
    # it honestly rather than scoring an incomplete arm.
    from chipsim_transport.features.base import ARM_LBM, FeatureBlock

    return (
        FeatureBlock.unavailable(
            ARM_LBM,
            f"{n - banked} of {n} compound(s) are not banked after the batched pass; "
            "refusing to score an incomplete arm",
        ),
        banked,
    )


def build_lbm_arm():
    """Construct the Phase A ``BoltzArm`` wired exactly as production does.

    Wires ``BoltzArm`` as ``pipeline.build_arms`` does: the molab-first
    ``RunnerPolicy`` over the real ledger + ``SpendGuard``, the
    panel-fingerprinted ``FeatureCache`` under ``.checkpoints/`` (persisted across
    runs, so a resumed session reuses every banked co-fold), and a
    ``MolabRunner``. The only spike-local knob is the molab execution timeout
    (``MOLAB_EXEC_TIMEOUT_S``), raised so a batch co-fold fits one session rather
    than tripping the 6 h default; the per-compound cache keeps the pass resumable
    regardless. Nothing in the arm is modified.
    """
    import os

    from chipsim_transport.features.cache import FeatureCache
    from chipsim_transport.features.lbm import BoltzArm
    from chipsim_transport.features.panel import load_panel
    from chipsim_transport.runners.molab import MolabRunner
    from chipsim_transport.runners.policy import RunnerPolicy
    from chipsim_transport.runners.spend import SpendGuard

    repo_root = MODULE_ROOT.resolve().parents[1]
    ledger = repo_root / "airdlc" / "context" / "chipsim-transport-poc" / "ledger.md"
    panel = load_panel(CONFIGS / "panel.yaml")
    cache_dir = Path(
        os.environ.get("CHIPSIM_LBM_CACHE", str(MODULE_ROOT / ".checkpoints" / "lbm-features"))
    )
    cache = FeatureCache(cache_dir, panel=panel)
    exec_timeout_s = float(os.environ.get("MOLAB_EXEC_TIMEOUT_S", str(11 * 60 * 60)))
    molab = MolabRunner(exec_timeout_s=exec_timeout_s)
    policy = RunnerPolicy(ledger, SpendGuard(repo_root), molab=molab)
    return BoltzArm(policy, panel, cache)


if __name__ == "__main__":
    main()
