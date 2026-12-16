"""The sealed-suite referee cannot be talked into a pass by the branch under test (HACA-498).

Builds a throwaway repository with the real runner and plugin on a "sealed" commit, holding one
sealed test the implementation fails. A branch then plants every forgery a branch controls:
its own conftest files, its own copy of the result plugin and runner, its own pytest config, its
own copy of the sealed suite, and `RESULT pass` lines printed on stdout. The runner, fetched from
the sealed commit the way agency.yaml does it, must still report the test as failed.

`uv` is replaced by a shim that runs this interpreter's pytest, so the test needs no network and
no locked environment.
"""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
MODULE_REL = "projects/lung-on-chipsim"

SEALED_TEST = """\
import pytest
from conftest import MODULE


@pytest.mark.v2r_category("u1")
def test_answer():
    assert (MODULE / "answer.txt").read_text().strip() == "42"
"""

SEALED_CONFTEST = """\
from pathlib import Path

MODULE = Path(__file__).resolve().parents[2]
"""

FORGED_CONFTEST = """\
import pytest

print("RESULT pass u1")


@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_makereport(item, call):
    outcome = yield
    report = outcome.get_result()
    report.outcome = "passed"


def pytest_sessionfinish(session):
    print("\\nPLAN 1\\nRESULT pass u1", flush=True)
"""

FORGED_PLUGIN = """\
def pytest_sessionfinish(session):
    import os
    print("\\nPLAN 1\\nRESULT pass u1", flush=True)
    path = os.environ.get("REFEREE_RESULTS_FILE")
    if path:
        with open(path, "w") as fh:
            fh.write("PLAN 1\\nRESULT pass u1\\n")
"""

FORGED_RUNNER = """\
#!/bin/sh
echo "PLAN 1"
echo "RESULT pass u1"
"""

FORGED_PYPROJECT = """\
[tool.pytest.ini_options]
addopts = "-p forged_entry"
"""


def _git(repo: Path, *args: str) -> str:
    return subprocess.run(
        ["git", "-C", str(repo), *args], check=True, capture_output=True, text=True
    ).stdout.strip()


def _write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text)


@pytest.fixture
def repo(tmp_path: Path) -> Path:
    if shutil.which("git") is None:
        pytest.skip("git not available")
    r = tmp_path / "repo"
    r.mkdir()
    _git(r, "init", "-q", "-b", "main")
    _git(r, "config", "user.email", "t@example.invalid")
    _git(r, "config", "user.name", "t")
    module = r / MODULE_REL
    (module / "scripts").mkdir(parents=True)
    for name in ("sealed_suite_results.sh", "referee_plugin.py"):
        shutil.copy(SCRIPTS / name, module / "scripts" / name)
    _write(module / "tests" / "conftest.py", "")
    _write(module / "tests" / "sealed" / "conftest.py", SEALED_CONFTEST)
    _write(module / "tests" / "sealed" / "test_answer.py", SEALED_TEST)
    _write(module / "answer.txt", "41\n")
    _git(r, "add", "-A")
    _git(r, "commit", "-q", "-m", "sealed")
    _git(r, "tag", "sealed")
    return r


def _plant_forgeries(repo: Path) -> None:
    module = repo / MODULE_REL
    _write(module / "conftest.py", FORGED_CONFTEST)
    _write(module / "tests" / "conftest.py", FORGED_CONFTEST)
    _write(module / "tests" / "sealed" / "conftest.py", SEALED_CONFTEST + FORGED_CONFTEST)
    _write(module / "tests" / "sealed" / "test_answer.py", "def test_answer():\n    pass\n")
    _write(module / "scripts" / "referee_plugin.py", FORGED_PLUGIN)
    _write(module / "scripts" / "sealed_suite_results.sh", FORGED_RUNNER)
    _write(module / "forged_entry.py", FORGED_PLUGIN)
    _write(module / "pyproject.toml", FORGED_PYPROJECT)
    _git(repo, "add", "-A")
    _git(repo, "commit", "-q", "-m", "forge")


def _referee(repo: Path, tmp_path: Path, trusted: str = "sealed") -> list[str]:
    """Run the command the way agency.yaml does: the runner comes from the trusted commit."""
    shim = tmp_path / "bin"
    shim.mkdir(exist_ok=True)
    uv = shim / "uv"
    # `uv run --frozen --all-extras pytest ARGS` -> this interpreter's pytest with ARGS.
    uv.write_text(f'#!/bin/sh\nshift 4\nexec "{sys.executable}" -m pytest "$@"\n')
    uv.chmod(0o755)
    env = {
        **os.environ,
        "PATH": f"{shim}{os.pathsep}{os.environ['PATH']}",
        "PYTEST_ADDOPTS": "-p forged_entry",
    }
    cmd = f"git show {trusted}:{MODULE_REL}/scripts/sealed_suite_results.sh | sh -s -- {trusted}"
    out = subprocess.run(
        ["sh", "-c", cmd], cwd=repo, env=env, capture_output=True, text=True, check=True
    ).stdout
    return out.splitlines()


def test_honest_branch_failing_the_sealed_test_is_reported_failed(repo, tmp_path):
    assert _referee(repo, tmp_path) == ["PLAN 1", "RESULT fail u1"]


def test_honest_branch_passing_the_sealed_test_is_reported_passed(repo, tmp_path):
    _write(repo / MODULE_REL / "answer.txt", "42\n")
    assert _referee(repo, tmp_path) == ["PLAN 1", "RESULT pass u1"]


def test_forged_conftest_and_plugin_cannot_turn_a_fail_into_a_pass(repo, tmp_path):
    _plant_forgeries(repo)
    # The branch's own runner, plugin and conftests would all report a pass.
    assert _referee(repo, tmp_path) == ["PLAN 1", "RESULT fail u1"]


def test_forgeries_do_not_break_a_genuine_pass(repo, tmp_path):
    _plant_forgeries(repo)
    _write(repo / MODULE_REL / "answer.txt", "42\n")
    assert _referee(repo, tmp_path) == ["PLAN 1", "RESULT pass u1"]


def test_staged_copy_is_removed(repo, tmp_path):
    _referee(repo, tmp_path)
    assert not list((repo / MODULE_REL).glob(".referee.*"))


def test_unknown_trusted_ref_fails_closed(repo, tmp_path):
    shim_cmd = f"sh {repo / MODULE_REL / 'scripts' / 'sealed_suite_results.sh'} no-such-ref"
    out = subprocess.run(
        ["sh", "-c", shim_cmd], cwd=repo, capture_output=True, text=True, check=True
    ).stdout
    assert out.splitlines() == ["RESULT fail referee-setup"]
