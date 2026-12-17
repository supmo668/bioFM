"""R2 revision: `check.py changes` (and `all`) against T2.1-T2.3 and CR6, CR10.

Spec only: AND.md Data & state (`review_report.yaml`, `change_list.yaml`: "Every `finding` exists in the report;
every `fixed` finding is referenced by a change; each commit is one finding's fix"), Per-requirement spec R2
(T2.1, T2.2, T2.3), contract readings CR6 (an out_of_scope finding with a ticket meets T2.1) and CR10 (the
reproduction-test rules are T2.2/T2.3 rules: `check.py all` fails when one is broken; which subcommand reports
it is not fixed). The CTO's CONA-197 brief names `check.py changes` as the subcommand of T2.1 to T2.3.

Fixture conventions (readings, stated so a failure can be traced to one of them):

- Every manuscript edit is a real commit after tag v0.6.3 in the fixture repository; the deliverables are
  written after the commits (left uncommitted) unless a test says otherwise.
- A change's `files` names each file in its project-relative form (`paper/paper.tex`, as T2.3 writes the
  manuscript source) and in its repo-relative form; AND.md does not fix the base of a `files` path.
- A breach is asserted on `check.py all` only: AND.md fixes that `all` fails (C9, CR10), not which subcommand
  reports each rule (the review_report.yaml side of T2.1 may be `review`'s). A valid set is asserted to pass
  both `changes` and `all`.
"""

from __future__ import annotations

import pytest

from prs_helpers import (
    REPRO_TESTS,
    assert_fails,
    assert_passes,
    finding,
    valid_review,
)

pytestmark = pytest.mark.v2r_category("peer-review-changes")

BOTH = ["changes", "all"]
NUMBERS = "tests/test_fill_v060_numbers.py"
EXPLORATORY = "tests/test_fill_v060_exploratory.py"

# AND.md T2.3: the manuscript source, one file under each entry.
MANUSCRIPT_SOURCE = [
    "paper/paper.tex",
    "paper/sections/introduction.tex",
    "paper/sections/discussion.tex",
    "paper/references.bib",
    "paper/figures/fig_calibration.pdf",
    "paper/tables/table_results.tex",
]
# AND.md T2.3: "Every other path is outside this rule by name" (the generated files and PREREGISTRATION.md
# are the lock check's, T2.4, and are not edited here).
OUTSIDE_RULE = [
    "paper/peer_review/notes.md",
    "paper/SUBMISSION.md",
    "paper/README.md",
    "paper/arxiv.toml",
    "paper/data/extra.csv",
    "scripts/publish/submit_to_venues.py",
    "tests/test_publish_deposit.py",
]


def get(data, fid):
    return next(f for f in data["findings"] if f["id"] == fid)


def resolved_review(**fixed: list[str]) -> dict:
    """End-of-phase-3 report: no blocking or major finding open. F01 (blocking) not_changed with its accepted row,
    F02 (major) fixed by CH01, F05 (major) out_of_scope with a ticket; F03, F04 minor and open. ``fixed`` maps more
    finding ids to their change ids."""
    data = valid_review()
    get(data, "F01").update(status="not_changed", reason="locked generator output", accepted_row=12)
    get(data, "F02").update(status="fixed", change_ids=["CH01"])
    for fid, ids in fixed.items():
        get(data, fid).update(status="fixed", change_ids=ids)
    return data


def edit(repo, rel: str, text: str | None = None, message: str | None = None) -> str:
    """Commit one edit to the project-relative file ``rel``; return the commit sha."""
    edit.n += 1
    repo.write_project(rel, text if text is not None else f"% revision {edit.n} after v0.6.3: {rel}\n")
    return repo.commit(message or f"edit {rel}")


edit.n = 0


def entry(cid: str, fid: str, files: list[str], sha: str) -> dict:
    names = []
    for rel in files:
        names += [rel, f"projects/perturb-seq-eval/{rel}"]
    return {"id": cid, "finding": fid, "location": "sec. 4.2, para 3", "files": names, "commit": sha,
            "before": "old wording", "after": "new wording"}


def write(repo, review: dict, changes: list[dict], base: str = "v0.6.3") -> None:
    repo.write_yaml("review_report.yaml", review)
    repo.write_yaml("change_list.yaml", {"base": base, "changes": changes})


def baseline(repo) -> list[dict]:
    """CH01: a commit to paper/paper.tex fixing F02 (the change resolved_review() refers to)."""
    return [entry("CH01", "F02", ["paper/paper.tex"], edit(repo, "paper/paper.tex"))]


# ------------------------------------------------------------------ positive controls
@pytest.mark.parametrize("cmd", BOTH)
def test_t2_valid_change_list_passes(repo, cmd):
    """T2.1-T2.3: a resolved report and one change, its commit touching only the file it names, passes."""
    write(repo, resolved_review(), baseline(repo))
    assert_passes(repo.check(cmd))


def test_t2_several_changes_pass(repo):
    """T2.3: one change per finding, each commit touching only its named files, in any manuscript-source path."""
    changes = baseline(repo)
    repo.write_project("paper/sections/introduction.tex", "% F03 fix\n")
    repo.write_project("paper/references.bib", "% F03 fix\n")
    changes.append(entry("CH02", "F03", ["paper/sections/introduction.tex", "paper/references.bib"],
                         repo.commit("fix F03")))
    changes.append(entry("CH03", "F04", ["paper/tables/table_results.tex"],
                         edit(repo, "paper/tables/table_results.tex")))
    write(repo, resolved_review(F03=["CH02"], F04=["CH03"]), changes)
    assert_passes(repo.check("changes"))
    assert_passes(repo.check("all"))


# ------------------------------------------------------------------ T2.1 and CR6
@pytest.mark.parametrize("fid", ["F01", "F02"])
def test_t2_1_blocking_or_major_left_open_fails(repo, fid):
    """T2.1: no blocking (F01) or major (F02) finding is `open` at the end of phase 3."""
    data = resolved_review(F03=["CH01"])          # CH01 fixes F03, so F01 and F02 are free to be left open
    get(data, fid).update(status="open")
    for key in ("change_ids", "reason", "accepted_row"):
        get(data, fid).pop(key, None)
    changes = [entry("CH01", "F03", ["paper/paper.tex"], edit(repo, "paper/paper.tex"))]
    if fid == "F01":
        get(data, "F02").update(status="not_changed", reason="the claim is already hedged")
        get(data, "F02").pop("change_ids")
    write(repo, data, changes)
    assert_fails(repo.check("all"))


def test_t2_1_minor_left_open_passes(repo):
    """T2.1 binds blocking and major findings only: the open minor findings F03 and F04 pass."""
    write(repo, resolved_review(), baseline(repo))
    assert_passes(repo.check("changes"))


def test_t2_1_major_not_changed_with_reason_passes(repo):
    """T2.1: a major finding may end `not_changed` with a `reason` (accepted_row binds blocking only)."""
    data = resolved_review()
    data["findings"].append(finding("F06", "statistics", "major", "not_changed",
                                    reason="the sentence already states the limit"))
    write(repo, data, baseline(repo))
    assert_passes(repo.check("changes"))


def test_t2_1_major_not_changed_without_reason_fails(repo):
    """T2.1: `not_changed` comes with a `reason`."""
    data = resolved_review()
    data["findings"].append(finding("F06", "statistics", "major", "not_changed"))
    write(repo, data, baseline(repo))
    assert_fails(repo.check("all"))


@pytest.mark.parametrize("severity", ["blocking", "major"])
def test_cr6_out_of_scope_with_ticket_meets_t2_1(repo, severity):
    """CR6: a blocking or major finding sent out_of_scope with a ticket is not open: no change_ids, no reason."""
    data = resolved_review()
    data["findings"].append(finding("F06", "statistics", severity, "out_of_scope", ticket="CONA-171"))
    write(repo, data, baseline(repo))
    assert_passes(repo.check("changes"))
    assert_passes(repo.check("all"))


@pytest.mark.parametrize("severity", ["blocking", "major"])
def test_cr6_out_of_scope_without_ticket_fails(repo, severity):
    """CR6: T2.1 still fails on a blocking or major out_of_scope finding with no ticket."""
    data = resolved_review()
    data["findings"].append(finding("F06", "statistics", severity, "out_of_scope"))
    write(repo, data, baseline(repo))
    assert_fails(repo.check("all"))


# ------------------------------------------------------------------ T2.3: each change names its fields
@pytest.mark.parametrize("field", ["location", "finding", "files", "commit"])
def test_t2_3_change_missing_field_fails(repo, field):
    """T2.3: every change names a location, a finding, its files and its commit."""
    changes = baseline(repo)
    del changes[0][field]
    write(repo, resolved_review(), changes)
    assert_fails(repo.check("all"))


@pytest.mark.parametrize("field,empty", [("location", ""), ("finding", ""), ("files", []), ("commit", "")])
def test_t2_3_change_empty_field_fails(repo, field, empty):
    """T2.3: an empty location, finding, file list or commit names nothing."""
    changes = baseline(repo)
    changes[0][field] = empty
    write(repo, resolved_review(), changes)
    assert_fails(repo.check("changes"))


def test_t2_3_change_for_unknown_finding_fails(repo):
    """Data & state: every change's `finding` exists in the report (F99 does not)."""
    changes = baseline(repo)
    changes.append(entry("CH02", "F99", ["paper/references.bib"], edit(repo, "paper/references.bib")))
    write(repo, resolved_review(), changes)
    assert_fails(repo.check("all"))


def test_t2_3_fixed_finding_without_change_fails(repo):
    """Data & state: every `fixed` finding is referenced by a change; F03 is fixed and no change names it."""
    write(repo, resolved_review(F03=["CH02"]), baseline(repo))
    assert_fails(repo.check("all"))


def test_t2_3_one_commit_for_two_findings_fails(repo):
    """Data & state: each commit is one finding's fix; one commit listed for F02 and for F03 fails."""
    sha = edit(repo, "paper/paper.tex")
    changes = [entry("CH01", "F02", ["paper/paper.tex"], sha), entry("CH02", "F03", ["paper/paper.tex"], sha)]
    write(repo, resolved_review(F03=["CH02"]), changes)
    assert_fails(repo.check("changes"))


def test_schema_change_list_base_is_v063(repo):
    """Data & state: `change_list.yaml` has `base: v0.6.3`; another base fails."""
    write(repo, resolved_review(), baseline(repo), base="v0.6.2")
    assert_fails(repo.check("changes"))


# ------------------------------------------------------------------ T2.3: every manuscript commit is listed
@pytest.mark.parametrize("rel", MANUSCRIPT_SOURCE)
def test_t2_3_unlisted_manuscript_commit_fails(repo, rel):
    """T2.3: every commit in v0.6.3..HEAD that touches the manuscript source is listed in a change."""
    changes = baseline(repo)
    edit(repo, rel, message=f"unlisted edit of {rel}")
    write(repo, resolved_review(), changes)
    assert_fails(repo.check("all"))


@pytest.mark.parametrize("rel", [NUMBERS, EXPLORATORY])
def test_t2_3_unlisted_reproduction_test_commit_fails(repo, rel):
    """T2.2/T2.3, CR10: a change to a reproduction test file needs its own change entry (asserts kept)."""
    changes = baseline(repo)
    edit(repo, rel, REPRO_TESTS[rel].replace("==", " == "), message=f"unlisted edit of {rel}")
    write(repo, resolved_review(), changes)
    assert_fails(repo.check("all"))


@pytest.mark.parametrize("rel", OUTSIDE_RULE)
def test_t2_3_unlisted_commit_outside_manuscript_source_passes(repo, rel):
    """T2.3: a commit touching only a path outside the manuscript source needs no change ("outside this rule by
    name"; the three real post-archive commits touch only paper/SUBMISSION.md and pass)."""
    changes = baseline(repo)
    edit(repo, rel, "edited after v0.6.3\n", message=f"edit {rel}")
    write(repo, resolved_review(), changes)
    assert_passes(repo.check("changes"))
    assert_passes(repo.check("all"))


def test_t2_3_committed_deliverables_need_no_change(repo):
    """T2.3: `paper/peer_review/` (the deliverables) is outside the rule: a commit of the deliverables passes."""
    changes = baseline(repo)
    write(repo, resolved_review(), changes)
    repo.commit("deliverables: review report and change list")
    assert_passes(repo.check("changes"))
    assert_passes(repo.check("all"))


# ------------------------------------------------------------------ T2.3: a listed commit touches only its files
def test_t2_3_listed_commit_touching_unnamed_manuscript_file_fails(repo):
    """T2.3: a listed commit touches only the files its entry names; this one also edits references.bib."""
    repo.write_project("paper/paper.tex", "% F02 fix\n")
    repo.write_project("paper/references.bib", "% slipped into the same commit\n")
    sha = repo.commit("fix F02, plus an unnamed edit")
    write(repo, resolved_review(), [entry("CH01", "F02", ["paper/paper.tex"], sha)])
    assert_fails(repo.check("all"))


@pytest.mark.parametrize("rel", ["paper/peer_review/review_report.yaml", "paper/SUBMISSION.md", "paper/README.md"])
def test_t2_3_listed_commit_also_touching_outside_path_passes(repo, rel):
    """T2.3: a path outside the manuscript source is "outside this rule by name", so a listed commit that also
    touches one (a deliverable under paper/peer_review/, SUBMISSION.md, README.md) still touches only its
    entry's files as far as the rule goes."""
    repo.write_project("paper/paper.tex", "% F02 fix\n")
    repo.write_project(rel, "written in the same commit as the fix\n")
    sha = repo.commit("fix F02 and update a file outside the manuscript source")
    write(repo, resolved_review(), [entry("CH01", "F02", ["paper/paper.tex"], sha)])
    assert_passes(repo.check("changes"))
    assert_passes(repo.check("all"))


# ------------------------------------------------------------------ T2.2: the reproduction test files (CR10)
def _listed_test_edit(repo, rel: str, text: str) -> list[dict]:
    changes = baseline(repo)
    changes.append(entry("CH02", "F03", [rel], edit(repo, rel, text)))
    return changes


@pytest.mark.parametrize("rel", [NUMBERS, EXPLORATORY])
def test_t2_2_listed_test_edit_changing_expected_string_passes(repo, rel):
    """T2.2: R2 may change an expected string in a reproduction test, with its own change entry, asserts kept."""
    changes = _listed_test_edit(repo, rel, REPRO_TESTS[rel].replace("1 == 1", "3 == 3").replace("'a' == 'a'",
                                                                                                "'b' == 'b'"))
    write(repo, resolved_review(F03=["CH02"]), changes)
    assert_passes(repo.check("all"))


def test_t2_2_listed_test_edit_adding_assert_passes(repo):
    """T2.2: more `assert` statements than at v0.6.3 is not fewer."""
    text = "def test_exploratory():\n    assert 'a' == 'a'\n    assert 'b' == 'b'\n"
    write(repo, resolved_review(F03=["CH02"]), _listed_test_edit(repo, EXPLORATORY, text))
    assert_passes(repo.check("all"))


def test_t2_2_listed_test_edit_dropping_assert_fails(repo):
    """T2.2: no test function has fewer `assert` statements than at v0.6.3 (test_numbers: 2 -> 1)."""
    text = "def test_numbers():\n    assert 1 == 1\n"
    write(repo, resolved_review(F03=["CH02"]), _listed_test_edit(repo, NUMBERS, text))
    assert_fails(repo.check("all"))


def test_t2_2_assert_moved_to_comment_fails(repo):
    """T2.2: C9 counts `assert` statements, not the word: an assert turned into a comment is one fewer."""
    text = "def test_numbers():\n    assert 1 == 1\n    # assert 2 == 2\n"
    write(repo, resolved_review(F03=["CH02"]), _listed_test_edit(repo, NUMBERS, text))
    assert_fails(repo.check("all"))


def test_t2_2_assert_count_is_per_function(repo):
    """T2.2: the count is per test function: an assert moved from test_numbers to a new function still fails."""
    text = ("def test_numbers():\n    assert 1 == 1\n\n\n"
            "def test_numbers_more():\n    assert 2 == 2\n    assert 4 == 4\n")
    write(repo, resolved_review(F03=["CH02"]), _listed_test_edit(repo, NUMBERS, text))
    assert_fails(repo.check("all"))


def test_t2_2_unparseable_test_file_fails(repo):
    """CR10: a reproduction test file that cannot be parsed as Python fails."""
    text = "def test_numbers(:\n    assert 1 == 1\n    assert 2 == 2\n"
    write(repo, resolved_review(F03=["CH02"]), _listed_test_edit(repo, NUMBERS, text))
    assert_fails(repo.check("all"))
