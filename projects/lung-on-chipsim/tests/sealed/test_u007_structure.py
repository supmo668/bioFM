"""U-007 (R7): structure check.

Spec (revised 2026-12-08, decision card 85fa7539, approvals row 6): a limitations section stating
zero simulation, fit and evaluation runs (via their claim macros; all three zero at build time),
and that every regulatory P-gp determination is Caco-2 or transfected-cell (intestinal,
off-tissue); a scope statement limiting the claim to the literature, the FDA review documents and
the method, not lung P-gp biology. A&D §4.5, §6.7; PLAN step 8.
"""

from __future__ import annotations

import re

import pytest
from conftest import MODULE, PAPER, bare_macro, write

from chipsim.paper.checks import check_structure
from chipsim.paper.claims import build_manifest
from chipsim.paper.render import macro_name

pytestmark = pytest.mark.v2r_category("paper/structure")

RUN_KEYS = ("simulation_runs", "fit_runs", "evaluation_runs")


def _m(key):
    return bare_macro(macro_name(key))


def _runs_sentence(keys=RUN_KEYS):
    parts = [_m(k) for k in keys]
    return "This work reports " + ", ".join(parts) + ".\n"


OFF_TISSUE = (
    "Every regulatory P-gp determination in the FDA review documents was made in Caco-2 or "
    "transfected cells: intestinal, off-tissue, and not lung.\n"
)
SCOPE = (
    "\\paragraph{Scope.} The claim of this paper concerns the literature, the FDA review documents "
    "and the method. It is not a claim about lung P-gp biology.\n"
)


def _paper(tmp_path, *, limitations: str | None, scope: str | None = SCOPE):
    write(
        tmp_path / "paper.tex",
        "\\documentclass{article}\n\\begin{document}\n"
        "\\input{sections/introduction}\n\\input{sections/limitations}\n\\end{document}\n",
    )
    write(
        tmp_path / "sections" / "introduction.tex",
        "\\section{Introduction}\n" + (scope or "Intro.\n"),
    )
    if limitations is not None:
        write(tmp_path / "sections" / "limitations.tex", limitations)
    return tmp_path


def _limitations(runs=True, off_tissue=True, runs_text=None):
    body = "\\section{Limitations}\n"
    if runs:
        body += runs_text if runs_text is not None else _runs_sentence()
    if off_tissue:
        body += OFF_TISSUE
    return body


def test_r7_run_counts_are_zero_at_build_time():
    manifest = build_manifest(MODULE)
    for k in RUN_KEYS:
        assert manifest.get(k).value == 0, k


def test_r7_complete_structure_passes(tmp_path):
    assert check_structure(_paper(tmp_path, limitations=_limitations())) == []


def test_r7_missing_limitations_section_fails(tmp_path):
    findings = check_structure(_paper(tmp_path, limitations=None))
    assert findings
    assert any("limitation" in (f.message + f.path).lower() for f in findings)


@pytest.mark.parametrize("missing", RUN_KEYS)
def test_r7_each_run_count_macro_is_required(tmp_path, missing):
    present = tuple(k for k in RUN_KEYS if k != missing)
    lim = _limitations(runs_text=_runs_sentence(present))
    findings = check_structure(_paper(tmp_path, limitations=lim))
    assert findings, f"limitations without {missing} must fail"


def test_r7_literal_zero_instead_of_macros_fails(tmp_path):
    lim = _limitations(
        runs_text="This work reports 0 simulation runs, 0 fit runs and 0 evaluation runs.\n"
    )
    assert check_structure(_paper(tmp_path, limitations=lim))


def test_r7_off_tissue_statement_is_required(tmp_path):
    findings = check_structure(_paper(tmp_path, limitations=_limitations(off_tissue=False)))
    assert findings


def test_r7_off_tissue_statement_must_name_both_assay_classes(tmp_path):
    partial = "Every regulatory P-gp determination was made in Caco-2 cells, off-tissue.\n"
    lim = _limitations(off_tissue=False) + partial
    assert check_structure(_paper(tmp_path, limitations=lim))


def test_r7_scope_statement_is_required(tmp_path):
    findings = check_structure(_paper(tmp_path, limitations=_limitations(), scope=None))
    assert findings


def test_r7_scope_that_omits_lung_biology_as_not_claimed_fails(tmp_path):
    weak = "\\paragraph{Scope.} The claim concerns the literature, the FDA review documents and the method.\n"
    assert check_structure(_paper(tmp_path, limitations=_limitations(), scope=weak))


def test_r7_findings_name_the_structure_check(tmp_path):
    findings = check_structure(_paper(tmp_path, limitations=None, scope=None))
    assert findings and all(f.check and f.message for f in findings)


# --- the real manuscript ----------------------------------------------------------------------


def test_r7_real_limitations_states_the_three_run_counts_by_macro():
    text = (PAPER / "sections" / "limitations.tex").read_text()
    for k in RUN_KEYS:
        assert re.search(re.escape(_m(k)) + r"(?![A-Za-z])", text), k


def test_r7_real_limitations_states_regulatory_determinations_off_tissue():
    text = (PAPER / "sections" / "limitations.tex").read_text()
    assert "Caco-2" in text
    assert re.search(r"transfected", text, re.IGNORECASE)
    assert re.search(r"off-tissue", text, re.IGNORECASE)


def test_r7_real_scope_statement_names_literature_fda_method_and_not_lung():
    text = " ".join(p.read_text() for p in sorted((PAPER / "sections").glob("*.tex")))
    assert re.search(r"scope", text, re.IGNORECASE)
    assert re.search(r"literature", text, re.IGNORECASE)
    assert re.search(r"FDA", text)
    assert re.search(r"method", text, re.IGNORECASE)
    assert re.search(r"lung", text, re.IGNORECASE)


def test_r7_real_paper_passes_the_structure_check():
    assert check_structure(PAPER) == []
