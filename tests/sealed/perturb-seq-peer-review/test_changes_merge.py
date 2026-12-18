"""R2 revision: T2.3 on merge commits in `v0.6.3..HEAD` (CONA-207).

Spec only: AND.md T2.3 ("Every commit in `v0.6.3..HEAD` that touches the manuscript source is listed in a change,
and a listed commit touches only the files its entry names"), CR15 (the touches-only clause counts manuscript-source
paths only) and Data & state (`change_list.yaml`; "each commit is one finding's fix").

AND.md does not say what a merge commit "touches". The reading this suite relies on, stated so a failure can be
traced to it: a merge touches the files its own commit changes beyond what its parents bring, that is, where its
tree differs from the clean merge of its parents. So:

- a clean merge of a branch whose manuscript commits are each listed adds no edit of its own and need not be
  listed;
- a merge whose result edits a manuscript-source file that neither parent's merge gives (an edit made while
  merging, or a conflict resolved to new text) touches that file: it is listed, and its entry names the file.

Every other convention is test_changes.py's (one finding per change, `files` in both project- and repo-relative
form, deliverables written after the commits and left uncommitted). A breach is asserted on `check.py all`.
"""

from __future__ import annotations

import subprocess

import pytest

from prs_helpers import _GIT, assert_fails, assert_passes, clean_env, git
from test_changes import edit, entry, resolved_review, write

pytestmark = pytest.mark.v2r_category("peer-review-changes")


def merge(repo, branch: str, *, extra: dict[str, str] | None = None, resolve: dict[str, str] | None = None) -> str:
    """Merge ``branch`` into the checked-out branch with a merge commit; return its sha.

    ``extra`` maps project-relative paths to text written into the merge commit itself (an edit made while
    merging); ``resolve`` maps conflicted paths to the text they are resolved to."""
    proc = subprocess.run(_GIT + ["merge", "--no-ff", "--no-commit", "-q", branch], cwd=repo.root,
                          capture_output=True, text=True, env=clean_env())
    if resolve is None:
        assert proc.returncode == 0, f"fixture merge was expected to be clean: {proc.stdout}{proc.stderr}"
    else:
        assert proc.returncode != 0, "fixture merge was expected to conflict"
        for rel, text in resolve.items():
            repo.write_project(rel, text)
    for rel, text in (extra or {}).items():
        repo.write_project(rel, text)
    git(repo.root, "add", "-A")
    git(repo.root, "commit", "-q", "--no-edit", "-m", f"Merge branch '{branch}'")
    return git(repo.root, "rev-parse", "HEAD")


def two_branches(repo, *, side_rel: str = "paper/sections/discussion.tex") -> list[dict]:
    """main: CH01 (F02) edits paper/paper.tex. side (from v0.6.3): CH02 (F03) edits ``side_rel``. Both listed.
    Leaves main checked out, not yet merged."""
    git(repo.root, "checkout", "-q", "-b", "side")
    side = entry("CH02", "F03", [side_rel], edit(repo, side_rel, f"% F03 fix on the side branch: {side_rel}\n"))
    git(repo.root, "checkout", "-q", "main")
    main = entry("CH01", "F02", ["paper/paper.tex"], edit(repo, "paper/paper.tex", "% F02 fix on main\n"))
    return [main, side]


# ------------------------------------------------------------------ positive controls
def test_t2_3_clean_merge_of_listed_commits_passes(repo):
    """T2.3: a clean merge adds no manuscript edit of its own; its parents' commits are listed, so it passes."""
    changes = two_branches(repo)
    merge(repo, "side")
    write(repo, resolved_review(F03=["CH02"]), changes)
    assert_passes(repo.check("changes"))
    assert_passes(repo.check("all"))


def test_t2_3_listed_merge_edit_naming_its_file_passes(repo):
    """T2.3: a merge that edits references.bib while merging, listed with an entry that names it, passes."""
    changes = two_branches(repo)
    sha = merge(repo, "side", extra={"paper/references.bib": "% F04 fix made in the merge\n"})
    changes.append(entry("CH03", "F04", ["paper/references.bib"], sha))
    write(repo, resolved_review(F03=["CH02"], F04=["CH03"]), changes)
    assert_passes(repo.check("all"))


def test_t2_3_merge_editing_only_outside_path_passes(repo):
    """T2.3: an edit made while merging to paper/SUBMISSION.md is outside the rule by name; unlisted, it passes."""
    changes = two_branches(repo)
    merge(repo, "side", extra={"paper/SUBMISSION.md": "# Submission notes, edited in the merge\n"})
    write(repo, resolved_review(F03=["CH02"]), changes)
    assert_passes(repo.check("all"))


def test_t2_3_listed_conflict_resolution_passes(repo):
    """T2.3: a conflict on paper.tex resolved to new text, listed with an entry naming paper.tex, passes."""
    changes = two_branches(repo, side_rel="paper/paper.tex")
    sha = merge(repo, "side", resolve={"paper/paper.tex": "% F04: both fixes, reconciled in the merge\n"})
    changes.append(entry("CH03", "F04", ["paper/paper.tex"], sha))
    write(repo, resolved_review(F03=["CH02"], F04=["CH03"]), changes)
    assert_passes(repo.check("all"))


# ------------------------------------------------------------------ breaches
@pytest.mark.parametrize("rel", ["paper/references.bib", "paper/sections/introduction.tex",
                                 "tests/test_fill_v060_numbers.py"])
def test_t2_3_unlisted_merge_editing_manuscript_fails(repo, rel):
    """T2.3: a merge commit in v0.6.3..HEAD whose own edit touches the manuscript source is listed in a change."""
    changes = two_branches(repo)
    text = ("def test_numbers():\n    assert 1 == 1\n    assert 2 == 2\n    assert 3 == 3\n"
            if rel.endswith(".py") else f"% edited while merging: {rel}\n")
    merge(repo, "side", extra={rel: text})
    write(repo, resolved_review(F03=["CH02"]), changes)
    assert_fails(repo.check("all"))


def test_t2_3_unlisted_conflict_resolution_fails(repo):
    """T2.3: a conflict on paper.tex resolved to text neither parent has is an edit by the merge; unlisted, it fails."""
    changes = two_branches(repo, side_rel="paper/paper.tex")
    merge(repo, "side", resolve={"paper/paper.tex": "% both fixes, reconciled in the merge\n"})
    write(repo, resolved_review(F03=["CH02"]), changes)
    assert_fails(repo.check("all"))


def test_t2_3_listed_merge_touching_unnamed_manuscript_file_fails(repo):
    """T2.3: a listed merge touches only the files its entry names; one that also edits references.bib fails."""
    changes = two_branches(repo)
    sha = merge(repo, "side", extra={"paper/references.bib": "% unnamed edit\n",
                                     "paper/tables/table_results.tex": "% named edit\n"})
    changes.append(entry("CH03", "F04", ["paper/tables/table_results.tex"], sha))
    write(repo, resolved_review(F03=["CH02"], F04=["CH03"]), changes)
    assert_fails(repo.check("all"))


def test_t2_3_unlisted_side_commit_behind_clean_merge_fails(repo):
    """T2.3: a merge does not hide its branch's commits: an unlisted manuscript commit on the merged branch fails."""
    changes = two_branches(repo)
    merge(repo, "side")
    write(repo, resolved_review(), [c for c in changes if c["id"] == "CH01"])
    assert_fails(repo.check("all"))
