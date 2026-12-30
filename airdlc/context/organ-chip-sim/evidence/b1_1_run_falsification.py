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
``--mode full`` additionally builds the LBM arm from the local FeatureCache (the
                Boltz co-fold pass must already have populated it) and reports the
                paired delta.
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

    Returns (selected_ids:set, records_64:list, composition:dict). Raises on a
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
        "permeability_compounds": sum(
            1 for c in selected if TASK_PERMEABILITY in tasks_by_id[c]
        ),
        "efflux_compounds": sum(1 for c in selected if TASK_EFFLUX in tasks_by_id[c]),
        "shared_both_tasks": sum(1 for c in selected if len(tasks_by_id[c]) == 2),
        "anchor_records": len(records_64),
    }
    return selected_set, records_64, composition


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
    args = ap.parse_args()

    from chipsim_transport.corpus.ingest import load_corpus
    from chipsim_transport.corpus.scaffold import assign_scaffolds
    from chipsim_transport.eval.harness import (
        METRIC_ROC_AUC,
        METRIC_RMSE,
        METRIC_SPEARMAN,
        ArmUnavailableError,
        EvalHarness,
        SeedError,
    )
    from chipsim_transport.eval.nullbar import load_null_bar
    from chipsim_transport.env.config import EnvConfig
    from chipsim_transport.features.base import ARM_FALLBACK, ARM_LBM, FeatureBlock
    from chipsim_transport.features.fallback import FallbackArm

    frozen = json.loads(
        (args.evidence_dir / "b1_1_bounded_anchor.json").read_text(encoding="utf-8")
    )["bounded_anchor"]["anchor_digest_sha256"]

    records = assign_scaffolds(load_corpus(SOURCES, CORPUS_CACHE))
    selected_set, records_64, comp = select_bounded(records, frozen)

    # Pinned eval seeds come from the landed config, read unchanged.
    cfg = EnvConfig.build(module_root=MODULE_ROOT, fetch=lambda _acc: "M")
    seeds = list(cfg.anchor_seeds)

    harness = EvalHarness(load_null_bar(CONFIGS / "nullbar.yaml"))

    # Baseline (fixed RDKit) arm over the 64. CPU, deterministic, no spend.
    fallback_block = FallbackArm().featurize(records_64)

    # Treatment (LBM/Boltz) arm.
    if args.mode == "full":
        lbm_block = resilient_lbm_block(
            records_64, retries=args.lbm_retries, backoff_s=args.lbm_backoff_s
        )
    else:
        lbm_block = FeatureBlock.unavailable(
            ARM_LBM, "cpu-diagnostic mode: LBM arm not run (no Boltz co-fold pass)"
        )

    # Score each metric independently so a metric that is non-finite over the
    # small held-out fold is recorded as unavailable-for-that-metric rather than
    # sinking the whole run. This is the honest "the bounded anchor is too small
    # for metric X" finding, never a fabricated number.
    blocks = {ARM_FALLBACK: fallback_block, ARM_LBM: lbm_block}
    per_metric: dict[str, dict] = {}
    for metric in (METRIC_RMSE, METRIC_SPEARMAN, METRIC_ROC_AUC):
        entry: dict = {}
        for arm_name, block in blocks.items():
            if not block.available:
                entry[arm_name] = {"unavailable": block.reason}
                continue
            try:
                s = harness.score_arm(block, records_64, seeds=seeds, metric=metric)
                entry[arm_name] = {
                    "per_seed": [round(x, 6) for x in s.per_seed],
                    "mean": round(s.mean, 6),
                    "spread": round(s.spread, 6),
                }
            except (ArmUnavailableError, SeedError) as exc:
                entry[arm_name] = {"unavailable": f"{type(exc).__name__}: {exc}"}
        # Paired delta only when both arms produced a score for this metric.
        if "mean" in entry.get(ARM_LBM, {}) and "mean" in entry.get(ARM_FALLBACK, {}):
            from chipsim_transport.eval.harness import ArmScore

            lbm_s = ArmScore(ARM_LBM, metric, tuple(entry[ARM_LBM]["per_seed"]))
            fb_s = ArmScore(ARM_FALLBACK, metric, tuple(entry[ARM_FALLBACK]["per_seed"]))
            d = harness.delta(lbm_s, fb_s)
            entry["delta"] = {
                "value_lbm_minus_fallback": round(d.value, 6),
                "pooled_spread": round(d.spread, 6),
                "null_band_halfwidth": round(d.null_bar.threshold(d.spread), 6),
                "verdict": d.verdict,
            }
        per_metric[metric] = entry

    result = {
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
        "metrics": per_metric,
    }
    out = args.out or (args.evidence_dir / f"b1_1_falsification_{args.mode}.json")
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


def resilient_lbm_block(records_64, *, retries: int, backoff_s: float):
    """Build the LBM block, resuming past transient transport drops.

    The Phase A ``BoltzArm`` is driven UNCHANGED. ``featurize`` never raises for a
    runner problem -- it returns an UNAVAILABLE ``FeatureBlock`` whose ``reason``
    carries the classification. We re-issue the (sandbox-cached, so resumable)
    pass only while that reason is transient and retries remain; a terminal
    session signal or an exhausted budget is returned as the honest UNAVAILABLE it
    is. An arm that never folds is NEVER scored and NEVER recorded as a null.
    """
    block = build_lbm_block(records_64)
    attempt = 0
    while not block.available and attempt < retries:
        if not _unavailable_is_transient(block.reason or ""):
            print(
                f"LBM arm UNAVAILABLE (terminal, not retrying): {block.reason}",
                file=sys.stderr,
            )
            return block
        attempt += 1
        wait = backoff_s * attempt  # linear backoff; bounded by `retries`
        print(
            f"LBM arm transient drop (attempt {attempt}/{retries}); the sandbox "
            f"keeps every banked co-fold, re-issuing the resumable pass in {wait:.0f}s. "
            f"reason: {block.reason}",
            file=sys.stderr,
        )
        time.sleep(wait)
        block = build_lbm_block(records_64)
    if not block.available:
        print(
            f"LBM arm UNAVAILABLE after {attempt} resume attempt(s): {block.reason}",
            file=sys.stderr,
        )
    return block


def build_lbm_block(records_64):
    """Assemble the LBM FeatureBlock for the 64 via the unchanged Phase A arm.

    Wires ``BoltzArm`` exactly as the production pipeline does
    (``pipeline.build_arms``): the molab-first ``RunnerPolicy`` over the real
    ledger + ``SpendGuard``, the panel-fingerprinted ``FeatureCache``, and a
    ``MolabRunner``. The only spike-local knob is the molab execution timeout
    (``MOLAB_EXEC_TIMEOUT_S``), raised so a single N=64 co-fold pass can fit one
    session rather than tripping the 6 h default mid-pass; the per-compound
    cache keeps the pass resumable regardless. Nothing in the arm is modified --
    if the Boltz co-fold is incomplete or a runner is unusable, the arm returns
    an UNAVAILABLE block (features/lbm.py); a value is never imputed.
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
    exec_timeout_s = float(os.environ.get("MOLAB_EXEC_TIMEOUT_S", 11 * 60 * 60))
    molab = MolabRunner(exec_timeout_s=exec_timeout_s)
    policy = RunnerPolicy(ledger, SpendGuard(repo_root), molab=molab)
    arm = BoltzArm(policy, panel, cache)
    return arm.featurize(records_64)


if __name__ == "__main__":
    main()
