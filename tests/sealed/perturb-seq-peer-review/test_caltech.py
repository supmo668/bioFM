"""R6 Caltech paper left out: `check.py caltech` against T6.1 and T6.2.

Spec: AND.md Per-requirement spec R6 (T6.1, T6.2), Invariants ("the only tracked paper and the only
manuscript any review, change, package or preprint file names is the Perturb-seq paper"); PLAN 1.3 Test
first (a second tracked paper fails; a review whose subject is another manuscript fails; a board capture under
PR/evidence/ listing a Caltech member passes; approvals without row 6 fails).
"""

from __future__ import annotations

import pytest

from prs_helpers import (
    ROW_6,
    approvals_text,
    assert_fails,
    assert_passes,
    valid_citations,
    valid_review,
)

pytestmark = pytest.mark.v2r_category("peer-review-caltech")

CALTECH_PAPER = {
    "key": "caltech-paper",
    "title": "A Caltech manuscript on single-cell perturbation screens",
    "dois": ["10.1101/2026.10.01.123456"],
}


def write_all(repo, *, review=None, citations=None):
    repo.write_yaml("review_report.yaml", review if review is not None else valid_review())
    repo.write_yaml("citations.yaml", citations if citations is not None else valid_citations())


def test_t6_valid_files_pass(repo):
    """T6.1 + T6.2: row 6 with its date and card id; only the Perturb-seq paper tracked and reviewed."""
    write_all(repo)
    assert_passes(repo.check("caltech"))


def test_t6_1_empty_pr_dir_with_row_6_passes(repo):
    """T6.1: with row 6 in the approvals log and nothing to scan, the check passes."""
    assert_passes(repo.check("caltech"))


def test_t6_1_approvals_without_row_6_fails(repo):
    """T6.1: approvals without row 6 fails."""
    repo.approvals.write_text(approvals_text(row6=None), encoding="utf-8")
    write_all(repo)
    assert_fails(repo.check("caltech"))


def test_t6_1_row_6_without_card_id_fails(repo):
    """T6.1: row 6 exists with its card id (interaction eebb5707); a row 6 without it fails."""
    row = ROW_6.replace("paperclip interaction eebb5707-133c-41a6-b340-e9f9fab9f8e4 on CONA-146",
                        "unconfirmed")
    repo.approvals.write_text(approvals_text(row6=row), encoding="utf-8")
    write_all(repo)
    assert_fails(repo.check("caltech"))


def test_t6_1_row_6_without_date_fails(repo):
    """T6.1: row 6 exists with its date."""
    row = ROW_6.replace("| 6 | 2026-12-15 |", "| 6 |  |")
    repo.approvals.write_text(approvals_text(row6=row), encoding="utf-8")
    write_all(repo)
    assert_fails(repo.check("caltech"))


def test_t6_1_missing_approvals_log_fails(repo):
    """T6.1: no approvals log means no row 6."""
    repo.approvals.unlink()
    write_all(repo)
    assert_fails(repo.check("caltech"))


def test_t6_2_second_tracked_paper_fails(repo):
    """T6.2: citations.yaml tracks only the Perturb-seq paper; a second tracked paper fails."""
    cit = valid_citations()
    cit["tracked"].append(CALTECH_PAPER)
    write_all(repo, citations=cit)
    assert_fails(repo.check("caltech"))


def test_t6_2_foreign_doi_in_tracked_paper_fails(repo):
    """T6.2: the tracked paper's DOIs are the Perturb-seq paper's only."""
    cit = valid_citations()
    cit["tracked"][0]["dois"].append(CALTECH_PAPER["dois"][0])
    write_all(repo, citations=cit)
    assert_fails(repo.check("caltech"))


def test_t6_2_entry_for_another_paper_fails(repo):
    """T6.2: citation entries are for the Perturb-seq paper only."""
    cit = valid_citations()
    other = dict(cit["entries"][-1])
    other["paper"] = CALTECH_PAPER["key"]
    cit["entries"].append(other)
    write_all(repo, citations=cit)
    assert_fails(repo.check("caltech"))


def test_t6_2_review_of_another_manuscript_fails(repo):
    """T6.2: a review file whose subject is another manuscript fails."""
    rev = valid_review()
    rev["manuscript"] = {"version": "1.0", "tag": "caltech-v1", "doi": CALTECH_PAPER["dois"][0]}
    write_all(repo, review=rev)
    assert_fails(repo.check("caltech"))


def test_t6_2_change_list_for_another_manuscript_fails(repo):
    """T6.2: change_list.yaml names only the Perturb-seq manuscript as its subject."""
    write_all(repo)
    repo.write_yaml("change_list.yaml", {
        "base": "v0.6.3",
        "manuscript": {"title": CALTECH_PAPER["title"], "doi": CALTECH_PAPER["dois"][0]},
        "changes": [],
    })
    assert_fails(repo.check("caltech"))


def test_t6_2_preprint_for_another_manuscript_fails(repo):
    """T6.2: preprint.yaml names only the Perturb-seq manuscript as its subject."""
    write_all(repo)
    repo.write_yaml("preprint.yaml", {
        "server": "Research Square",
        "reason": "fixture",
        "standing_row": 34,
        "archive_version": "1.0",
        "status": "proposed",
        "doi": CALTECH_PAPER["dois"][0],
        "title": CALTECH_PAPER["title"],
    })
    assert_fails(repo.check("caltech"))


def test_t6_2_board_capture_naming_caltech_passes(repo):
    """T6.2: captured venue pages under PR/evidence/ are not scanned; a board page listing Caltech passes."""
    write_all(repo)
    board = repo.pr / "evidence" / "tmlr" / "editorial_board.txt"
    board.parent.mkdir(parents=True, exist_ok=True)
    board.write_text("Action editors\nJane Doe, California Institute of Technology (Caltech)\n"
                     "Caltech paper reviewer pool\n", encoding="utf-8")
    assert_passes(repo.check("caltech"))

