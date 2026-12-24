"""U-009 (R9): protected-files guard.

Spec: A&D §4.6: ``git diff --name-only <base>...HEAD`` intersected with ``PROTECTED_PATHS`` (the two
hash-covered directories and the two frozen configs); an unresolvable base is a finding, never a
pass. PLAN step 4. Positive cases run on a throwaway git repository built per test.
"""

from __future__ import annotations

import subprocess

import pytest
from conftest import CONTEXT_ROOTS, REPO, WS, WS_REL, write

from chipsim.paper.checks import PROTECTED_PATHS, check_protected

pytestmark = pytest.mark.v2r_category("paper/protected")

QGR = f"{WS_REL}/qgr/receipt.json"
WS_PAPER = f"{WS_REL}/paper/note.md"
ROSTER = "projects/lung-on-chipsim/configs/poc_compounds.yaml"
ADJ = "projects/lung-on-chipsim/configs/pgp_adjudication.csv"


def _git(repo, *args):
    return subprocess.run(
        ["git", "-C", str(repo), *args],
        check=True,
        capture_output=True,
        text=True,
        env={
            "GIT_AUTHOR_NAME": "t",
            "GIT_AUTHOR_EMAIL": "t@example.invalid",
            "GIT_COMMITTER_NAME": "t",
            "GIT_COMMITTER_EMAIL": "t@example.invalid",
            "HOME": str(repo),
            "PATH": "/usr/bin:/bin:/usr/local/bin",
        },
    ).stdout


@pytest.fixture
def repo(tmp_path):
    r = tmp_path / "repo"
    r.mkdir()
    _git(r, "init", "-q", "-b", "main")
    for rel in (
        QGR,
        WS_PAPER,
        ROSTER,
        ADJ,
        "projects/lung-on-chipsim/paper/paper.tex",
        f"{WS_REL}/qgr-notes/x.md",
    ):
        write(r / rel, "placeholder\n")
    _git(r, "add", "-A")
    _git(r, "commit", "-q", "-m", "base")
    _git(r, "branch", "base")
    _git(r, "checkout", "-q", "-b", "work")
    return r


def _change(repo, rel, text="changed\n"):
    write(repo / rel, text)
    _git(repo, "add", "-A")
    _git(repo, "commit", "-q", "-m", f"touch {rel}")


def test_r9_protected_paths_are_the_four_named():
    # The two hash-covered directories where this checkout holds them, and the two configs. The same
    # two directories under the other context root may be listed as well (CONA-266), nothing else.
    required = {f"{WS_REL}/qgr/", f"{WS_REL}/paper/", ROSTER, ADJ}
    either_root = {f"{root}/{WS}/{d}/" for root in CONTEXT_ROOTS for d in ("qgr", "paper")}
    protected = set(PROTECTED_PATHS)
    assert required <= protected
    assert protected <= required | either_root


def test_r9_no_change_is_no_finding(repo):
    assert check_protected(repo, "base") == []


def test_r9_unprotected_change_is_no_finding(repo):
    _change(repo, "projects/lung-on-chipsim/paper/paper.tex")
    assert check_protected(repo, "base") == []


def test_r9_sibling_prefix_is_not_protected(repo):
    _change(repo, f"{WS_REL}/qgr-notes/x.md")
    assert check_protected(repo, "base") == []


@pytest.mark.parametrize("rel", [QGR, WS_PAPER, ROSTER, ADJ])
def test_r9_change_to_a_protected_path_is_a_finding_naming_it(repo, rel):
    _change(repo, rel)
    findings = check_protected(repo, "base")
    assert findings
    assert any(rel in f.path or rel in f.message for f in findings)


def test_r9_new_file_under_a_hash_covered_dir_is_a_finding(repo):
    _change(repo, f"{WS_REL}/qgr/new.json")
    assert check_protected(repo, "base")


def test_r9_deleted_protected_file_is_a_finding(repo):
    (repo / ADJ).unlink()
    _git(repo, "add", "-A")
    _git(repo, "commit", "-q", "-m", "delete")
    assert check_protected(repo, "base")


def test_r9_change_reverted_before_head_is_no_finding(repo):
    _change(repo, ROSTER)
    _change(repo, ROSTER, "placeholder\n")
    assert check_protected(repo, "base") == []


def test_r9_change_only_on_the_base_side_is_no_finding(repo):
    # Three-dot diff: what HEAD changed since the merge base, not what the base moved.
    _git(repo, "checkout", "-q", "base")
    _change(repo, ADJ)
    _git(repo, "checkout", "-q", "work")
    assert check_protected(repo, "base") == []


def test_r9_unresolvable_base_is_a_finding_never_a_pass(repo):
    findings = check_protected(repo, "no-such-ref-sealed-probe")
    assert findings
    assert any("no-such-ref-sealed-probe" in (f.message + f.path) for f in findings)


def test_r9_not_a_git_repository_is_a_finding(tmp_path):
    assert check_protected(tmp_path, "main")


def test_r9_this_branch_leaves_protected_paths_untouched():
    probe = subprocess.run(
        ["git", "-C", str(REPO), "rev-parse", "--verify", "origin/main"],
        check=False,
        capture_output=True,
        text=True,
    )
    if probe.returncode != 0:
        pytest.skip("origin/main not fetched in this checkout")
    assert check_protected(REPO, "origin/main") == []
