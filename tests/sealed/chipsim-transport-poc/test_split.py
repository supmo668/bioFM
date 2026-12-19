"""Scaffolds and the scaffold-disjoint split (R1, ml-lens M7, A&D §3).

The failure being hunted is the quiet one: a split that *looks* scaffold-based but shares a
Bemis-Murcko backbone between train and held-out, or a split computed per task so that a
scaffold present in both TDC sets lands on both sides. Either inflates the held-out score, and
neither is visible in the numbers.
"""

from __future__ import annotations

import pytest

import cs_helpers as H
from chipsim_transport.corpus.ingest import canonical_id
from chipsim_transport.corpus.scaffold import ACYCLIC, ScaffoldError, assign_scaffolds, scaffold_for_smiles
from chipsim_transport.corpus.split import (
    LeakageError,
    Split,
    group_by_scaffold,
    scaffold_split,
)


def test_r1_same_backbone_different_substituent_is_one_scaffold() -> None:
    scaffolds = {scaffold_for_smiles(s) for s in H.BENZENE}
    assert len(scaffolds) == 1


def test_r1_different_backbones_are_different_scaffolds() -> None:
    assert scaffold_for_smiles(H.BENZENE[0]) != scaffold_for_smiles(H.NAPHTHALENE[0])
    assert scaffold_for_smiles(H.PYRIDINE[0]) != scaffold_for_smiles(H.BENZENE[0])


def test_r1_an_acyclic_molecule_gets_the_acyclic_sentinel() -> None:
    """Not an error and not an empty string: a named bucket, so it can be split on."""
    assert scaffold_for_smiles("CCCCO") == ACYCLIC


@pytest.mark.parametrize("bad", ["not-a-smiles", "C1CC", "(((("])
def test_r1_unscaffoldable_input_raises_scaffold_error(bad: str) -> None:
    with pytest.raises(ScaffoldError):
        scaffold_for_smiles(bad)


def test_r1_assign_scaffolds_tags_every_record_and_keeps_order() -> None:
    records = H.permeability_records()
    tagged = assign_scaffolds(records)
    assert len(tagged) == len(records)
    assert [r.compound_id for r in tagged] == [r.compound_id for r in records]
    assert all(r.scaffold for r in tagged)
    assert all(r.scaffold is None for r in records), "the input list must not be mutated"


def test_r1_group_by_scaffold_returns_distinct_ids() -> None:
    """The same molecule ingested from both TDC sets is one id in its scaffold group."""
    records = assign_scaffolds(H.permeability_records(H.BENZENE) + H.efflux_records(H.BENZENE))
    groups = group_by_scaffold(records)
    assert len(groups) == 1
    (ids,) = groups.values()
    assert len(ids) == len(set(ids)) == len(H.BENZENE)


def test_m7_split_refuses_an_id_in_two_folds() -> None:
    with pytest.raises(LeakageError):
        Split(train=("a", "b"), val=("c",), held_out=("b",))


def test_r1_split_sizes_report_each_fold() -> None:
    split = Split(train=("a", "b"), val=("c",), held_out=("d", "e", "f"))
    assert dict(split.sizes) == {"train": 2, "val": 1, "held_out": 3}


def test_m7_assert_scaffold_disjoint_catches_a_shared_backbone() -> None:
    """A split can be built correctly and then be corrupted by a later join (A&D §A5)."""
    records = assign_scaffolds(H.permeability_records(H.BENZENE + H.PYRIDINE))
    benzene_ids = {canonical_id(s) for s in H.BENZENE}
    benzene = [r.compound_id for r in records if r.compound_id in benzene_ids]
    pyridine = [r.compound_id for r in records if r.compound_id not in benzene_ids]
    bad = Split(train=tuple(benzene[:2]), val=tuple(pyridine[:1]), held_out=tuple(benzene[2:]))
    with pytest.raises(LeakageError):
        bad.assert_scaffold_disjoint(records)


def test_m7_assert_scaffold_disjoint_accepts_a_clean_split() -> None:
    records = assign_scaffolds(H.permeability_records(H.BENZENE + H.PYRIDINE))
    benzene_ids = {canonical_id(s) for s in H.BENZENE}
    train = tuple(r.compound_id for r in records if r.compound_id in benzene_ids)
    held = tuple(r.compound_id for r in records if r.compound_id not in benzene_ids)
    Split(train=train, val=(), held_out=held).assert_scaffold_disjoint(records)


def test_m7_scaffold_split_is_scaffold_disjoint() -> None:
    records = assign_scaffolds(H.permeability_records())
    split = scaffold_split(records, held_out_frac=0.3, val_frac=0.2, seed=0)
    split.assert_scaffold_disjoint(records)


def test_r1_scaffold_split_covers_every_compound_exactly_once() -> None:
    records = assign_scaffolds(H.permeability_records())
    split = scaffold_split(records, held_out_frac=0.3, val_frac=0.2, seed=0)
    folds = list(split.train) + list(split.val) + list(split.held_out)
    assert len(folds) == len(set(folds)) == len(records) > 0
    assert set(folds) == {r.compound_id for r in records}


def test_r1_scaffold_split_is_deterministic_for_a_seed() -> None:
    records = assign_scaffolds(H.permeability_records())
    a = scaffold_split(records, held_out_frac=0.3, val_frac=0.2, seed=7)
    b = scaffold_split(records, held_out_frac=0.3, val_frac=0.2, seed=7)
    assert (a.train, a.val, a.held_out) == (b.train, b.val, b.held_out)


def test_r1_scaffold_split_puts_something_in_every_fold() -> None:
    """A "split" that leaves held-out empty reports a held-out score over nothing."""
    records = assign_scaffolds(H.permeability_records())
    split = scaffold_split(records, held_out_frac=0.3, val_frac=0.2, seed=0)
    assert split.train and split.val and split.held_out


def test_m7_split_is_computed_over_the_union_of_both_tasks() -> None:
    """A&D §3: a scaffold shared by the two TDC sets must land on one side only.

    Splitting per task is the plausible wrong implementation: each split is internally
    scaffold-disjoint, and the union still leaks.
    """
    records = assign_scaffolds(H.permeability_records() + H.efflux_records())
    split = scaffold_split(records, held_out_frac=0.3, val_frac=0.2, seed=0)
    split.assert_scaffold_disjoint(records)
    folds = list(split.train) + list(split.val) + list(split.held_out)
    assert len(folds) == len(set(folds))
