"""U-004 (R3): forbidden-content check over the paper tree.

Spec: A&D §4.3: over every text file in ``paper/`` (generated ones included): InChIKey shape,
DrugBank accession ``DB\\d{5}`` and any ``claude.ai/`` URL, each named by file and line. Binary files
are refused, not skipped. PLAN step 3. Forbidden-shaped strings are built at run time
(``conftest.fake_*``); none is a real identifier.
"""

from __future__ import annotations

import pytest
from conftest import PAPER, fake_artifact_url, fake_db_accession, fake_inchikey, write

from chipsim.paper.checks import check_content

pytestmark = pytest.mark.v2r_category("paper/content")


def _clean(tmp_path):
    write(
        tmp_path / "paper.tex",
        "\\documentclass{article}\n\\begin{document}\nHello.\n\\end{document}\n",
    )
    write(tmp_path / "sections" / "method.tex", "\\section{Method}\nNo identifiers here.\n")
    return tmp_path


def _hits(findings, rel, line):
    return [f for f in findings if f.path.replace("\\", "/").endswith(rel) and f.line == line]


def test_r3_clean_tree_has_no_findings(tmp_path):
    assert check_content(_clean(tmp_path)) == []


@pytest.mark.parametrize(
    "make", [fake_inchikey, fake_db_accession, fake_artifact_url], ids=["inchikey", "db", "claude"]
)
def test_r3_forbidden_string_in_a_section_fails_with_file_and_line(tmp_path, make):
    p = _clean(tmp_path)
    write(p / "sections" / "results.tex", f"\\section{{Results}}\nline two\nhere: {make()} end\n")
    findings = check_content(p)
    assert _hits(findings, "sections/results.tex", 3), findings


@pytest.mark.parametrize(
    "make", [fake_inchikey, fake_db_accession, fake_artifact_url], ids=["inchikey", "db", "claude"]
)
def test_r3_generated_files_are_scanned_too(tmp_path, make):
    p = _clean(tmp_path)
    write(p / "tables" / "evidence_bars.tex", f"% generated\n{make()} & x \\\\\n")
    assert _hits(check_content(p), "tables/evidence_bars.tex", 2)


def test_r3_bibliography_and_data_files_are_scanned(tmp_path):
    p = _clean(tmp_path)
    write(p / "references.bib", f"@misc{{a,\n  note = {{{fake_db_accession()}}},\n}}\n")
    write(p / "data" / "claims.json", f'{{\n  "x": "{fake_inchikey()}"\n}}\n')
    findings = check_content(p)
    assert _hits(findings, "references.bib", 2)
    assert _hits(findings, "data/claims.json", 2)


def test_r3_claude_url_without_artifact_path_is_still_forbidden(tmp_path):
    p = _clean(tmp_path)
    write(p / "README.md", "see https://" + "claude" + ".ai/chat/x\n")
    assert _hits(check_content(p), "README.md", 1)


def test_r3_each_occurrence_is_reported(tmp_path):
    p = _clean(tmp_path)
    write(p / "sections" / "audit.tex", f"{fake_inchikey()}\nok\n{fake_db_accession()}\n")
    findings = check_content(p)
    assert _hits(findings, "sections/audit.tex", 1)
    assert _hits(findings, "sections/audit.tex", 3)


def test_r3_near_misses_are_not_findings(tmp_path):
    p = _clean(tmp_path)
    near = (
        "DB"
        + "1234 is four digits\n"  # not DB + five digits
        + "Q" * 13
        + "-"
        + "Z" * 10
        + "-X short first block\n"
        + "lower "
        + "q" * 14
        + "-"
        + "z" * 10
        + "-x\n"
        + "https://example.ai/claude\n"
    )
    write(p / "sections" / "introduction.tex", near)
    assert check_content(p) == []


def test_r3_binary_file_is_refused_not_skipped(tmp_path):
    p = _clean(tmp_path)
    (p / "figures").mkdir()
    (p / "figures" / "blob.bin").write_bytes(b"\x00\x01\x02binary\x00\xff")
    findings = check_content(p)
    assert any(f.path.replace("\\", "/").endswith("figures/blob.bin") for f in findings)


def test_r3_findings_carry_check_name_and_message(tmp_path):
    p = _clean(tmp_path)
    write(p / "sections" / "x.tex", fake_inchikey() + "\n")
    findings = check_content(p)
    assert findings and all(f.check and f.message for f in findings)


def test_r3_real_paper_tree_is_clean():
    assert (PAPER / "paper.tex").is_file()
    assert check_content(PAPER) == []
