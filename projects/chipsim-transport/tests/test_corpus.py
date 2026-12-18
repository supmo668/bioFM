"""T3/T4/T5 — ingest, unit tripwire, scaffold split."""

from __future__ import annotations

import os
from pathlib import Path

import pytest

from chipsim_transport.corpus.ingest import (
    SOURCES,
    TASK_EFFLUX,
    TASK_PERMEABILITY,
    CorpusError,
    load_corpus,
)
from chipsim_transport.corpus.scaffold import ScaffoldError, assign_scaffolds, scaffold_for_smiles
from chipsim_transport.corpus.split import (
    LeakageError,
    Split,
    SplitError,
    group_by_scaffold,
    scaffold_split,
)
from chipsim_transport.corpus.units import (
    UnitError,
    assert_binary_labels,
    assert_corpus_units,
    assert_log_papp_units,
)
from tests.conftest import make_record

needs_network = pytest.mark.skipif(
    os.environ.get("CHIPSIM_SKIP_NETWORK") == "1",
    reason="network-dependent TDC download disabled",
)


# ---------------------------------------------------------------- T4 units


def test_log_papp_band_accepts_the_measured_range() -> None:
    # The real measured span, A&D M-1.
    assert_log_papp_units([-7.76, -6.0, -3.51])


def test_linear_column_is_caught() -> None:
    # This is the defect the tripwire exists for: linear Papp ~1e-6 is positive.
    with pytest.raises(UnitError, match="LINEAR"):
        assert_log_papp_units([1.7e-6, 5.2e-6, 9.1e-7])


def test_out_of_band_span_is_caught() -> None:
    with pytest.raises(UnitError, match="outside the plausible"):
        assert_log_papp_units([-22.0, -6.0])


def test_empty_target_set_is_an_error_not_a_pass() -> None:
    with pytest.raises(UnitError):
        assert_log_papp_units([])


def test_binary_labels_accept_zero_one() -> None:
    assert_binary_labels([0.0, 1.0, 1.0, 0.0])


def test_non_binary_labels_are_caught() -> None:
    with pytest.raises(UnitError, match="not binary"):
        assert_binary_labels([0.0, 0.5, 1.0])


def test_single_class_labels_are_caught() -> None:
    # ROC-AUC is undefined on one class; better to say so than to emit nan.
    with pytest.raises(UnitError, match="one class"):
        assert_binary_labels([1.0, 1.0, 1.0])


def test_corpus_units_dispatches_per_task(permeability_records, efflux_records) -> None:
    assert_corpus_units([*permeability_records, *efflux_records])


# ------------------------------------------------------------- T5 scaffold


def test_scaffold_is_stable_for_the_same_molecule() -> None:
    assert scaffold_for_smiles("c1ccccc1C(=O)O") == scaffold_for_smiles("OC(=O)c1ccccc1")


def test_acyclic_molecule_gets_its_own_class_not_an_empty_string() -> None:
    # Grouping acyclics together is right; silently merging them with a parse
    # failure is not.
    assert scaffold_for_smiles("CCO") == "<acyclic>"


def test_unparsable_smiles_raises_rather_than_skipping() -> None:
    with pytest.raises(ScaffoldError, match="could not parse"):
        scaffold_for_smiles("this-is-not-a-molecule(((")


def test_assign_scaffolds_fills_every_record(permeability_records) -> None:
    assigned = assign_scaffolds(permeability_records)
    assert all(r.scaffold for r in assigned)
    assert len(assigned) == len(permeability_records)


# ---------------------------------------------------------------- T5 split


def test_split_is_scaffold_disjoint(permeability_records) -> None:
    records = assign_scaffolds(permeability_records)
    split = scaffold_split(records, held_out_frac=0.3, val_frac=0.2, seed=0)
    split.assert_scaffold_disjoint(records)
    assert split.sizes["train"] > 0


def test_split_is_deterministic_given_a_seed(permeability_records) -> None:
    records = assign_scaffolds(permeability_records)
    a = scaffold_split(records, held_out_frac=0.3, val_frac=0.2, seed=7)
    b = scaffold_split(records, held_out_frac=0.3, val_frac=0.2, seed=7)
    assert a == b


def test_split_covers_every_compound_exactly_once(permeability_records) -> None:
    records = assign_scaffolds(permeability_records)
    split = scaffold_split(records, held_out_frac=0.3, val_frac=0.2, seed=1)
    allocated = [*split.train, *split.val, *split.held_out]
    assert sorted(allocated) == sorted(r.compound_id for r in records)
    assert len(allocated) == len(set(allocated))


def test_split_spans_the_union_of_sources(permeability_records, efflux_records) -> None:
    # The union split is what stops a shared scaffold landing in train for one
    # task and held-out for the other.
    records = assign_scaffolds([*permeability_records, *efflux_records])
    split = scaffold_split(records, held_out_frac=0.3, val_frac=0.2, seed=3)
    split.assert_scaffold_disjoint(records)
    tasks_held = {r.task for r in records if r.compound_id in set(split.held_out)}
    assert tasks_held <= {TASK_PERMEABILITY, TASK_EFFLUX}


def test_group_by_scaffold_deduplicates_ids(permeability_records) -> None:
    # One molecule can carry several records (a replicate, or one permeability
    # and one efflux record). The unit of allocation is the identity, not the row.
    records = assign_scaffolds(permeability_records)
    doubled = [*records, *records]
    groups = group_by_scaffold(doubled)
    allocated = [cid for ids in groups.values() for cid in ids]
    assert len(allocated) == len(set(allocated))
    assert set(allocated) == {r.compound_id for r in records}


def test_duplicate_id_across_folds_is_refused() -> None:
    with pytest.raises(LeakageError, match="more than one fold"):
        Split(train=("a", "b"), val=(), held_out=("a",))


def test_scaffold_spanning_two_folds_is_refused() -> None:
    # Two different compounds sharing one scaffold, placed on opposite sides.
    a = make_record("a", "c1ccccc1C(=O)O")
    b = make_record("b", "c1ccccc1C(=O)N")
    records = assign_scaffolds([a, b])
    assert records[0].scaffold == records[1].scaffold, "fixture must share a scaffold"
    split = Split(train=("a",), val=(), held_out=("b",))
    with pytest.raises(LeakageError, match="span"):
        split.assert_scaffold_disjoint(records)


def test_split_refuses_unassigned_scaffolds(permeability_records) -> None:
    with pytest.raises(SplitError, match="no scaffold"):
        scaffold_split(permeability_records)


def test_split_refuses_impossible_fractions(permeability_records) -> None:
    records = assign_scaffolds(permeability_records)
    with pytest.raises(SplitError, match="invalid fractions"):
        scaffold_split(records, held_out_frac=0.8, val_frac=0.5)


def test_split_refuses_empty_corpus() -> None:
    with pytest.raises(SplitError, match="empty corpus"):
        scaffold_split([])


def test_score_time_recheck_catches_corpus_drift(permeability_records) -> None:
    records = assign_scaffolds(permeability_records)
    split = scaffold_split(records, held_out_frac=0.3, val_frac=0.2, seed=0)
    # A record disappears between split time and score time.
    with pytest.raises(LeakageError, match="drifted"):
        split.assert_scaffold_disjoint(records[:2])


# ------------------------------------------------------- T3 ingest (offline)


def test_unknown_source_is_refused(tmp_path: Path) -> None:
    with pytest.raises(CorpusError, match="unknown source"):
        load_corpus(["ChEMBL_everything"], tmp_path)


def test_authorised_sources_are_exactly_the_two_the_pvr_names() -> None:
    assert set(SOURCES) == {"Caco2_Wang", "pgp_broccatelli"}


# -------------------------------------------------- T3 ingest (real data)


@needs_network
def test_real_corpus_loads_with_provenance_and_untransformed_targets(tmp_path: Path) -> None:
    records = load_corpus(["Caco2_Wang", "pgp_broccatelli"], tmp_path)

    perm = [r for r in records if r.task == TASK_PERMEABILITY]
    efflux = [r for r in records if r.task == TASK_EFFLUX]

    # The counts measured on 2026-12-18 (A&D M-1, M-2).
    assert len(perm) == 910
    assert len(efflux) == 1218

    # Every record is cited to its loader, with a verbatim quote.
    assert all(r.provenance.kind == "cited" for r in records)
    assert all(r.provenance.quote for r in records)
    assert all(r.provenance.retrieved is not None for r in records)

    # The target was carried across untouched: still on the log10 scale.
    assert_corpus_units(records)
    assert min(r.target for r in perm) < -7.0


@needs_network
def test_real_corpus_scaffolds_and_splits_without_leakage(tmp_path: Path) -> None:
    records = assign_scaffolds(load_corpus(["Caco2_Wang", "pgp_broccatelli"], tmp_path))
    assert len(records) == 2128

    distinct = {r.compound_id for r in records}
    split = scaffold_split(records, held_out_frac=0.2, val_frac=0.1, seed=0)
    split.assert_scaffold_disjoint(records)

    sizes = split.sizes
    total = sizes["train"] + sizes["val"] + sizes["held_out"]
    # The split allocates identities, not rows: 2128 rows over fewer molecules.
    assert total == len(distinct)
    assert total < len(records), "replicates and cross-set molecules must collapse"
    # Ballpark, not exact: whole scaffold groups move together, so the realised
    # fractions are granular.
    assert 0.10 <= sizes["held_out"] / total <= 0.35


@needs_network
def test_drug_id_is_not_usable_as_an_identity(tmp_path: Path) -> None:
    """The finding that forced canonical SMILES as the key (see ingest docstring)."""
    records = load_corpus(["Caco2_Wang", "pgp_broccatelli"], tmp_path)

    caco2 = [r for r in records if r.source == "Caco2_Wang"]
    # Non-unique within a set: 910 rows, far fewer distinct source ids.
    assert len({r.source_id for r in caco2}) < len(caco2)

    # Inconsistent across sets: more shared source ids than shared molecules,
    # so some source ids name a different molecule in each set.
    perm_ids = {r.source_id for r in caco2}
    efflux = [r for r in records if r.source == "pgp_broccatelli"]
    efflux_ids = {r.source_id for r in efflux}
    shared_ids = perm_ids & efflux_ids
    shared_molecules = {r.compound_id for r in caco2} & {r.compound_id for r in efflux}
    assert len(shared_ids) > len(shared_molecules)

    # And the molecules genuinely shared across sets exist, so they must be
    # co-located by the split rather than treated as unrelated compounds.
    assert shared_molecules
