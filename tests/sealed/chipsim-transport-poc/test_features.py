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
    FeatureError,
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
    """A one-member `Panel`: the panel is not what these tests are about, but AM-4 makes an
    empty one a `PanelError`, so it can no longer stand in for "don't care"."""
    from chipsim_transport.provenance import cited
    from chipsim_transport.features.panel import Panel, PanelMember

    return Panel(
        members=(
            PanelMember(
                gene="ABCB1",
                accession="P08183",
                sequence="MKLVACDEFG",
                provenance=cited("UniProt P08183", "fixture sequence", H.RETRIEVED),
            ),
        )
    )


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


# ── Block lookups (AM-4 gap 9) ───────────────────────────────────────────────
#
# §2 now names the exception and defines `is_sourced` by its set rather than by its name. The
# failure a named exception prevents is the quiet one: `row_for` on a missing id returning an
# empty array, or a zero row, which then trains a model on a compound nobody has features for.


def test_r3_an_available_block_says_so() -> None:
    block = H.block_for(H.permeability_records(H.BENZENE))
    assert block.available is True
    assert FeatureBlock.unavailable(ARM_LBM, "no runner").available is False


def test_r3_row_for_an_unknown_compound_raises_feature_error() -> None:
    block = H.block_for(H.permeability_records(H.BENZENE))
    with pytest.raises(FeatureError):
        block.row_for("CCCCCCCCCCCCO")


def test_r3_row_for_on_an_unavailable_block_raises_feature_error() -> None:
    block = FeatureBlock.unavailable(ARM_LBM, "molab terminated (HTTP 410)")
    with pytest.raises(FeatureError):
        block.row_for("CCO")


def test_r3_subset_returns_the_rows_in_the_order_asked_for() -> None:
    """§2 is explicit that order follows the request, because a fold is a reordered subset of
    the corpus. A `subset` that returned block order would silently pair every row of a fold
    with another compound's label — a leak-shaped bug that no shape assertion catches."""
    records = H.permeability_records(H.BENZENE)
    block = H.block_for(records, n_features=3)
    ids = [records[3].compound_id, records[0].compound_id, records[7].compound_id]
    rows = np.asarray(block.subset(ids), dtype=float)
    assert rows.shape == (3, len(block.feature_names))
    for i, cid in enumerate(ids):
        assert np.allclose(rows[i], np.asarray(block.row_for(cid), dtype=float))


def test_r3_subset_of_a_repeated_id_repeats_the_row() -> None:
    """Not deduplication: `subset` builds a design matrix, and the caller asked for n rows."""
    records = H.permeability_records(H.BENZENE)
    block = H.block_for(records, n_features=3)
    cid = records[2].compound_id
    rows = np.asarray(block.subset([cid, cid]), dtype=float)
    assert rows.shape == (2, len(block.feature_names))
    assert np.allclose(rows[0], rows[1])


def test_r3_subset_with_an_unknown_id_raises_feature_error() -> None:
    records = H.permeability_records(H.BENZENE)
    block = H.block_for(records, n_features=3)
    with pytest.raises(FeatureError):
        block.subset([records[0].compound_id, "CCCCCCCCCCCCO"])


def test_r3_subset_on_an_unavailable_block_raises_feature_error() -> None:
    block = FeatureBlock.unavailable(ARM_LBM, "no runner")
    with pytest.raises(FeatureError):
        block.subset(["CCO"])


def test_r3_an_empty_subset_is_an_empty_matrix_not_an_error() -> None:
    """A fold can legitimately be empty; asking for nothing is not a missing compound."""
    block = H.block_for(H.permeability_records(H.BENZENE), n_features=3)
    rows = np.asarray(block.subset([]), dtype=float)
    assert rows.size == 0


# ── AM-5: one row per molecule, not one per record ───────────────────────────


def _duplicated_records():
    """The real shape AM-5 found: a molecule measured in both source sets arrives twice, once
    per task. It is one molecule, so it is one feature row."""
    smiles = H.BENZENE[:4]
    permeability = H.permeability_records(smiles)
    efflux = H.efflux_records(smiles[:2])
    return permeability + efflux


def test_r3_an_arm_emits_one_row_per_distinct_compound() -> None:
    records = _duplicated_records()
    distinct = []
    for rec in records:
        if rec.compound_id not in distinct:
            distinct.append(rec.compound_id)
    assert len(distinct) < len(records), "the fixture must contain a compound in both sets"

    block = FallbackArm().featurize(records)
    assert block.compound_ids == tuple(distinct), "first-seen order, one row per molecule"
    assert np.asarray(block.matrix, dtype=float).shape[0] == len(distinct)


def test_r3_a_compound_measured_twice_gets_one_lookup(tmp_path) -> None:
    """The cost half of AM-5: featurisation is a function of the molecule, so a duplicate
    must not be a second paid answer. Asserted on the block rather than on the arm's
    internals — a block with one row per molecule cannot have been built from two."""
    block = FallbackArm().featurize(_duplicated_records())
    assert len(set(block.compound_ids)) == len(block.compound_ids)
    for cid in block.compound_ids:
        assert np.asarray(block.row_for(cid), dtype=float).shape == (len(block.feature_names),)


# ── Panel (§2, AM-4) ─────────────────────────────────────────────────────────


def test_r2_an_empty_panel_cannot_be_constructed() -> None:
    """A panel with no members scores every compound against nothing, and the shapes agree."""
    from chipsim_transport.features.panel import Panel, PanelError

    with pytest.raises(PanelError):
        Panel(members=())


def test_r2_the_panel_names_its_genes_in_order() -> None:
    panel = _panel()
    assert panel.genes == tuple(m.gene for m in panel.members)


def test_r2_panel_feature_names_are_gene_qualified() -> None:
    """`f"{gene}.{name}"`, member-major. Unqualified per-member names collide the moment the
    panel holds two transporters, and the collision is silent."""
    panel = _panel()
    names = panel.feature_names(("affinity", "contacts"))
    assert names == tuple(f"{g}.{n}" for g in panel.genes for n in ("affinity", "contacts"))
    assert len(set(names)) == len(names)
