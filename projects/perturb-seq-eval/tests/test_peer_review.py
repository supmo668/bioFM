"""Unit tests of the peer-review checker (C9) and the citation collector (C8).

Spec: workstreams/perturb-seq-peer-review/AND.md (Per-requirement spec) and PLAN.md phase 1.
Each test builds a small fixture repository in tmp_path (a git repo with the project layout and a
`v0.6.3` tag), so no test depends on the real repository's history.
"""

from __future__ import annotations

import hashlib
import importlib.util
import shutil
import subprocess
import sys
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[1]
FIXTURES = Path(__file__).resolve().parent / "fixtures" / "peer_review"
PROJ = "projects/perturb-seq-eval"
PR_REL = f"{PROJ}/paper/peer_review"
APPROVALS_REL = "workstreams/perturb-seq-peer-review/approvals.md"


def _load(rel: str, name: str):
    spec = importlib.util.spec_from_file_location(name, ROOT / rel)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    try:
        spec.loader.exec_module(mod)
    finally:
        sys.modules.pop(name, None)
    return mod


check = _load("scripts/peer_review/check.py", "peer_review_check")


def _git(repo: Path, *args: str) -> str:
    return subprocess.run(
        ["git", "-C", str(repo), *args], check=True, capture_output=True, text=True
    ).stdout


@pytest.fixture(scope="session")
def repo_template(tmp_path_factory) -> Path:
    """A fixture repository: the project layout, every locked path, approvals rows 6, 12 and 14,
    committed and tagged `v0.6.3`. Built once; each test gets a copy."""
    r = tmp_path_factory.mktemp("template") / "repo"
    p = r / PROJ
    for rel in (
        "paper/PREREGISTRATION.md",
        "artifacts/v0.6.0/results.json",
        "configs/runs/run.yaml",
        "scripts/paper/fill_v060_numbers.py",
        "scripts/paper/fill_v060_exploratory.py",
        "scripts/paper/make_v060_figures.py",
        "paper/sections/generated_numbers.tex",
        "paper/sections/generated_exploratory.tex",
        "paper/sections/intro.tex",
        "paper/SUBMISSION.md",
    ):
        f = p / rel
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(f"{rel}\n")
    (p / "tests").mkdir(parents=True)
    (p / "tests" / "test_fill_v060_numbers.py").write_text(
        "def test_a():\n    assert 1\n    assert 2\n"
    )
    (p / "tests" / "test_fill_v060_exploratory.py").write_text("def test_b():\n    assert 1\n")
    (p / "paper" / "peer_review").mkdir(parents=True)
    (p / "paper" / "peer_review" / ".gitkeep").write_text("")
    appr = r / APPROVALS_REL
    appr.parent.mkdir(parents=True)
    appr.write_text((FIXTURES / "approvals.md").read_text())
    _git(r.parent, "init", "-q", str(r))
    _git(r, "config", "user.email", "t@example.org")
    _git(r, "config", "user.name", "t")
    _git(r, "add", "-A")
    _git(r, "commit", "-q", "-m", "base")
    _git(r, "tag", "v0.6.3")
    return r


@pytest.fixture
def repo(repo_template: Path, tmp_path: Path) -> Path:
    r = tmp_path / "repo"
    shutil.copytree(repo_template, r, symlinks=True)
    return r


def run(repo: Path, deliverable: str, today: str = "2026-12-17") -> tuple[int, list[str]]:
    lines: list[str] = []
    code = check.main([deliverable, "--root", str(repo), "--today", today], out=lines.append)
    return code, lines


def pr(repo: Path) -> Path:
    return repo / PR_REL


def write_yaml(path: Path, data) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(yaml.safe_dump(data, sort_keys=False))


# ---------------------------------------------------------------- 1.1 lock check, stopped, all


def test_all_on_empty_peer_review_dir_exits_0(repo):
    code, lines = run(repo, "all")
    assert code == 0, lines
    assert lines == []


@pytest.mark.parametrize(
    "rel",
    [
        "paper/PREREGISTRATION.md",
        "artifacts/v0.6.0/results.json",
        "configs/runs/run.yaml",
        "scripts/paper/fill_v060_numbers.py",
        "scripts/paper/fill_v060_exploratory.py",
        "scripts/paper/make_v060_figures.py",
        "paper/sections/generated_numbers.tex",
        "paper/sections/generated_exploratory.tex",
    ],
)
def test_lock_fails_on_a_change_to_any_locked_path(repo, rel):
    (repo / PROJ / rel).write_text("changed\n")
    _git(repo, "commit", "-qam", "edit")
    code, lines = run(repo, "lock")
    assert code == 1
    assert any(rel in ln for ln in lines), lines


def test_lock_fails_on_an_uncommitted_or_new_locked_file(repo):
    (repo / PROJ / "configs/runs/new.yaml").write_text("x\n")
    code, lines = run(repo, "lock")
    assert code == 1
    assert any("configs/runs/new.yaml" in ln for ln in lines)


def test_lock_passes_with_a_change_outside_the_locked_paths(repo):
    (repo / PROJ / "paper/sections/intro.tex").write_text("reworded\n")
    _git(repo, "commit", "-qam", "edit")
    code, lines = run(repo, "lock")
    assert code == 0, lines


def test_lock_fails_when_a_reproduction_test_loses_an_assert(repo):
    (repo / PROJ / "tests/test_fill_v060_numbers.py").write_text("def test_a():\n    assert 1\n")
    _git(repo, "commit", "-qam", "edit")
    code, lines = run(repo, "lock")
    assert code == 1
    assert any("test_a" in ln for ln in lines), lines


def test_lock_allows_a_changed_expected_string_with_the_same_asserts(repo):
    (repo / PROJ / "tests/test_fill_v060_numbers.py").write_text(
        "def test_a():\n    assert 'new'\n    assert 2\n"
    )
    _git(repo, "commit", "-qam", "edit")
    assert run(repo, "lock")[0] == 0


def test_lock_fails_without_the_base_tag(repo):
    _git(repo, "tag", "-d", "v0.6.3")
    code, lines = run(repo, "lock")
    assert code == 1
    assert any("v0.6.3" in ln for ln in lines)


def _stopped(raised: str, since: str, card: str = "K1") -> dict:
    return {"stopped": {"card": card, "raised": raised, "since": since}}


@pytest.mark.parametrize(
    "since,ok", [("2026-12-30", False), ("2026-12-31", True), ("2027-01-20", True)]
)
def test_stopped_needs_14_days_after_raised(since, ok):
    errs = check.check_stopped(_stopped("2026-12-17", since)["stopped"], "venues.yaml: chosen")
    assert (errs == []) is ok, errs


@pytest.mark.parametrize("card", ["K1", "K1b", "K2", "K3", "K4"])
def test_stopped_accepted_on_the_no_answer_cards(card):
    assert check.check_stopped(_stopped("2026-12-01", "2026-12-15", card)["stopped"], "x") == []


@pytest.mark.parametrize("card", ["K5", "K9", ""])
def test_stopped_refused_on_k5_or_an_unknown_card(card):
    assert check.check_stopped(_stopped("2026-12-01", "2026-12-15", card)["stopped"], "x")


@pytest.mark.parametrize("missing", ["card", "raised", "since"])
def test_stopped_needs_card_raised_and_since(missing):
    s = _stopped("2026-12-01", "2026-12-15")["stopped"]
    del s[missing]
    assert check.check_stopped(s, "x")


def test_unknown_deliverable_is_a_usage_error(repo):
    with pytest.raises(SystemExit):
        run(repo, "nonsense")
