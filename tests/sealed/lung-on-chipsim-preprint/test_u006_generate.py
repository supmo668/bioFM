"""U-006 (R6): one generate command writes the tables and the pgfplots figures, byte-identical.

Spec (revised 2026-12-08, decision card 85fa7539, approvals row 6): the adjudication-outcome table
carries each verdict's source class (literature DOI or FDA review NDA id), the literature-only and
combined counts side by side; the per-row evidence-bar table has one row per roster entry with its
bar named and the two wrong-source rows marked as defects, captioned as drafted and unratified per
row; two pgfplots figures; two runs give identical bytes. A&D §5, PLAN step 6.

Literature-only and combined counts are computed here from ``configs/pgp_adjudication.csv``
(a row whose source is an FDA review document is unknown without it); never typed.
"""

from __future__ import annotations

import re
from collections import Counter

import pytest
from conftest import MODULE, PAPER, REAUDIT, expand_macros, fake_inchikey, integers_in, write

from chipsim.paper import cli
from chipsim.paper.claims import build_manifest
from chipsim.paper.generate import (
    ADJUDICATION_FIGURE,
    ADJUDICATION_TABLE,
    EVIDENCE_BAR_FIGURE,
    EVIDENCE_BAR_TABLE,
    adjudication_figure,
    adjudication_table,
    evidence_bar_figure,
    evidence_bar_table,
    generate,
)
from chipsim.paper.ledgers import evidence_bar_rows

pytestmark = pytest.mark.v2r_category("paper/generate")

GENERATED = (ADJUDICATION_TABLE, EVIDENCE_BAR_TABLE, ADJUDICATION_FIGURE, EVIDENCE_BAR_FIGURE)


@pytest.fixture(scope="module")
def manifest():
    return build_manifest(MODULE)


@pytest.fixture(scope="module")
def rows():
    return evidence_bar_rows(REAUDIT)


@pytest.fixture(scope="module")
def generated(tmp_path_factory):
    out = tmp_path_factory.mktemp("paper_a")
    paths = generate(MODULE, out)
    return out, paths


# --- the re-audit reader ----------------------------------------------------------------------


def test_r6_one_row_per_roster_compound(rows, facts):
    names = [r.compound for r in rows]
    assert len(names) == len(facts.roster_names)
    assert Counter(names) == Counter(facts.roster_names)


def test_r6_two_wrong_source_rows_are_the_ruled_defects(rows, facts):
    defects = sorted(r.compound for r in rows if r.defect)
    assert defects == sorted(facts.wrong_source_compounds)


def test_r6_measured_bar_count_equals_the_ruled_count(rows, facts):
    by_bar = Counter(r.bar for r in rows if not r.defect)
    assert facts.ruled_measured_count in by_bar.values()
    assert len(by_bar) >= 2, "every row would carry the same bar"


def test_r6_every_row_names_a_bar_and_a_doi(rows):
    for r in rows:
        assert r.bar.strip(), r.compound
        assert r.doi.strip().lower().removeprefix("https://doi.org/").startswith("10."), r.compound


def test_r6_reader_refuses_a_ledger_missing_roster_rows(tmp_path):
    head = REAUDIT.read_text().split("\n## ", 1)[0]
    truncated = write(tmp_path / REAUDIT.name, head + "\n")
    with pytest.raises(ValueError):
        evidence_bar_rows(truncated)


# --- generate ---------------------------------------------------------------------------------


def test_r6_generate_writes_both_tables_and_both_figures(generated):
    out, paths = generated
    written = {p.resolve() for p in paths}
    for rel in GENERATED:
        assert (out / rel).is_file(), rel
        assert (out / rel).resolve() in written, rel


def test_r6_generate_also_writes_the_claim_macros(generated):
    out, _ = generated
    assert (out / "sections" / "generated_claims.tex").is_file()


def test_r6_two_runs_are_byte_identical(generated, tmp_path):
    out_a, _ = generated
    generate(MODULE, tmp_path)
    for rel in (*GENERATED, "sections/generated_claims.tex"):
        assert (out_a / rel).read_bytes() == (tmp_path / rel).read_bytes(), rel


def test_r6_rerun_into_the_same_dir_is_byte_identical(tmp_path):
    generate(MODULE, tmp_path)
    first = {rel: (tmp_path / rel).read_bytes() for rel in GENERATED}
    generate(MODULE, tmp_path)
    assert first == {rel: (tmp_path / rel).read_bytes() for rel in GENERATED}


def test_r6_generated_files_use_unix_line_ends_and_no_timestamp(generated):
    out, _ = generated
    for rel in GENERATED:
        text = (out / rel).read_text()
        assert "\r" not in text, rel
        assert not re.search(r"\b20\d\d-\d\d-\d\d[T ]\d\d:\d\d", text), rel


def test_r6_generate_matches_the_pure_functions(generated, manifest, rows, facts):
    # R6 / A&D §5. The design fixes the written adjudication table's content (counts side by
    # side, each verdict's source class), not which function adds the per-verdict source rows
    # (approvals row 6), so that file is checked for content, the other three for equality.
    out, _ = generated
    adj = (out / ADJUDICATION_TABLE).read_text()
    nums = integers_in(expand_macros(adj, manifest))
    for label in ("yes", "no", "unknown"):
        assert facts.combined[label] in nums, label
        assert facts.literature_only[label] in nums, label
    assert (out / EVIDENCE_BAR_TABLE).read_text() == evidence_bar_table(rows)
    assert (out / ADJUDICATION_FIGURE).read_text() == adjudication_figure(manifest)
    assert (out / EVIDENCE_BAR_FIGURE).read_text() == evidence_bar_figure(rows)


def test_r6_cli_generate_exits_zero(tmp_path):
    code = cli.main(["generate", "--paper-dir", str(tmp_path)])
    assert code == 0
    for rel in GENERATED:
        assert (tmp_path / rel).is_file(), rel


# --- adjudication-outcome table ---------------------------------------------------------------


def test_r6_adjudication_table_shows_combined_counts(manifest, facts):
    nums = integers_in(expand_macros(adjudication_table(manifest), manifest))
    for label in ("yes", "no", "unknown"):
        assert facts.combined[label] in nums, label


def test_r6_adjudication_table_shows_literature_only_counts_beside(manifest, facts):
    assert facts.literature_only != facts.combined, "the FDA rows must change the outcome"
    nums = integers_in(expand_macros(adjudication_table(manifest), manifest))
    for label in ("yes", "no", "unknown"):
        assert facts.literature_only[label] in nums, label
    # Side by side: the two unknown counts differ and both appear.
    assert facts.literature_only["unknown"] in nums and facts.combined["unknown"] in nums


def test_r6_adjudication_table_names_both_source_classes(generated, facts):
    # Revised U-006 / approvals row 6: the adjudication-outcome table the generate command writes
    # names each verdict's source class (literature DOI or FDA review NDA id).
    out, _ = generated
    text = (out / ADJUDICATION_TABLE).read_text()
    assert re.search(r"literature", text, re.IGNORECASE)
    assert re.search(r"FDA|NDA", text)
    assert facts.nda_ids, "the CSV carries regulatory rows"
    for nda in facts.nda_ids:
        assert nda in text or nda.replace("NDA", "NDA ") in text, nda


def test_r6_adjudication_table_is_a_table(manifest):
    text = adjudication_table(manifest)
    assert "\\begin{tabular" in text or "\\begin{table" in text
    assert "\\caption" in text


# --- evidence-bar table -----------------------------------------------------------------------


def test_r6_evidence_bar_table_has_one_line_per_roster_row(rows, facts):
    text = evidence_bar_table(rows)
    for name in facts.roster_names:
        lines = [
            ln
            for ln in text.splitlines()
            if re.search(r"(?<![A-Za-z])" + re.escape(name) + r"(?![a-z])", ln) and "&" in ln
        ]
        assert len(lines) == 1, name


def test_r6_evidence_bar_table_marks_exactly_the_two_defects(rows, facts):
    text = evidence_bar_table(rows)
    marked = [
        n
        for n in facts.roster_names
        for ln in text.splitlines()
        if "&" in ln
        and re.search(r"(?<![A-Za-z])" + re.escape(n) + r"(?![a-z])", ln)
        and re.search(r"defect", ln, re.IGNORECASE)
    ]
    assert sorted(marked) == sorted(facts.wrong_source_compounds)


def test_r6_evidence_bar_table_names_each_rows_bar(rows):
    text = evidence_bar_table(rows)
    for r in rows:
        line = next(ln for ln in text.splitlines() if r.compound in ln and "&" in ln)
        assert r.bar in line, r.compound


def test_r6_evidence_bar_caption_states_drafted_and_unratified(rows):
    text = evidence_bar_table(rows)
    caption = text[text.index("\\caption") :]
    assert re.search(r"drafted", caption, re.IGNORECASE)
    assert re.search(r"unratified", caption, re.IGNORECASE)
    assert re.search(r"retained by ruling, not by evidence", text, re.IGNORECASE)


def test_r6_generated_outputs_carry_no_structure_key(generated):
    out, _ = generated
    shape = re.compile(r"\b[A-Z]{14}-[A-Z]{10}-[A-Z]\b")
    assert shape.fullmatch(fake_inchikey())
    for rel in GENERATED:
        assert not shape.search((out / rel).read_text()), rel
        assert not re.search(r"\bDB\d{5}\b", (out / rel).read_text()), rel


# --- figures ----------------------------------------------------------------------------------


@pytest.mark.parametrize("which", ["adjudication", "evidence"])
def test_r6_figures_are_pgfplots_source(manifest, rows, which):
    text = adjudication_figure(manifest) if which == "adjudication" else evidence_bar_figure(rows)
    assert "\\begin{tikzpicture}" in text
    assert "\\begin{axis}" in text or "\\begin{groupplot}" in text
    assert "\\addplot" in text


def test_r6_adjudication_figure_plots_the_counts(manifest, facts):
    nums = integers_in(expand_macros(adjudication_figure(manifest), manifest))
    for label in ("yes", "no", "unknown"):
        assert facts.combined[label] in nums, label


def test_r6_committed_generated_files_are_current(tmp_path):
    generate(MODULE, tmp_path)
    for rel in GENERATED:
        assert (PAPER / rel).is_file(), rel
        assert (PAPER / rel).read_bytes() == (tmp_path / rel).read_bytes(), rel
