"""U-005 (R4): ledger front-matter reader and ratification-label check.

Spec: A&D §4.4 and §7. ``load_ledgers`` reads each staged ledger's front matter into
``Ledger(ratification, exploratory, status_text)``; a ledger with no ``status`` is refused. A
section citing a ledger (by path or ``\\ledger{slug}``) whose ratification is not ``ratified`` must
carry ``\\unratified{...}`` in its heading or first sentence; a section drawing on an exploratory
ledger (the two OCT1 passes) must say "exploratory" in its heading or first sentence. PLAN step 5.
"""

from __future__ import annotations

import pytest
from conftest import LEDGER_DIR as REPO_LEDGER_DIR
from conftest import OCT1_LEDGERS, PAPER, REPO, write

from chipsim.paper.checks import check_labels
from chipsim.paper.ledgers import LEDGER_DIR, load_ledger, load_ledgers

pytestmark = pytest.mark.v2r_category("paper/labels")

EVIDENCE = REPO_LEDGER_DIR / "2026-10-30-evidence-assembly.md"


def _rel(path):
    return path.relative_to(REPO).as_posix()


@pytest.fixture(scope="module")
def ledgers():
    return load_ledgers(REPO_LEDGER_DIR)


# --- reader -----------------------------------------------------------------------------------


def test_r4_ledger_dir_constant_points_at_findings_staging():
    assert LEDGER_DIR.as_posix() == _rel(REPO_LEDGER_DIR)


def test_r4_load_ledgers_reads_every_ledger_sorted_by_file_name(ledgers):
    files = sorted(REPO_LEDGER_DIR.glob("*.md"), key=lambda p: p.name)
    assert files, f"no staged ledger under {REPO_LEDGER_DIR}"
    assert [lg.path.name for lg in ledgers] == [p.name for p in files]


def test_r4_no_staged_ledger_reads_as_fully_ratified(ledgers):
    # Every staged ledger declares itself drafted/unratified (or only partly ruled).
    for lg in ledgers:
        assert lg.ratification in {"unratified", "partly_ratified"}, lg.path.name


def test_r4_evidence_assembly_is_unratified_and_not_exploratory():
    lg = load_ledger(EVIDENCE)
    assert lg.ratification == "unratified"
    assert lg.exploratory is False


@pytest.mark.parametrize("path", OCT1_LEDGERS, ids=lambda p: p.name)
def test_r4_oct1_passes_are_exploratory_and_unratified(path):
    lg = load_ledger(path)
    assert lg.exploratory is True
    assert lg.ratification == "unratified"


def test_r4_reaudit_is_partly_ratified():
    # Its front matter rules the count, rules the disposition and leaves the verdicts drafted.
    lg = load_ledger(REPO_LEDGER_DIR / "2026-11-02-roster-26-reaudit.md")
    assert lg.ratification == "partly_ratified"
    assert lg.exploratory is False


def test_r4_status_text_is_the_ledgers_own_words(ledgers):
    for lg in ledgers:
        assert lg.status_text.strip(), lg.path.name
        first = lg.status_text.split()[0]
        assert first in lg.path.read_text(), lg.path.name
        assert lg.slug.strip(), lg.path.name


def test_r4_ledger_without_status_is_refused(tmp_path):
    p = write(
        tmp_path / "no-status.md", "---\ntype: findings-staging\nexploratory: false\n---\n\n# x\n"
    )
    with pytest.raises(ValueError):
        load_ledger(p)


def test_r4_reader_never_edits_a_ledger(ledgers):
    before = {p: p.read_bytes() for p in REPO_LEDGER_DIR.glob("*.md")}
    load_ledgers(REPO_LEDGER_DIR)
    assert before == {p: p.read_bytes() for p in REPO_LEDGER_DIR.glob("*.md")}


# --- label check ------------------------------------------------------------------------------


def _section(tmp_path, name, body):
    write(tmp_path / "sections" / f"{name}.tex", body)
    return tmp_path


def test_r4_unlabelled_section_citing_unratified_ledger_fails_naming_it(tmp_path, ledgers):
    body = (
        "\\section{Evidence}\n"
        "The evidence was assembled in one pass.\n"
        f"See \\texttt{{{_rel(EVIDENCE)}}}.\n"
    )
    findings = check_labels(_section(tmp_path, "audit", body), ledgers)
    assert any(f.path.endswith("sections/audit.tex") for f in findings)


def test_r4_label_in_heading_passes(tmp_path, ledgers):
    body = (
        "\\section{\\unratified{Evidence assembly}}\n"
        "The evidence was assembled in one pass.\n"
        f"See \\texttt{{{_rel(EVIDENCE)}}}.\n"
    )
    assert check_labels(_section(tmp_path, "audit", body), ledgers) == []


def test_r4_label_in_first_sentence_passes(tmp_path, ledgers):
    body = (
        "\\section{Evidence assembly}\n"
        "\\unratified{These findings are drafted.} The evidence was assembled in one pass.\n"
        f"See \\texttt{{{_rel(EVIDENCE)}}}.\n"
    )
    assert check_labels(_section(tmp_path, "audit", body), ledgers) == []


def test_r4_label_only_later_in_section_fails(tmp_path, ledgers):
    body = (
        "\\section{Evidence assembly}\n"
        "The evidence was assembled in one pass. A second sentence follows.\n"
        f"See \\texttt{{{_rel(EVIDENCE)}}}. \\unratified{{too late}}\n"
    )
    assert check_labels(_section(tmp_path, "audit", body), ledgers)


def test_r4_ledger_macro_citation_is_recognised(tmp_path, ledgers):
    lg = next(x for x in ledgers if x.path.name == EVIDENCE.name)
    body = "\\section{Evidence}\nThe evidence was assembled.\n\\ledger{" + lg.slug + "}\n"
    assert check_labels(_section(tmp_path, "audit", body), ledgers)


@pytest.mark.parametrize("path", OCT1_LEDGERS, ids=lambda p: p.name)
def test_r4_oct1_section_without_exploratory_fails(tmp_path, ledgers, path):
    body = (
        "\\section{\\unratified{OCT1}}\n"
        "A second transporter was adjudicated.\n"
        f"See \\texttt{{{_rel(path)}}}.\n"
    )
    findings = check_labels(_section(tmp_path, "exploratory", body), ledgers)
    assert any(f.path.endswith("sections/exploratory.tex") for f in findings)


def test_r4_oct1_section_labelled_exploratory_and_unratified_passes(tmp_path, ledgers):
    body = (
        "\\section{Exploratory: OCT1 \\unratified{(drafted)}}\n"
        "A second transporter was adjudicated.\n"
        + "".join(f"See \\texttt{{{_rel(p)}}}.\n" for p in OCT1_LEDGERS)
    )
    assert check_labels(_section(tmp_path, "exploratory", body), ledgers) == []


def test_r4_oct1_exploratory_word_alone_is_not_a_ratification_label(tmp_path, ledgers):
    body = (
        "\\section{Exploratory: OCT1}\n"
        "A second transporter was adjudicated.\n"
        f"See \\texttt{{{_rel(OCT1_LEDGERS[0])}}}.\n"
    )
    assert check_labels(_section(tmp_path, "exploratory", body), ledgers)


def test_r4_section_citing_no_ledger_needs_no_label(tmp_path, ledgers):
    body = "\\section{Method}\nNo coding agent authors a biological value.\n"
    assert check_labels(_section(tmp_path, "method", body), ledgers) == []


def test_r4_real_paper_passes_the_label_check(ledgers):
    exploratory = PAPER / "sections" / "exploratory.tex"
    assert exploratory.is_file()
    head = exploratory.read_text()[:600].lower()
    assert "exploratory" in head
    assert check_labels(PAPER, ledgers) == []
