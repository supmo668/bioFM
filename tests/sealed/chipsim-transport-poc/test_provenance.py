"""Provenance: the no-agent-written-number guard (R1 acceptance 3, A&D §A3).

§2 states the rule exactly: `source` is required for every kind; `quote` and `retrieved` are
required for cited|derived and `quote` is FORBIDDEN for assumed; `width` is required for
assumed and FORBIDDEN for cited|derived; `validate()` raises `ProvenanceError` and runs in
`__post_init__`, so an incomplete declaration cannot be constructed at all.

The failure this guards is a value that *looks* attributed: a `cited` row with no quote is a
number nobody can check, and it is indistinguishable from one somebody can unless construction
refuses it.
"""

from __future__ import annotations

import dataclasses
from datetime import date

import pytest

from chipsim_transport.provenance import (
    SOURCED_KINDS,
    Kind,
    Provenance,
    ProvenanceError,
    assumed,
    cited,
    derived,
)

WHEN = date(2026, 12, 18)


def test_r1_cited_and_derived_constructors_validate() -> None:
    for make, kind in ((cited, Kind.CITED), (derived, Kind.DERIVED)):
        p = make("TDC Caco2_Wang", "Y range -7.76 .. -3.51", WHEN)
        assert p.kind == kind
        assert p.source == "TDC Caco2_Wang"
        assert p.quote == "Y range -7.76 .. -3.51"
        assert p.retrieved == WHEN
        assert p.width is None


def test_r1_assumed_constructor_validates() -> None:
    p = assumed("Transwell geometry, no vendor sheet to hand", "+/- 20%")
    assert p.kind == Kind.ASSUMED
    assert p.width == "+/- 20%"
    assert p.quote is None


@pytest.mark.parametrize("kind", [Kind.CITED, Kind.DERIVED])
def test_r1_sourced_kind_without_a_quote_is_refused(kind: Kind) -> None:
    with pytest.raises(ProvenanceError):
        Provenance(kind=kind, source="TDC", quote=None, retrieved=WHEN)


@pytest.mark.parametrize("kind", [Kind.CITED, Kind.DERIVED])
def test_r1_sourced_kind_without_a_retrieval_date_is_refused(kind: Kind) -> None:
    with pytest.raises(ProvenanceError):
        Provenance(kind=kind, source="TDC", quote="a quote", retrieved=None)


@pytest.mark.parametrize("kind", [Kind.CITED, Kind.DERIVED])
def test_r1_sourced_kind_with_a_width_is_refused(kind: Kind) -> None:
    """`width` is the vocabulary of an assumption; on a citation it is self-contradictory."""
    with pytest.raises(ProvenanceError):
        Provenance(kind=kind, source="TDC", quote="q", retrieved=WHEN, width="+/- 20%")


def test_r1_assumed_without_a_width_is_refused() -> None:
    with pytest.raises(ProvenanceError):
        Provenance(kind=Kind.ASSUMED, source="engineering judgement", width=None)


def test_r1_assumed_with_a_quote_is_refused() -> None:
    """An assumption that quotes a source is the exact shape of a laundered number."""
    with pytest.raises(ProvenanceError):
        Provenance(kind=Kind.ASSUMED, source="engineering judgement", width="+/- 20%", quote="q")


@pytest.mark.parametrize("kind", [Kind.CITED, Kind.DERIVED, Kind.ASSUMED])
def test_r1_every_kind_requires_a_source(kind: Kind) -> None:
    extra = {"width": "+/- 20%"} if kind is Kind.ASSUMED else {"quote": "q", "retrieved": WHEN}
    with pytest.raises(ProvenanceError):
        Provenance(kind=kind, source="", **extra)


def test_r1_a_cited_declaration_is_sourced() -> None:
    assert cited("TDC", "q", WHEN).is_sourced is True


def test_r1_provenance_is_immutable() -> None:
    """Frozen: a declaration cannot be edited into agreement with a number after the fact."""
    p = cited("TDC", "q", WHEN)
    with pytest.raises(dataclasses.FrozenInstanceError):
        p.source = "somewhere else"  # type: ignore[misc]


def test_r1_sourced_is_defined_by_the_kind_set_not_by_its_name() -> None:
    """AM-4 (gap 9): `is_sourced` is `kind in SOURCED_KINDS`, and the set is cited|derived.

    It was previously defined only by what the word suggests, which left the one case that
    matters undecided: a *derived* number — one computed from cited inputs — owes evidence
    too, and an implementation that read "sourced" as "cited" would have let derived values
    through the checks that ask for a quote.
    """
    assert set(SOURCED_KINDS) == {Kind.CITED, Kind.DERIVED}
    assert Kind.ASSUMED not in SOURCED_KINDS


def test_r1_derived_is_sourced_and_assumed_is_not() -> None:
    assert derived("computed from TDC Y", "mean of 3 rows", WHEN).is_sourced is True
    assert assumed("engineering judgement", "+/- 20%").is_sourced is False
