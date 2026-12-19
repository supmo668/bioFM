"""Corpus identity and units (R1, A&D §3, AM-2).

Two defects this is written against, both of which a plausible implementation walks into:

1. **Keying on `Drug_ID`.** AM-2 measured it: non-unique inside a set and inconsistent across
   sets, so keying on it merges unrelated molecules and splits identical ones across folds.
   `compound_id` is the rdkit canonical SMILES and is the only join key; `source_id` is
   provenance only.
2. **Transforming `Y` on ingest.** M-1 measured that the target is *already* log10 Papp.
   An implementation that "helpfully" applies log10 produces values far outside the declared
   envelope, which is what `corpus.units` exists to catch.

No test here touches the network. AM-4 (gap 1) closed the §2 hole this module reported: R1's
"every record carries cited provenance to its TDC source" was previously only reachable over
the network, and a network test is a permanent `skip`, which the referee counts as a not-pass
forever. `load_corpus(loader=)` is now the seam, and the section at the foot of this file
exercises R1 through it — including the exact provenance §2 states, since a `cited` declaration
whose quote does not repeat the source row is a citation nobody can check.
"""

from __future__ import annotations

import dataclasses
from datetime import date

import pytest

import cs_helpers as H
from chipsim_transport.corpus.ingest import (
    SOURCES,
    TASK_EFFLUX,
    TASK_PERMEABILITY,
    CompoundRecord,
    CorpusError,
    canonical_id,
    load_corpus,
)
from chipsim_transport.provenance import Kind
from chipsim_transport.corpus.units import (
    LOG_PAPP_MAX,
    LOG_PAPP_MIN,
    UnitError,
    assert_binary_labels,
    assert_corpus_units,
    assert_log_papp_units,
)


def test_r1_canonical_id_is_canonical() -> None:
    """The same molecule written three ways gets one id; two molecules get two."""
    kekule = canonical_id("C1=CC=CC=C1")
    aromatic = canonical_id("c1ccccc1")
    explicit = canonical_id("[cH]1[cH][cH][cH][cH][cH]1")
    assert kekule == aromatic == explicit
    assert canonical_id("CCO") != kekule


def test_r1_canonical_id_is_idempotent() -> None:
    once = canonical_id("c1ccccc1CC")
    assert canonical_id(once) == once


@pytest.mark.parametrize("bad", ["not-a-smiles", "C1CC", "((((", "J"])
def test_r1_unparsable_smiles_raises_corpus_error(bad: str) -> None:
    with pytest.raises(CorpusError):
        canonical_id(bad)


def test_r1_record_identity_is_the_structure_not_the_source_id() -> None:
    """AM-2: two rows naming the same molecule under different `Drug_ID`s are one compound."""
    a = H.record("c1ccccc1CC", target=-5.0, source_id="2")
    b = H.record("C1=CC=CC=C1CC", target=-5.1, source_id="4711")
    assert a.compound_id == b.compound_id
    assert a.source_id != b.source_id


def test_r1_record_identity_separates_different_molecules_sharing_a_source_id() -> None:
    """The other half of AM-2: one `Drug_ID` naming different molecules in the two sets."""
    a = H.record("c1ccccc1CC", target=-5.0, source="Caco2_Wang", source_id="2")
    b = H.record("CCCCO", target=1.0, task=TASK_EFFLUX, source="pgp_broccatelli", source_id="2")
    assert a.source_id == b.source_id
    assert a.compound_id != b.compound_id


def test_r1_record_smiles_equals_compound_id() -> None:
    rec = H.record("C1=CC=CC=C1CC", target=-5.0)
    assert rec.smiles == rec.compound_id


def test_r1_with_scaffold_returns_a_new_record_and_leaves_the_original_alone() -> None:
    rec = H.record("c1ccccc1CC", target=-5.0)
    assert rec.scaffold is None
    tagged = rec.with_scaffold("c1ccccc1")
    assert tagged.scaffold == "c1ccccc1"
    assert rec.scaffold is None
    assert tagged.compound_id == rec.compound_id
    assert tagged.target == rec.target
    assert tagged.provenance == rec.provenance


def test_r1_record_is_immutable() -> None:
    rec = H.record("c1ccccc1CC", target=-5.0)
    with pytest.raises(dataclasses.FrozenInstanceError):
        rec.target = 0.0  # type: ignore[misc]


def test_r1_measured_caco2_range_is_inside_the_unit_envelope() -> None:
    """M-1 measured Y in [-7.76, -3.51]; the declared envelope must admit it untransformed."""
    assert LOG_PAPP_MIN <= -7.76 and -3.51 <= LOG_PAPP_MAX
    assert_log_papp_units([-7.76, -5.5, -3.51])


def test_r1_raw_papp_in_cm_per_s_is_refused_as_a_unit_error() -> None:
    """The defect M-1 names: a column of raw Papp (~1e-6 cm/s) is not on the log scale."""
    with pytest.raises(UnitError):
        assert_log_papp_units([1.2e-6, 3.4e-6, 8.9e-6])


def test_r1_a_double_log_transform_is_refused_as_a_unit_error() -> None:
    """The symmetric defect: log10 applied to an already-logged column leaves the envelope."""
    with pytest.raises(UnitError):
        assert_log_papp_units([-13.1, -11.4, -12.6])


@pytest.mark.parametrize("values", [[0.0, 1.0, 0.0], [0, 1, 1]])
def test_r1_binary_labels_accepted(values: list[float]) -> None:
    assert_binary_labels(values)


@pytest.mark.parametrize("values", [[0.0, 0.5, 1.0], [-1.0, 1.0], [0.0, 2.0]])
def test_r1_non_binary_labels_are_refused(values: list[float]) -> None:
    with pytest.raises(UnitError):
        assert_binary_labels(values)


def test_r1_corpus_units_dispatch_per_task() -> None:
    """A clean mixed corpus passes; the same rows with the tasks swapped must not."""
    records = H.permeability_records(H.BENZENE) + H.efflux_records(H.PYRIDINE)
    assert_corpus_units(records)

    swapped = [
        dataclasses.replace(r, task=TASK_EFFLUX if r.task == TASK_PERMEABILITY else TASK_PERMEABILITY)
        for r in records
    ]
    with pytest.raises(UnitError):
        assert_corpus_units(swapped)


def test_r1_corpus_units_catch_one_bad_row_among_good_ones() -> None:
    """A single out-of-envelope value is the realistic case, not a wholly wrong column."""
    records = H.permeability_records(H.BENZENE)
    records[2] = dataclasses.replace(records[2], target=4.2)
    with pytest.raises(UnitError):
        assert_corpus_units(records)


def test_r1_every_record_carries_sourced_provenance() -> None:
    """R1 acceptance 1, asserted at the type: a record cannot exist without a provenance."""
    rec = H.record("c1ccccc1CC", target=-5.0)
    assert rec.provenance.is_sourced is True
    field_names = {f.name for f in dataclasses.fields(CompoundRecord)}
    assert {"compound_id", "smiles", "source_id", "source", "target", "task", "provenance"} <= field_names


# ── R1 through the `loader=` seam (A&D §2, AM-4 gap 1) ───────────────────────
#
# §2 states the seam changes where the rows come from AND NOTHING ELSE: the provenance a record
# carries is the same on both paths. So these tests are the ones that make R1 acceptance 1 and 3
# checkable at all — "every record carries cited provenance to its TDC source", asserted on
# every record, offline, with the quote and the retrieval date §2 spells out.


def _loaded(rows=None, *, name: str = "Caco2_Wang", retrieved=H.RETRIEVED, tmp_path=None):
    loader = H.recording_loader({name: H.tdc_frame(rows if rows is not None else H.TDC_ROWS)})
    records = load_corpus([name], tmp_path, retrieved=retrieved, loader=loader)
    return records, loader


def test_r1_every_loaded_record_carries_cited_provenance(tmp_path) -> None:
    """R1 acceptance 1, on every record rather than on one: a corpus with a single un-sourced
    row is a corpus whose provenance claim is false."""
    records, _ = _loaded(tmp_path=tmp_path)
    assert len(records) == len(H.TDC_ROWS)
    for rec in records:
        assert rec.provenance.kind == Kind.CITED
        assert rec.provenance.is_sourced is True
        assert rec.provenance.retrieved == H.RETRIEVED


def test_r1_the_citation_names_the_tdc_source_it_came_from(tmp_path) -> None:
    """§2: `source=f"TDC ADME(name={spec.tdc_name!r})"`. A citation that does not say which
    dataset it read is not a citation anybody can follow back."""
    records, _ = _loaded(tmp_path=tmp_path)
    for rec in records:
        assert rec.provenance.source == "TDC ADME(name='Caco2_Wang')"
        assert rec.source == "Caco2_Wang"


def test_r1_the_quote_repeats_the_source_row_verbatim(tmp_path) -> None:
    """§2 pins the quote to the row as the source gave it — raw Drug_ID, raw SMILES, raw Y.

    The raw SMILES specifically: the fixture rows are written non-canonically, so an
    implementation that quotes its own canonicalised string is quoting itself, not the source.
    """
    records, _ = _loaded(tmp_path=tmp_path)
    by_source_id = {r.source_id: r for r in records}
    for drug_id, raw_smiles, y in H.TDC_ROWS:
        rec = by_source_id[drug_id]
        assert rec.provenance.quote == f"Drug_ID={drug_id!r}, Drug={raw_smiles!r}, Y={y!r}"
        assert raw_smiles in rec.provenance.quote


def test_r1_the_loader_is_called_once_per_source_with_the_cache_dir(tmp_path) -> None:
    """`loader(spec.tdc_name, cache_dir)`: the seam is where the rows come from, so a loader
    called with anything else is a different contract than the production path's."""
    _records, loader = _loaded(tmp_path=tmp_path)
    assert loader.calls == [("Caco2_Wang", tmp_path)]


def test_r1_identity_is_canonical_but_the_source_id_is_raw(tmp_path) -> None:
    """AM-2 again, now on the ingest path: `compound_id` is the canonical SMILES and
    `source_id` is the untouched `Drug_ID`."""
    records, _ = _loaded(tmp_path=tmp_path)
    for (drug_id, raw_smiles, _y), rec in zip(H.TDC_ROWS, records):
        assert rec.source_id == drug_id
        assert rec.compound_id == canonical_id(raw_smiles)
        assert rec.smiles == rec.compound_id


def test_r1_the_target_is_not_transformed_on_ingest(tmp_path) -> None:
    """M-1: `Y` is already log10 Papp. `float(Y)`, untransformed, is the whole rule."""
    records, _ = _loaded(tmp_path=tmp_path)
    assert [r.target for r in records] == [float(y) for _id, _s, y in H.TDC_ROWS]


def test_r1_the_task_comes_from_the_source_spec(tmp_path) -> None:
    records, _ = _loaded(tmp_path=tmp_path)
    assert {r.task for r in records} == {SOURCES["Caco2_Wang"].task}
    assert SOURCES["Caco2_Wang"].task == TASK_PERMEABILITY


def test_r1_the_registered_sources_are_the_two_the_pvr_names() -> None:
    """M-2: the efflux loader answers to `pgp_broccatelli`, not `Pgp`. Pinning the registry
    keeps the PVR's wording defect from reappearing as a runtime ValueError."""
    assert set(SOURCES) == {"Caco2_Wang", "pgp_broccatelli"}
    assert SOURCES["pgp_broccatelli"].task == TASK_EFFLUX
    for spec in SOURCES.values():
        assert spec.tdc_name and spec.description and spec.licence


def test_r1_an_unknown_source_name_is_refused(tmp_path) -> None:
    with pytest.raises(CorpusError):
        load_corpus(["Pgp"], tmp_path, loader=H.recording_loader())


@pytest.mark.parametrize("missing", ["Drug_ID", "Drug", "Y"])
def test_r1_a_frame_missing_a_required_column_is_refused(tmp_path, missing: str) -> None:
    """The same refusal on both paths. A loader frame without `Y` cannot produce a target, and
    quietly dropping the column would produce a corpus of records with no measurements."""
    columns = tuple(c for c in ("Drug_ID", "Drug", "Y") if c != missing)
    rows = tuple(tuple(v for c, v in zip(("Drug_ID", "Drug", "Y"), row) if c != missing) for row in H.TDC_ROWS)
    loader = H.recording_loader({"Caco2_Wang": H.tdc_frame(rows, columns=columns)})
    with pytest.raises(CorpusError):
        load_corpus(["Caco2_Wang"], tmp_path, loader=loader)


def test_r1_an_empty_frame_is_refused_rather_than_an_empty_corpus(tmp_path) -> None:
    """A zero-row corpus is the shape a silent fetch failure takes: everything downstream
    "succeeds" on nothing."""
    loader = H.recording_loader({"Caco2_Wang": H.tdc_frame(())})
    with pytest.raises(CorpusError):
        load_corpus(["Caco2_Wang"], tmp_path, loader=loader)


def test_r1_the_retrieval_date_defaults_to_today(tmp_path) -> None:
    """`retrieved` dates the citation. Defaulting it to `date.today()` keeps a record from
    carrying no date at all; a fixed wrong date would be worse than none."""
    records, _ = _loaded(retrieved=None, tmp_path=tmp_path)
    assert {r.provenance.retrieved for r in records} == {date.today()}


def test_r1_the_loaded_corpus_passes_its_own_unit_envelope(tmp_path) -> None:
    """End to end on the offline path: ingest produces a corpus that `assert_corpus_units`
    accepts — the two halves of R1 agreeing rather than each being right alone."""
    records, _ = _loaded(tmp_path=tmp_path)
    assert_corpus_units(records)
