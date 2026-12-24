"""M7 leakage re-checked at score, and a corrupted split refused (A&D §A5 M7, §6, §0.3 R4).

M6 (the scaler/ensemble fit on train only) is sealed in `test_ensemble.py`. This module seals the
other half of M7: scaffold disjointness is re-asserted where the number is made — not only at
split time — so a split that was correct when built and later corrupted (a re-ingest, a stale
cache, a join) is caught. The env's `score(include_anchor=True)` runs the anchor evaluation over
the pinned seed set and re-checks disjointness per seed (§6, §2.3); the mechanism it relies on is
pinned here directly, since driving the full anchor pass needs the frozen-anchor corpus.
"""

from __future__ import annotations

from collections import defaultdict

import pytest

import cs_helpers as H
from chipsim_transport.corpus.split import LeakageError, Split


def _two_ids_sharing_a_scaffold(records):
    by_scaffold = defaultdict(list)
    for r in records:
        by_scaffold[r.scaffold].append(r.compound_id)
    for ids in by_scaffold.values():
        if len(ids) >= 2:
            return ids[0], ids[1]
    raise AssertionError("fixture has no scaffold with two members; cannot build the leak")


def test_m7_a_scaffold_spanning_two_folds_is_refused() -> None:
    """Two analogues of one scaffold placed on opposite sides of the split: near-identical
    molecules used to predict each other. The re-assertion raises, not warns."""
    records = H.permeability_records()
    a, b = _two_ids_sharing_a_scaffold(records)
    others = [r.compound_id for r in records if r.compound_id not in {a, b}]
    corrupted = Split(train=(a, *others), val=(), held_out=(b,))
    with pytest.raises(LeakageError):
        corrupted.assert_scaffold_disjoint(records)


def test_m7_a_clean_scaffold_split_passes_the_re_assertion() -> None:
    """The control: a split built by the landed `scaffold_split` re-asserts clean, so the test
    above is detecting the corruption and not merely a split that always raises."""
    records = H.permeability_records()
    split = H.make_split(records)
    split.assert_scaffold_disjoint(records)  # must not raise


def test_m7_overlapping_fold_ids_are_refused_at_construction() -> None:
    """A compound that appears in two folds is a split a later step rebuilt after seeing a score;
    `Split` refuses to exist."""
    records = H.permeability_records()
    shared = records[0].compound_id
    rest = [r.compound_id for r in records[1:]]
    with pytest.raises(LeakageError):
        Split(train=(shared, *rest), val=(), held_out=(shared,))
