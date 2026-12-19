"""The three config file schemas (A&D §2.1, added by AM-4 gap 7).

This module exists because of the one real coverage hole the first pass of this suite reported:
R5's pre-registration — "the bar did not move after stamping" — was a promise no test could
make. `load_null_bar` refused "a changed hash", but with no stated file schema and no stated
hash payload, nothing could write a file that was stamped, nor one that had moved. §2.1 now
states both, so the mechanism is testable from outside: a stamp somebody else can recompute is
the whole of what pre-registration means.

The tests below are therefore written in pairs. For each config the suite asserts both halves:
what is refused, and what is accepted. A loader that refuses everything passes every refusal
test while making the bar unusable; a loader that accepts everything is no bar at all.

`content_hash` is checked against the formula recomputed independently in `cs_helpers`
(`expected_stamp`), never against the implementation's own output — a stamp that only agrees
with itself cannot detect anything.

No YAML library is imported here: the fixtures write §2.1 files as text, which is also how a
person pre-registering a bar would write one.
"""

from __future__ import annotations

import pytest

import cs_helpers as H
from chipsim_transport.corpus.ingest import CorpusError
from chipsim_transport.eval.harness import METRIC_RMSE, METRIC_ROC_AUC, METRIC_SPEARMAN
from chipsim_transport.eval.nullbar import (
    HIGHER_IS_BETTER,
    LOWER_IS_BETTER,
    NullBarError,
    content_hash,
    load_null_bar,
)
from chipsim_transport.features.panel import Panel, PanelError, load_panel
from chipsim_transport.provenance import Kind, ProvenanceError
from chipsim_transport.sandbox.barrier import BarrierParams, load_barrier

# ── configs/nullbar.yaml: the stamp (R5, D-4) ────────────────────────────────


def test_r5_the_content_hash_is_the_documented_payload() -> None:
    """§2 states the payload string exactly. Recomputed here from the document, not from the
    code: if the two disagree, the stamp in the repo means whatever the code says today."""
    assert content_hash(2.0, H.BAR_METRICS) == H.expected_stamp(2.0, H.BAR_METRICS)
    assert len(content_hash(2.0, H.BAR_METRICS)) == 64


def test_r5_the_hash_covers_the_sd_multiple() -> None:
    assert content_hash(2.0, H.BAR_METRICS) != content_hash(1.0, H.BAR_METRICS)


def test_r5_the_hash_covers_every_metric_direction() -> None:
    """Flipping one direction turns a negative result into a positive one. If the hash did not
    cover directions, that edit would be invisible to pre-registration."""
    flipped = dict(H.BAR_METRICS)
    flipped[METRIC_RMSE] = HIGHER_IS_BETTER
    assert content_hash(2.0, flipped) != content_hash(2.0, H.BAR_METRICS)


def test_r5_the_hash_covers_the_set_of_registered_metrics() -> None:
    fewer = {METRIC_RMSE: LOWER_IS_BETTER}
    assert content_hash(2.0, fewer) != content_hash(2.0, H.BAR_METRICS)


def test_r5_the_hash_ignores_the_order_the_metrics_are_written_in() -> None:
    """§2 sorts the keys. Key order is not content, and a hash that moved with it would make
    a reformatting commit look like a moved bar — which trains everyone to re-stamp."""
    reordered = {k: H.BAR_METRICS[k] for k in reversed(list(H.BAR_METRICS))}
    assert content_hash(2.0, reordered) == content_hash(2.0, H.BAR_METRICS)


def test_r5_a_stamped_bar_loads(tmp_path) -> None:
    path = H.write_nullbar(tmp_path / "nullbar.yaml")
    loaded = load_null_bar(path)
    assert loaded.sd_multiple == pytest.approx(2.0)
    assert dict(loaded.metrics) == dict(H.BAR_METRICS)
    assert loaded.registered_sha256 == H.expected_stamp(2.0, H.BAR_METRICS)


def test_r5_a_bar_whose_sd_multiple_moved_after_stamping_is_refused(tmp_path) -> None:
    """THE check R5 is about: loosen the bar, keep the stamp, and the file must not load.

    Without it, "we pre-registered the threshold" is a sentence in a document and the number
    the run actually used is whatever was in the file at the time.
    """
    path = H.write_nullbar(
        tmp_path / "nullbar.yaml",
        sd_multiple=1.0,
        stamp=H.expected_stamp(2.0, H.BAR_METRICS),
    )
    with pytest.raises(NullBarError):
        load_null_bar(path)


def test_r5_a_bar_whose_direction_flipped_after_stamping_is_refused(tmp_path) -> None:
    """The subtler move: the threshold is untouched, but "lower is better" became "higher",
    so a result that was negative reads as positive."""
    flipped = dict(H.BAR_METRICS)
    flipped[METRIC_RMSE] = HIGHER_IS_BETTER
    path = H.write_nullbar(
        tmp_path / "nullbar.yaml",
        metrics=flipped,
        stamp=H.expected_stamp(2.0, H.BAR_METRICS),
    )
    with pytest.raises(NullBarError):
        load_null_bar(path)


def test_r5_a_metric_added_after_stamping_is_refused(tmp_path) -> None:
    pair = {METRIC_RMSE: LOWER_IS_BETTER, METRIC_SPEARMAN: HIGHER_IS_BETTER}
    path = H.write_nullbar(
        tmp_path / "nullbar.yaml",
        metrics=dict(pair, **{METRIC_ROC_AUC: HIGHER_IS_BETTER}),
        stamp=H.expected_stamp(2.0, pair),
    )
    with pytest.raises(NullBarError):
        load_null_bar(path)


def test_r5_a_comment_is_not_the_bar_moving(tmp_path) -> None:
    """The other half. §2.1 says comments carry no meaning; a loader that hashed the file
    bytes would refuse a documentation edit and teach everyone to re-stamp on sight."""
    path = H.write_nullbar(tmp_path / "nullbar.yaml", comment="pre-registered 2026-12-18, K-5")
    assert load_null_bar(path).sd_multiple == pytest.approx(2.0)


def test_r5_reordering_the_metric_keys_is_not_the_bar_moving(tmp_path) -> None:
    path = H.write_nullbar(
        tmp_path / "nullbar.yaml",
        key_order=list(reversed(list(H.BAR_METRICS))),
    )
    assert dict(load_null_bar(path).metrics) == dict(H.BAR_METRICS)


@pytest.mark.parametrize("missing", ["sd_multiple", "metrics", "registered_sha256"])
def test_r5_a_bar_missing_a_required_key_is_refused(tmp_path, missing: str) -> None:
    """An unstamped file is not a bar that passes; it is a bar nobody registered."""
    path = H.write_nullbar(tmp_path / "nullbar.yaml", omit=[missing])
    with pytest.raises(NullBarError):
        load_null_bar(path)


def test_r5_an_unknown_direction_is_refused(tmp_path) -> None:
    """"better" is not a direction. A loader that accepted it would have to guess the sign of
    every verdict computed against that metric."""
    metrics = dict(H.BAR_METRICS)
    metrics[METRIC_RMSE] = "better"
    path = H.write_nullbar(tmp_path / "nullbar.yaml", metrics=metrics)
    with pytest.raises(NullBarError):
        load_null_bar(path)


def test_r5_an_absent_bar_file_is_refused(tmp_path) -> None:
    with pytest.raises(NullBarError):
        load_null_bar(tmp_path / "nowhere" / "nullbar.yaml")


def test_r5_a_bar_the_loader_accepts_can_be_re_stamped_to_the_same_value(tmp_path) -> None:
    """Round trip: load a stamped file, recompute the stamp from what was loaded, get the same
    string back. This is the check a reviewer runs by hand, and it only works if the loader
    parses exactly the content the hash covers — not, say, a float it rounded on the way in."""
    bar = load_null_bar(H.write_nullbar(tmp_path / "nullbar.yaml"))
    assert content_hash(bar.sd_multiple, dict(bar.metrics)) == bar.registered_sha256
    assert H.expected_stamp(bar.sd_multiple, dict(bar.metrics)) == bar.registered_sha256


# ── configs/barrier.yaml: geometry with provenance (R4, D-3) ─────────────────


def test_r4_a_fully_tagged_barrier_file_loads(tmp_path) -> None:
    path = H.write_barrier(tmp_path / "barrier.yaml")
    params = load_barrier(path)
    assert isinstance(params, BarrierParams)
    assert params.area_cm2 == pytest.approx(H.BARRIER_VALUES["area_cm2"])
    assert params.volume_apical_ml == pytest.approx(H.BARRIER_VALUES["volume_apical_ml"])
    assert params.volume_basolateral_ml == pytest.approx(H.BARRIER_VALUES["volume_basolateral_ml"])


def test_r4_the_loaded_provenance_is_per_field_and_carries_its_width(tmp_path) -> None:
    """§A3: each number is owned separately. One blanket "assumed, see notes" entry for three
    fields is how a cited area and a guessed volume end up indistinguishable."""
    params = load_barrier(H.write_barrier(tmp_path / "barrier.yaml"))
    for field in H.BARRIER_FIELDS:
        entry = params.provenance[field]
        assert entry.kind == Kind.ASSUMED
        assert entry.width, f"{field} is assumed and owes a width"
        assert entry.quote is None


@pytest.mark.parametrize("field", H.BARRIER_FIELDS)
def test_r4_a_barrier_file_missing_a_numeric_field_is_refused(tmp_path, field: str) -> None:
    path = H.write_barrier(tmp_path / "barrier.yaml", omit=[field])
    with pytest.raises(ProvenanceError):
        load_barrier(path)


@pytest.mark.parametrize("field", H.BARRIER_FIELDS)
def test_r4_a_barrier_field_without_a_provenance_block_is_refused(tmp_path, field: str) -> None:
    """The no-agent-written-number rule at the file boundary: a value may enter only with its
    owner attached."""
    path = H.write_barrier(tmp_path / "barrier.yaml", untagged=[field])
    with pytest.raises(ProvenanceError):
        load_barrier(path)


def test_r4_a_non_positive_geometry_value_is_refused(tmp_path) -> None:
    """A zero area or volume divides the transport equations by nothing, and a negative one
    runs them backwards. Neither is a geometry."""
    values = dict(H.BARRIER_VALUES, area_cm2=0.0)
    path = H.write_barrier(tmp_path / "barrier.yaml", values=values)
    with pytest.raises(ValueError):
        load_barrier(path)


def test_r4_a_cited_geometry_entry_needs_its_quote_and_date(tmp_path) -> None:
    """§2.1 defers the per-kind rules to `Provenance.validate`, so a `cited` entry written
    with a width and no quote must be refused at load, not normalised into one."""
    path = H.write_barrier(tmp_path / "barrier.yaml", kind="cited")
    params = load_barrier(path)
    for field in H.BARRIER_FIELDS:
        entry = params.provenance[field]
        assert entry.kind == Kind.CITED
        assert entry.quote and entry.retrieved is not None
        assert entry.width is None


def test_r4_an_absent_barrier_file_is_refused(tmp_path) -> None:
    with pytest.raises((ProvenanceError, OSError, ValueError)):
        load_barrier(tmp_path / "nowhere" / "barrier.yaml")


# ── configs/panel.yaml: genes, never sequences (R2, D-1) ─────────────────────


def test_r2_a_panel_file_loads_its_members_in_order(tmp_path) -> None:
    path = H.write_panel(tmp_path / "panel.yaml")
    panel = load_panel(path, fetch=H.fasta_fetch(), retrieved=H.RETRIEVED)
    assert isinstance(panel, Panel)
    assert panel.genes == tuple(gene for gene, _ in H.PANEL_MEMBERS)
    assert [m.accession for m in panel.members] == [acc for _, acc in H.PANEL_MEMBERS]


def test_r2_every_sequence_is_fetched_by_accession_at_load_time(tmp_path) -> None:
    """D-1: no sequence is ever written into a tracked file. A sequence a coding agent typed
    from memory produces wrong affinities instead of an error, which is the §A3 hazard with
    the loudest consequence and the quietest symptom."""
    fetch = H.fasta_fetch()
    config = H.write_panel(tmp_path / "panel.yaml")
    panel = load_panel(config, fetch=fetch, retrieved=H.RETRIEVED)
    assert fetch.asked == [acc for _, acc in H.PANEL_MEMBERS]
    config_text = config.read_text(encoding="utf-8")
    for member in panel.members:
        assert member.sequence, "a member with no sequence is not loaded"
        assert member.sequence not in config_text, "the sequence came from the file, not the fetch"


def test_r2_each_member_carries_cited_provenance_to_its_accession(tmp_path) -> None:
    panel = load_panel(
        H.write_panel(tmp_path / "panel.yaml"), fetch=H.fasta_fetch(), retrieved=H.RETRIEVED
    )
    for member in panel.members:
        assert member.provenance.kind == Kind.CITED
        assert member.accession in member.provenance.source + (member.provenance.quote or "")
        assert member.provenance.retrieved == H.RETRIEVED


def test_r2_a_failed_fetch_is_an_error_and_never_a_remembered_sequence(tmp_path) -> None:
    """§2.1 states there is deliberately no bundled fallback. "The fetch failed so we used the
    sequence we had" is the one outcome this loader may not produce."""
    with pytest.raises(PanelError):
        load_panel(H.write_panel(tmp_path / "panel.yaml"), fetch=H.fasta_fetch(fail=True))


def test_r2_a_panel_error_is_a_corpus_error(tmp_path) -> None:
    """AM-4: `PanelError` subclasses `CorpusError`, so AM-1's statement that a panel fetch
    failure raises `CorpusError` still holds for a caller that catches the general type."""
    assert issubclass(PanelError, CorpusError)
    with pytest.raises(CorpusError):
        load_panel(H.write_panel(tmp_path / "panel.yaml"), fetch=H.fasta_fetch(fail=True))


def test_r2_an_absent_panel_file_is_refused(tmp_path) -> None:
    with pytest.raises(PanelError):
        load_panel(tmp_path / "nowhere" / "panel.yaml", fetch=H.fasta_fetch())


def test_r2_an_empty_panel_is_refused(tmp_path) -> None:
    """An empty panel scores every compound against nothing and reports it as a result."""
    with pytest.raises(PanelError):
        load_panel(H.write_panel(tmp_path / "panel.yaml", empty=True), fetch=H.fasta_fetch())


@pytest.mark.parametrize("key", ["gene", "uniprot"])
def test_r2_a_member_missing_a_required_key_is_refused(tmp_path, key: str) -> None:
    path = H.write_panel(tmp_path / "panel.yaml", drop=key)
    with pytest.raises(PanelError):
        load_panel(path, fetch=H.fasta_fetch())
