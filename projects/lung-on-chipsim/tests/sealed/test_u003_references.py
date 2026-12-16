"""U-003 (R2): reference check.

Spec: A&D §4.2: every ``references.bib`` entry has a ``doi`` field; that DOI (case-folded,
``https://doi.org/`` stripped) occurs in one of ``EVIDENCE_FILES``; every ``\\cite`` key used has an
entry. PLAN step 7. DOIs used here are read from the tracked evidence files at test time.
"""

from __future__ import annotations

import re

import pytest
from conftest import PAPER, REPO, write

from chipsim.paper.checks import EVIDENCE_FILES, check_references

pytestmark = pytest.mark.v2r_category("paper/references")

_DOI = re.compile(r"10\.\d{4,9}/[^\s\"',;|)\]}]+")


def _doi_from(rel: str) -> str:
    m = _DOI.search((REPO / rel).read_text())
    assert m, f"no DOI in {rel}"
    return m.group(0).rstrip(".")


@pytest.fixture(scope="module")
def roster_doi() -> str:
    return _doi_from("projects/lung-on-chipsim/configs/poc_compounds.yaml")


@pytest.fixture(scope="module")
def approvals_doi() -> str:
    return _doi_from("workstreams/lung-on-chipsim/approvals.md")


def _bib(*entries: tuple[str, str | None]) -> str:
    out = []
    for key, doi in entries:
        fields = "  title = {A sealed probe entry},\n  year = {2020},\n"
        if doi is not None:
            fields += f"  doi = {{{doi}}},\n"
        out.append(f"@article{{{key},\n{fields}}}\n")
    return "\n".join(out)


def _paper(tmp_path, bib: str, cites: list[str]):
    write(tmp_path / "references.bib", bib)
    body = "\\section{Introduction}\n" + "".join(f"See \\cite{{{k}}}.\n" for k in cites)
    write(tmp_path / "sections" / "introduction.tex", body)
    write(
        tmp_path / "paper.tex",
        "\\documentclass{article}\n\\begin{document}\n"
        "\\input{sections/introduction}\n\\bibliography{references}\n\\end{document}\n",
    )
    return tmp_path


def test_r2_evidence_set_is_the_two_configs_and_approvals():
    assert set(EVIDENCE_FILES) == {
        "projects/lung-on-chipsim/configs/poc_compounds.yaml",
        "projects/lung-on-chipsim/configs/pgp_adjudication.csv",
        "workstreams/lung-on-chipsim/approvals.md",
    }


def test_r2_entries_with_evidence_dois_and_resolved_cites_pass(tmp_path, roster_doi, approvals_doi):
    p = _paper(
        tmp_path,
        _bib(("roster2020", roster_doi), ("method2021", approvals_doi)),
        ["roster2020", "method2021"],
    )
    assert check_references(p, REPO) == []


def test_r2_doi_is_case_folded_and_resolver_prefix_stripped(tmp_path, roster_doi):
    doi = "https://doi.org/" + roster_doi.upper()
    p = _paper(tmp_path, _bib(("roster2020", doi)), ["roster2020"])
    assert check_references(p, REPO) == []


def test_r2_entry_without_doi_fails_naming_the_key(tmp_path, roster_doi):
    p = _paper(tmp_path, _bib(("ok2020", roster_doi), ("nodoi2019", None)), ["ok2020", "nodoi2019"])
    findings = check_references(p, REPO)
    assert findings
    assert any("nodoi2019" in f.message for f in findings)


def test_r2_doi_absent_from_evidence_files_fails(tmp_path):
    fake = "10.99999/sealed.probe.not-in-evidence"
    for rel in EVIDENCE_FILES:
        assert fake not in (REPO / rel).read_text().lower()
    p = _paper(tmp_path, _bib(("ghost2018", fake)), ["ghost2018"])
    findings = check_references(p, REPO)
    assert findings
    assert any("ghost2018" in f.message or fake in f.message.lower() for f in findings)


def test_r2_cited_key_without_entry_fails_naming_key_and_file(tmp_path, roster_doi):
    p = _paper(tmp_path, _bib(("roster2020", roster_doi)), ["roster2020", "missing2017"])
    findings = check_references(p, REPO)
    hit = [f for f in findings if "missing2017" in f.message]
    assert hit
    assert any(f.path.endswith("introduction.tex") for f in hit)


def test_r2_multi_key_cite_resolves_every_key(tmp_path, roster_doi):
    write(tmp_path / "references.bib", _bib(("roster2020", roster_doi)))
    write(
        tmp_path / "sections" / "introduction.tex",
        "\\section{Introduction}\nSee \\cite{roster2020, absent2016}.\n",
    )
    findings = check_references(tmp_path, REPO)
    assert any("absent2016" in f.message for f in findings)
    assert not any("roster2020" in f.message for f in findings)


def test_r2_a_doi_only_in_a_staged_ledger_is_not_evidence(tmp_path):
    """Q2: ledger DOIs do not count; only EVIDENCE_FILES do."""
    ledger_dir = REPO / "workstreams" / "lung-on-chipsim" / "findings-staging"
    evidence = " ".join((REPO / r).read_text().lower() for r in EVIDENCE_FILES)
    only_ledger = None
    for ledger in sorted(ledger_dir.glob("*.md")):
        for m in _DOI.finditer(ledger.read_text()):
            doi = m.group(0).rstrip(".").lower()
            if doi not in evidence:
                only_ledger = doi
                break
        if only_ledger:
            break
    if only_ledger is None:
        pytest.skip("every ledger DOI also occurs in an evidence file")
    p = _paper(tmp_path, _bib(("ledgeronly2020", only_ledger)), ["ledgeronly2020"])
    assert check_references(p, REPO)


def test_r2_real_bibliography_exists_and_passes():
    bib = PAPER / "references.bib"
    assert bib.is_file()
    entries = re.findall(r"@\w+\s*\{", bib.read_text())
    assert entries, "references.bib holds no entry"
    assert check_references(PAPER, REPO) == []
