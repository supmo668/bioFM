"""B1.1 spike — check the batched off-sandbox banking + resume (CONA-309).

A GPU-free, network-free check of ``bank_lbm_block`` (the CTO's 2026-12-31 00:08
UTC directive): the unchanged Phase A ``BoltzArm`` is driven in small fixed
batches, each finished batch banked into the local panel-fingerprinted
``FeatureCache`` BEFORE the next starts, so a session that ends mid-pass loses
only the in-flight batch and a later session folds only what is missing.

Two scenarios, both hermetic (a stub runner, a temp cache):

1. **Session dies mid-pass.** A stub that folds two batches then answers
   ``HTTP 410 sandbox terminated`` -> the pass stops, the block is UNAVAILABLE
   (never a null), and exactly the already-folded compounds are banked on disk.
2. **Resume.** A fresh healthy stub over the SAME cache -> the banked compounds
   are cache hits (the runner is never asked for them), only the missing ones
   re-fold, and the pass completes with a fully available block.

Run from the chipsim-transport project root:
    uv run python ../../airdlc/context/organ-chip-sim/evidence/b1_1_check_banking.py

Prints ``CHECK PASS`` and exits 0 on success; raises (non-zero) on any failure.
This checks SPIKE harness code (evidence dir); it touches no sealed suite and no
package module.
"""

from __future__ import annotations

import importlib.util
import sys
import tempfile
from datetime import date
from pathlib import Path

import numpy as np

from chipsim_transport.corpus.ingest import TASK_PERMEABILITY, CompoundRecord
from chipsim_transport.features.cache import FeatureCache
from chipsim_transport.features.lbm import PER_MEMBER_FEATURES, BoltzArm
from chipsim_transport.features.panel import Panel, PanelMember
from chipsim_transport.provenance import cited
from chipsim_transport.runners.base import GpuJob, GpuResult, RunnerError, RunnerHealth, RunnerState
from chipsim_transport.runners.policy import RunnerPolicy
from chipsim_transport.runners.spend import SpendGuard

HERE = Path(__file__).resolve().parent


def _load_harness():
    spec = importlib.util.spec_from_file_location(
        "b1_1_run_falsification", HERE / "b1_1_run_falsification.py"
    )
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _panel() -> Panel:
    return Panel(
        members=(
            PanelMember(
                gene="ABCB1",
                accession="P08183",
                sequence="MKVLAAG",
                provenance=cited("UniProt P08183", quote="7 aa", retrieved=date(2026, 12, 31)),
            ),
        )
    )


def _records(ids: list[str]) -> list[CompoundRecord]:
    """One permeability record per synthetic compound id (no RDKit needed:
    bank_lbm_block only reads compound_id/smiles, the stub keys rows by id)."""
    return [
        CompoundRecord(
            compound_id=cid,
            smiles=cid,
            source_id=f"D{i}",
            source="Caco2_Wang",
            target=-6.0 - (i % 5) * 0.1,
            task=TASK_PERMEABILITY,
            provenance=cited("fixture", quote=f"id={cid!r}", retrieved=date(2026, 12, 31)),
        )
        for i, cid in enumerate(ids)
    ]


class StubRunner:
    """A molab-shaped stub: healthy, folds finite rows, optionally dies after
    ``die_after_batches`` run() calls with a terminal 410. Records every compound
    id it was asked to fold, so the resume can prove it re-folds only the rest."""

    def __init__(self, width: int, *, die_after_batches: int | None = None) -> None:
        self.name = "molab"
        self._width = width
        self._die_after = die_after_batches
        self._calls = 0
        self.folded: list[str] = []

    def probe(self) -> RunnerHealth:
        return RunnerHealth(state=RunnerState.READY, detail="stub ready")

    def run(self, job: GpuJob) -> GpuResult:
        if self._die_after is not None and self._calls >= self._die_after:
            raise RunnerError(
                "could not list marimo sessions at sb-stub.sb.molab.run: HTTP 410 "
                "sandbox terminated"
            )
        self._calls += 1
        rows = {}
        for i, cid in enumerate(job.compound_ids):
            self.folded.append(cid)
            # Deterministic finite row; the values are irrelevant to this check.
            rows[cid] = tuple(float((i + 1) * (k + 1)) for k in range(self._width))
        return GpuResult(leg=job.leg, rows=rows, seconds=1.0)


def _arm(cache_dir: Path, panel: Panel, runner, workdir: Path) -> BoltzArm:
    workdir.mkdir(parents=True, exist_ok=True)
    ledger = workdir / "ledger.md"
    ledger.write_text("# Ledger\n", encoding="utf-8")
    policy = RunnerPolicy(ledger, SpendGuard(workdir), molab=runner)
    return BoltzArm(policy, panel, FeatureCache(cache_dir, panel=panel))


def main() -> None:
    harness = _load_harness()
    panel = _panel()
    width = len(panel.feature_names(PER_MEMBER_FEATURES))

    ids = [f"CMPD-{i:02d}" for i in range(16)]
    selected_order = list(ids)  # the batched pass walks this order
    records = _records(ids)
    batch_size = 4
    n = len(ids)

    with tempfile.TemporaryDirectory() as td:
        work = Path(td)
        cache_dir = work / "lbm-features"

        # Scenario 1: die after two batches (8 compounds) with a terminal 410.
        dying = StubRunner(width, die_after_batches=2)
        arm1 = _arm(cache_dir, panel, dying, work / "a")
        block1, banked1 = harness.bank_lbm_block(
            records, selected_order, arm1, batch_size=batch_size, retries=0, backoff_s=0.0
        )
        assert not block1.available, "a dead-mid-pass arm must be UNAVAILABLE, never scored"
        assert "410" in (block1.reason or ""), f"terminal reason expected, got {block1.reason!r}"
        assert banked1 == 2 * batch_size, f"expected {2 * batch_size} banked, got {banked1}"
        # The partial is on disk: exactly the first 8 compounds are cache hits.
        on_disk = [cid for cid in ids if FeatureCache(cache_dir, panel=panel).get(cid) is not None]
        assert on_disk == ids[: 2 * batch_size], f"banked set drifted: {on_disk}"
        print(f"  scenario 1: session died mid-pass -> UNAVAILABLE, {banked1}/{n} banked (ok)")

        # Scenario 2: resume over the SAME cache with a healthy stub.
        healthy = StubRunner(width)
        arm2 = _arm(cache_dir, panel, healthy, work / "b")
        block2, banked2 = harness.bank_lbm_block(
            records, selected_order, arm2, batch_size=batch_size, retries=0, backoff_s=0.0
        )
        assert block2.available, f"resume must complete; got UNAVAILABLE: {block2.reason}"
        assert banked2 == n, f"expected all {n} banked after resume, got {banked2}"
        assert block2.matrix.shape == (n, width), f"unexpected block shape {block2.matrix.shape}"
        # The whole point: the resume re-folds ONLY the missing 8, not all 16.
        missing = ids[2 * batch_size :]
        assert sorted(healthy.folded) == sorted(missing), (
            f"resume folded {healthy.folded}, expected only the missing {missing}"
        )
        assert np.isfinite(block2.matrix).all(), "a banked feature row must be finite"
        print(
            f"  scenario 2: resume folded only the missing {len(healthy.folded)} -> "
            f"{banked2}/{n} banked, block available (ok)"
        )

    print("CHECK PASS: batched off-sandbox banking survives a session ending and resumes clean")


if __name__ == "__main__":
    sys.exit(main())
