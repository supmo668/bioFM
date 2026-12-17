"""C9 command-line contract, the lock check (D2, T2.4 via PLAN 1.1) and the empty-PR rule.

Spec: AND.md C9 ("exits 0 when that file meets its contract, 1 with one line per violation"; "check.py all
runs every deliverable present"), the lock-check paragraph under Components (the eight locked paths against
tag v0.6.3), PLAN 1.1 Test first; CONA-169 interface (a missing deliverable is skipped by ``all`` and fails
its own subcommand; ``--pr-dir`` defaults to ``<root>/projects/perturb-seq-eval/paper/peer_review``).
"""

from __future__ import annotations

import pytest

from prs_helpers import (
    CHECK,
    LOCKED_FILES,
    UNLOCKED_FILES,
    assert_fails,
    assert_passes,
    git,
    valid_venues,
    violations,
)

pytestmark = pytest.mark.v2r_category("peer-review-cli-lock")


# ------------------------------------------------------------------ C9 / PLAN 1.1: empty PR dir
def test_c9_all_on_empty_pr_dir_exits_0(repo):
    """PLAN 1.1: `check.py all` on an empty PR/ exits 0 (nothing present, the lock clean)."""
    assert_passes(repo.check("all"))


@pytest.mark.parametrize("deliverable", ["venues", "review", "citations"])
def test_c9_missing_deliverable_fails_its_own_subcommand(repo, deliverable):
    """Interface: a missing deliverable file fails its own subcommand (exit 1, a violation line)."""
    assert_fails(repo.check(deliverable))


def test_c9_all_skips_missing_but_checks_present(repo):
    """C9: `all` runs every deliverable present: a present, broken venues.yaml fails `all`."""
    data = valid_venues(repo)
    data["chosen"]["slug"] = "no-such-venue"
    repo.write_yaml("venues.yaml", data)
    assert_fails(repo.check("all"))


def test_c9_one_line_per_violation(repo):
    """C9: exit 1 with one line per violation: two independent venue violations give two or more lines."""
    data = valid_venues(repo)
    data["recommended_by_author"] = ["Some Unlisted Journal"]        # T3.3
    data["chosen"] = {"slug": "no-such-venue", "approvals_row": 12, "date": data["chosen"]["date"]}  # T3.4
    repo.write_yaml("venues.yaml", data)
    proc = repo.check("venues")
    assert_fails(proc)
    assert len(violations(proc)) >= 2, proc.stdout


def test_c9_pr_dir_defaults_under_root(repo):
    """Interface: without --pr-dir the checker reads <root>/projects/perturb-seq-eval/paper/peer_review."""
    repo.write_yaml("venues.yaml", valid_venues(repo))
    assert_passes(repo.check("venues", pr_dir=False))
    data = valid_venues(repo)
    data["chosen"]["slug"] = "no-such-venue"
    repo.write_yaml("venues.yaml", data)
    assert_fails(repo.check("venues", pr_dir=False))


def test_c9_pr_dir_option_is_honoured(repo, tmp_path):
    """Interface: --pr-dir points the checker at another directory (a broken file there fails)."""
    other = tmp_path / "other_pr"
    other.mkdir()
    (other / "venues.yaml").write_text("shortlist: []\n", encoding="utf-8")
    repo.write_yaml("venues.yaml", valid_venues(repo))   # the default dir holds a valid file
    assert_fails(repo.check("venues", pr_dir=other))


def test_c9_unknown_deliverable_is_not_a_pass(repo):
    """C9: only the named deliverables exist; an unknown one never exits 0."""
    assert CHECK.is_file(), f"check.py not found at {CHECK}"
    assert repo.check("no-such-deliverable").returncode != 0


# ------------------------------------------------------------------ lock check (D2, T2.4, PLAN 1.1)
def test_lock_clean_passes(repo):
    """Lock check: no change under a locked path against v0.6.3 passes."""
    assert_passes(repo.check("lock"))


@pytest.mark.parametrize("rel", UNLOCKED_FILES)
def test_lock_change_outside_locked_paths_passes(repo, rel):
    """Lock check: a committed change to an unlocked path (manuscript prose, README) passes."""
    repo.write_project(rel, "% revised after v0.6.3\n")
    repo.commit(f"edit {rel}")
    assert_passes(repo.check("lock"))


@pytest.mark.parametrize("rel", LOCKED_FILES)
def test_lock_change_to_locked_path_fails(repo, rel):
    """Lock check: a committed change to any locked path against v0.6.3 fails."""
    repo.write_project(rel, "% changed after v0.6.3\n")
    repo.commit(f"edit {rel}")
    assert_fails(repo.check("lock"))


@pytest.mark.parametrize("rel", LOCKED_FILES)
def test_lock_change_to_locked_path_fails_all(repo, rel):
    """Lock check is part of `all`: a locked-path change fails `check.py all` even with an empty PR/."""
    repo.write_project(rel, "% changed after v0.6.3\n")
    repo.commit(f"edit {rel}")
    assert_fails(repo.check("all"))


def test_lock_new_file_under_locked_dir_fails(repo):
    """Lock check: `artifacts/v0.6.0/` and `configs/runs/` are locked as directories: an added file fails."""
    repo.write_project("artifacts/v0.6.0/extra_table.csv", "a,b\n1,2\n")
    repo.commit("add artifact")
    assert_fails(repo.check("lock"))


def test_lock_new_run_config_fails(repo):
    """Lock check: an added file under `configs/runs/` fails."""
    repo.write_project("configs/runs/v064_rerun.yaml", "seed: 1\n")
    repo.commit("add run config")
    assert_fails(repo.check("lock"))


def test_lock_deleted_locked_file_fails(repo):
    """Lock check: deleting a locked file is a change against v0.6.3 and fails."""
    (repo.project / "paper/sections/generated_numbers.tex").unlink()
    repo.commit("delete generated numbers")
    assert_fails(repo.check("lock"))


def test_lock_change_reverted_passes(repo):
    """Lock check compares against v0.6.3: a locked file changed then restored to its tag content passes."""
    rel = "paper/PREREGISTRATION.md"
    original = (repo.project / rel).read_text(encoding="utf-8")
    repo.write_project(rel, "% temporary change\n")
    repo.commit("change")
    repo.write_project(rel, original)
    repo.commit("restore")
    assert_passes(repo.check("lock"))


def test_lock_sibling_of_generated_file_is_not_locked(repo):
    """Lock check: only the two generated files under paper/sections/ are locked, not their siblings."""
    repo.write_project("paper/sections/generated_numbers_notes.tex", "% a new sibling file\n")
    repo.commit("add sibling")
    assert_passes(repo.check("lock"))


def test_lock_head_moves_with_many_commits(repo):
    """Lock check: several post-tag commits, one of which touches a locked file, still fail."""
    repo.write_project("paper/paper.tex", "% edit 1\n")
    repo.commit("edit 1")
    repo.write_project("scripts/paper/make_v060_figures.py", "# changed\n")
    repo.commit("edit 2")
    repo.write_project("paper/paper.tex", "% edit 3\n")
    repo.commit("edit 3")
    assert_fails(repo.check("lock"))
    assert git(repo.root, "describe", "--tags", "--abbrev=0") == "v0.6.3"
