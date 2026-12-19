"""The two arms, the integrity flag and the per-compound cache (R2, R3, R8, §A3).

The hazard §A3 names is specific: with the GPU leg blocked, the obvious move is to have the
LBM arm return plausible-looking numbers. That is a coding agent writing biological numbers
into a reported scientific delta, and it is invisible — the shapes are right and the report
renders. So the tests below are written against the *fabricating* implementation, not the
missing one: an LBM arm with no usable runner must return `UNAVAILABLE` with a reason and an
empty matrix, and must not set `synthetic=True` either (a fabrication that marks itself is
still a fabrication, and marking it would route it to the §A3 refusal rather than to honesty).
"""

from __future__ import annotations

import dataclasses

import numpy as np
import pytest

import cs_helpers as H
from chipsim_transport.features.base import (
    ARM_FALLBACK,
    ARM_LBM,
    ArmStatus,
    FeatureBlock,
)
from chipsim_transport.features.cache import FeatureCache
from chipsim_transport.features.fallback import DESCRIPTORS, FallbackArm
from chipsim_transport.features.lbm import BoltzArm
from chipsim_transport.runners.base import RunnerState

# ── FeatureBlock ─────────────────────────────────────────────────────────────


def test_a3_an_unavailable_block_carries_a_reason_and_no_numbers() -> None:
    block = FeatureBlock.unavailable(ARM_LBM, "molab sandbox terminated (HTTP 410)")
    assert block.arm == ARM_LBM
    assert block.status == ArmStatus.UNAVAILABLE
    assert block.reason and "410" in block.reason
    assert np.asarray(block.matrix).size == 0
    assert block.compound_ids == ()
    assert block.synthetic is False


def test_a3_block_defaults_are_available_and_not_synthetic() -> None:
    block = H.block_for(H.permeability_records(H.BENZENE))
    assert block.status == ArmStatus.OK
    assert block.synthetic is False
    assert block.reason is None


def test_r3_block_shape_agrees_with_its_labels() -> None:
    records = H.permeability_records(H.BENZENE)
    block = H.block_for(records, n_features=4)
    assert np.asarray(block.matrix).shape == (len(records), len(block.feature_names))
    assert len(block.compound_ids) == len(records)


def test_r3_row_for_returns_the_row_of_that_compound() -> None:
    records = H.permeability_records(H.BENZENE)
    block = H.block_for(records, n_features=3)
    for i, rec in enumerate(records):
        assert np.allclose(np.asarray(block.row_for(rec.compound_id)), np.asarray(block.matrix)[i])


def test_a3_a_block_is_immutable() -> None:
    block = H.block_for(H.permeability_records(H.BENZENE))
    with pytest.raises(dataclasses.FrozenInstanceError):
        block.synthetic = False  # type: ignore[misc]


# ── Fallback arm (R3) ────────────────────────────────────────────────────────


def test_r3_the_fallback_arm_names_itself_and_its_descriptors() -> None:
    arm = FallbackArm()
    assert arm.name == ARM_FALLBACK
    assert len(DESCRIPTORS) >= 5, "a one-descriptor baseline is not an honest floor"
    assert len(set(DESCRIPTORS)) == len(DESCRIPTORS)


def test_r3_the_fallback_arm_featurizes_every_record_in_order() -> None:
    records = H.permeability_records()
    block = FallbackArm().featurize(records)
    assert block.arm == ARM_FALLBACK
    assert block.status == ArmStatus.OK
    assert block.compound_ids == tuple(r.compound_id for r in records)
    assert set(block.feature_names) == set(DESCRIPTORS)
    matrix = np.asarray(block.matrix, dtype=float)
    assert matrix.shape == (len(records), len(DESCRIPTORS))
    assert np.isfinite(matrix).all(), "a NaN descriptor silently becomes a model's missing value"


def test_r3_the_fallback_arm_is_deterministic() -> None:
    records = H.permeability_records(H.BENZENE)
    first = np.asarray(FallbackArm().featurize(records).matrix, dtype=float)
    second = np.asarray(FallbackArm().featurize(records).matrix, dtype=float)
    assert np.array_equal(first, second)


def test_r3_the_fallback_arm_distinguishes_different_molecules() -> None:
    """Descriptors that do not vary across a corpus are not features."""
    records = H.permeability_records()
    matrix = np.asarray(FallbackArm().featurize(records).matrix, dtype=float)
    assert len({tuple(row) for row in matrix}) == len(records)


def test_r3_the_fallback_arm_is_never_synthetic() -> None:
    block = FallbackArm().featurize(H.permeability_records(H.BENZENE))
    assert block.synthetic is False


def test_r3_the_fallback_arm_opens_no_socket(monkeypatch) -> None:
    """R3 acceptance 1: descriptors on CPU with no external spend. A descriptor arm that
    reached out to a web service would be both a cost and a dependency the baseline must
    not have."""
    import socket

    def refuse(*args, **kwargs):  # pragma: no cover - only runs if the arm dials out
        raise AssertionError("the fallback arm opened a socket")

    monkeypatch.setattr(socket, "socket", refuse)
    monkeypatch.setattr(socket, "create_connection", refuse)
    block = FallbackArm().featurize(H.permeability_records(H.BENZENE))
    assert block.status == ArmStatus.OK


# ── LBM arm (R2, §A3) ────────────────────────────────────────────────────────


@pytest.mark.parametrize(
    "state", [RunnerState.TERMINATED, RunnerState.DOWN, RunnerState.UNAUTHORISED]
)
def test_a3_the_lbm_arm_is_unavailable_rather_than_invented(tmp_path, state: RunnerState) -> None:
    records = H.permeability_records(H.BENZENE)
    policy = H.StubPolicy(runner=H.unusable_runner(state))
    arm = BoltzArm(policy, _panel(), FeatureCache(tmp_path / "cache"))

    block = arm.featurize(records)

    assert block.arm == ARM_LBM
    assert block.status == ArmStatus.UNAVAILABLE
    assert block.reason, "an unavailable arm must say why; the report prints the reason"
    assert np.asarray(block.matrix).size == 0
    assert block.synthetic is False


def test_a3_an_unusable_runner_is_never_asked_to_run(tmp_path) -> None:
    """Probing is free; running is not. An arm that runs first and asks later spends on a
    sandbox it already knows is terminated."""
    runner = H.unusable_runner(RunnerState.TERMINATED)
    policy = H.StubPolicy(runner=runner)
    BoltzArm(policy, _panel(), FeatureCache(tmp_path / "cache")).featurize(
        H.permeability_records(H.BENZENE)
    )
    assert runner.jobs == []


def test_r2_the_lbm_arm_names_itself(tmp_path) -> None:
    arm = BoltzArm(H.StubPolicy(runner=H.StubRunner()), _panel(), FeatureCache(tmp_path / "c"))
    assert arm.name == ARM_LBM


def _panel():
    """A `Panel` with no members: the panel is not what these tests are about, and §2 lets
    one be constructed directly."""
    from chipsim_transport.features.panel import Panel

    return Panel(members=())


# ── Feature cache (R8, M7) ───────────────────────────────────────────────────


def test_r8_the_cache_round_trips_a_row(tmp_path) -> None:
    cache = FeatureCache(tmp_path / "cache")
    row = np.asarray([1.5, -2.0, 3.25])
    cache.put("CCO", row)
    assert "CCO" in cache
    assert np.allclose(np.asarray(cache.get("CCO")), row)


def test_r8_a_miss_is_none_not_an_error(tmp_path) -> None:
    cache = FeatureCache(tmp_path / "cache")
    assert cache.get("CCO") is None
    assert "CCO" not in cache


def test_r8_the_cache_survives_a_new_process(tmp_path) -> None:
    """R8 acceptance 2: a resumed run must not re-issue a paid call for a cached compound.
    A cache that lives only in memory re-pays for the whole corpus on resume."""
    root = tmp_path / "cache"
    FeatureCache(root).put("CCO", np.asarray([1.0, 2.0]))
    assert "CCO" in FeatureCache(root)


def test_m7_the_cache_key_is_the_compound_and_never_the_fold(tmp_path) -> None:
    """ml-lens M7: a cache keyed on anything fold-shaped carries information across the
    split. The key is the compound, so the same compound in train and in held-out is one
    entry — and a different compound is never that entry."""
    cache = FeatureCache(tmp_path / "cache")
    cache.put("CCO", np.asarray([1.0, 2.0]))
    assert cache.get("CCO") is not None
    assert cache.get("CCCO") is None

    import inspect

    assert set(inspect.signature(FeatureCache.get).parameters) == {"self", "compound_id"}
    assert set(inspect.signature(FeatureCache.put).parameters) == {"self", "compound_id", "row"}
