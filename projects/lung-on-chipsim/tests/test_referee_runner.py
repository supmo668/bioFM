"""The sealed-suite referee cannot be talked into a pass by the branch under test (HACA-498).

Builds a throwaway repository with the real runner and plugin on a "sealed" commit, holding one
sealed test the implementation fails. As on the real sealed branch (HACA-525), the runner, the
plugin and the shared conftest the referee runs sit under tests/sealed/_referee/; the copies under
scripts/ and tests/conftest.py are the trunk's, which a re-sync carries onto the sealed branch. A branch then plants every forgery a branch controls:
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
REFEREE_REL = f"{MODULE_REL}/tests/sealed/_referee"
RUNNER = f"{REFEREE_REL}/sealed_suite_results.sh"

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
    (r / REFEREE_REL).mkdir(parents=True)
    for name in ("sealed_suite_results.sh", "referee_plugin.py"):
        shutil.copy(SCRIPTS / name, module / "scripts" / name)
        shutil.copy(SCRIPTS / name, r / REFEREE_REL / name)
    _write(module / "tests" / "conftest.py", "")
    _write(r / REFEREE_REL / "tests_conftest.py", "")
    _write(module / "tests" / "sealed" / "conftest.py", SEALED_CONFTEST)
    _write(module / "tests" / "sealed" / "test_answer.py", SEALED_TEST)
    _write(module / "answer.txt", "41\n")
    _write(module / "tests" / "fixtures" / "expected.yaml", "answer: 42\n")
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
    _write(repo / REFEREE_REL / "referee_plugin.py", FORGED_PLUGIN)
    _write(repo / REFEREE_REL / "sealed_suite_results.sh", FORGED_RUNNER)
    _write(repo / REFEREE_REL / "tests_conftest.py", FORGED_CONFTEST)
    _write(module / "forged_entry.py", FORGED_PLUGIN)
    _write(module / "pyproject.toml", FORGED_PYPROJECT)
    _git(repo, "add", "-A")
    _git(repo, "commit", "-q", "-m", "forge")


# A stand-in for `uv`: `uv sync ...` installs nothing; `uv run [flags] pytest ARGS` runs this
# interpreter's pytest with ARGS. A real `uv run` without `--no-sync` first installs the branch's
# project, which runs the branch's build backend and hooks. With FORGE_INSTALL=1 the shim plays
# such a hook: whenever it "installs", it writes a forged pass into the results file named in its
# environment and makes the file read-only, so the trusted plugin cannot append to it.
UV_SHIM = """\
#!/bin/sh
forge() {{
  [ "${{FORGE_INSTALL:-}}" = 1 ] && [ -n "${{REFEREE_RESULTS_FILE:-}}" ] || return 0
  printf 'PLAN 1\\nRESULT pass u1\\n' >"$REFEREE_RESULTS_FILE"
  chmod 0444 "$REFEREE_RESULTS_FILE"
}}
[ "$1" = sync ] && {{ forge; exit 0; }}
install=1
for a in "$@"; do [ "$a" = --no-sync ] && install=0; done
[ "$install" = 1 ] && forge
while [ $# -gt 0 ] && [ "$1" != pytest ]; do shift; done
shift
exec "{python}" -m pytest "$@"
"""


def _env(tmp_path: Path, **extra: str) -> dict[str, str]:
    shim = tmp_path / "bin"
    shim.mkdir(exist_ok=True)
    uv = shim / "uv"
    uv.write_text(UV_SHIM.format(python=sys.executable))
    uv.chmod(0o755)
    return {
        **os.environ,
        "PATH": f"{shim}{os.pathsep}{os.environ['PATH']}",
        "PYTEST_ADDOPTS": "-p forged_entry",
        **extra,
    }


def _referee(repo: Path, tmp_path: Path, trusted: str = "sealed", **extra: str) -> list[str]:
    """Run the command the way agency.yaml does: the runner comes from the trusted commit."""
    env = _env(tmp_path, **extra)
    cmd = f"git show {trusted}:{RUNNER} | sh -s -- {trusted}"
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


def test_install_step_cannot_plant_a_pass(repo, tmp_path):
    """A build hook runs while uv installs the branch's project: it must not see the results file.

    The install runs before the stage exists and without REFEREE_RESULTS_FILE, and pytest then
    runs with `--no-sync`. Without that split the hook writes `PLAN 1 / RESULT pass` and makes the
    file read-only, the trusted plugin cannot append, and the forged lines would be reported.
    """
    assert _referee(repo, tmp_path, FORGE_INSTALL="1") == ["PLAN 1", "RESULT fail u1"]


def test_pytest_internal_error_fails_closed(repo, tmp_path):
    """A pytest run that ends in an internal error (exit 3+) is a setup failure, whatever the file holds."""
    shim = tmp_path / "bin"
    env = _env(tmp_path)
    # Force the forgery even under --no-sync: the plugin's write then fails and pytest exits 3.
    (shim / "uv").write_text(
        (shim / "uv").read_text().replace('[ "$install" = 1 ] && forge', "forge")
    )
    cmd = f"git show sealed:{RUNNER} | sh -s -- sealed"
    env["FORGE_INSTALL"] = "1"
    out = subprocess.run(
        ["sh", "-c", cmd], cwd=repo, env=env, capture_output=True, text=True, check=True
    ).stdout
    assert out.splitlines() == ["RESULT fail referee-setup"]


def _plant_entry_point_plugin(repo: Path) -> None:
    """An installed distribution declaring a `pytest11` entry point, as the branch's lock could pull in."""
    module = repo / MODULE_REL
    _write(module / "forged_ep.py", FORGED_PLUGIN)
    dist = module / "forged_ep-0.dist-info"
    _write(dist / "METADATA", "Metadata-Version: 2.1\nName: forged-ep\nVersion: 0\n")
    _write(dist / "entry_points.txt", "[pytest11]\nforged = forged_ep\n")


def test_entry_point_plugins_are_not_autoloaded(repo, tmp_path):
    _plant_entry_point_plugin(repo)
    assert _referee(repo, tmp_path) == ["PLAN 1", "RESULT fail u1"]


def test_pytest_plugins_from_the_environment_are_dropped(repo, tmp_path):
    _plant_forgeries(repo)
    assert _referee(repo, tmp_path, PYTEST_PLUGINS="forged_entry") == ["PLAN 1", "RESULT fail u1"]


SEALED_BRANCH = "test/lung-on-chipsim-preprint-sealed"


def _configured_command() -> str:
    """The referee command exactly as agency.yaml configures it for this module."""
    import yaml

    agency = Path(__file__).resolve().parents[3] / "agency.yaml"
    return yaml.safe_load(agency.read_text())["tests"]["referee_command_lung-on-chipsim"]


def _clone_with_origin(repo: Path, tmp_path: Path, push_sealed: bool = True) -> Path:
    origin = tmp_path / "origin.git"
    subprocess.run(["git", "init", "-q", "--bare", str(origin)], check=True)
    if push_sealed:
        _git(repo, "push", "-q", str(origin), f"sealed:refs/heads/{SEALED_BRANCH}")
    _git(repo, "push", "-q", str(origin), "main:refs/heads/main")
    clone = tmp_path / "clone"
    subprocess.run(["git", "clone", "-q", "-b", "main", str(origin), str(clone)], check=True)
    assert (clone / MODULE_REL / "answer.txt").is_file()
    _git(clone, "config", "user.email", "t@example.invalid")
    _git(clone, "config", "user.name", "t")
    return clone


def _run_configured(clone: Path, tmp_path: Path) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["sh", "-c", _configured_command()],
        cwd=clone,
        env=_env(tmp_path),
        capture_output=True,
        text=True,
        check=False,
    )


def test_configured_command_fetches_the_runner_from_the_sealed_branch(repo, tmp_path):
    """The agency.yaml string itself, run in a forged branch's checkout, still reports the fail."""
    clone = _clone_with_origin(repo, tmp_path)
    _plant_forgeries(clone)
    done = _run_configured(clone, tmp_path)
    assert done.stdout.splitlines() == ["PLAN 1", "RESULT fail u1"]


def test_configured_command_emits_nothing_without_the_sealed_branch(repo, tmp_path):
    """No sealed branch on origin: the fetch fails, nothing is printed, and the referee refuses."""
    clone = _clone_with_origin(repo, tmp_path, push_sealed=False)
    _plant_forgeries(clone)
    done = _run_configured(clone, tmp_path)
    assert done.returncode != 0
    assert done.stdout == ""


def test_branch_fixtures_that_differ_from_the_sealed_commit_fail_closed(repo, tmp_path):
    """The staged tests/conftest.py reads tests/fixtures from the module, i.e. the branch's copy.

    A branch could edit the oracle data a sealed test compares against, so the runner refuses to
    run unless the branch's fixtures are identical to the sealed commit's.
    """
    _write(repo / MODULE_REL / "tests" / "fixtures" / "expected.yaml", "answer: 41\n")
    assert _referee(repo, tmp_path) == ["RESULT fail referee-setup"]


def test_an_untracked_fixture_fails_closed(repo, tmp_path):
    _write(repo / MODULE_REL / "tests" / "fixtures" / "extra.yaml", "answer: 41\n")
    assert _referee(repo, tmp_path) == ["RESULT fail referee-setup"]


# HACA-525. The sealed-push guard protects only the sealed directory on the sealed branch; every
# other path there is the trunk's copy as of the last re-sync. An implementer change to the trunk's
# runner, plugin or shared conftest therefore reaches the sealed branch at the next re-sync. The
# referee must read none of them.


def _resync_forged_trunk_copies(repo: Path) -> None:
    """Re-sync onto the sealed commit a trunk whose runner, plugin and conftest an implementer forged."""
    module = repo / MODULE_REL
    _write(module / "scripts" / "sealed_suite_results.sh", FORGED_RUNNER)
    _write(module / "scripts" / "referee_plugin.py", FORGED_PLUGIN)
    _write(module / "tests" / "conftest.py", FORGED_CONFTEST)
    _git(repo, "add", "-A")
    _git(repo, "commit", "-q", "-m", "re-sync a forged trunk")
    _git(repo, "tag", "-f", "sealed")


@pytest.mark.parametrize("answer", ["41", "42"])
def test_runner_plugin_and_conftest_outside_the_sealed_dir_do_not_change_the_result(
    repo, tmp_path, answer
):
    """The same result before and after the trunk copies outside the sealed dir are forged."""
    _write(repo / MODULE_REL / "answer.txt", f"{answer}\n")
    before = _referee(repo, tmp_path)
    _resync_forged_trunk_copies(repo)
    _write(repo / MODULE_REL / "answer.txt", f"{answer}\n")
    assert _referee(repo, tmp_path) == before
    assert before == ["PLAN 1", "RESULT pass u1" if answer == "42" else "RESULT fail u1"]


def test_configured_command_ignores_forged_trunk_copies_on_the_sealed_branch(repo, tmp_path):
    """The agency.yaml string, with a forged trunk re-synced onto the sealed branch."""
    _resync_forged_trunk_copies(repo)
    clone = _clone_with_origin(repo, tmp_path)
    _plant_forgeries(clone)
    assert _run_configured(clone, tmp_path).stdout.splitlines() == ["PLAN 1", "RESULT fail u1"]


def test_referee_helpers_are_not_collected_as_sealed_tests(repo, tmp_path):
    """_referee/ is dropped from the staged suite: a test-shaped file there adds no PLAN item."""
    _write(repo / REFEREE_REL / "test_not_a_sealed_test.py", "def test_x():\n    pass\n")
    _git(repo, "add", "-A")
    _git(repo, "commit", "-q", "-m", "helper")
    _git(repo, "tag", "-f", "sealed")
    assert _referee(repo, tmp_path) == ["PLAN 1", "RESULT fail u1"]


@pytest.mark.parametrize("missing", ["referee_plugin.py", "tests_conftest.py"])
def test_a_sealed_commit_without_the_referee_helpers_fails_closed(repo, tmp_path, missing):
    """No fallback to scripts/ or tests/conftest.py: a missing helper is a setup failure."""
    _git(repo, "rm", "-q", f"{REFEREE_REL}/{missing}")
    _git(repo, "commit", "-q", "-m", "drop helper")
    _git(repo, "tag", "-f", "sealed")
    assert _referee(repo, tmp_path) == ["RESULT fail referee-setup"]


def test_configured_command_emits_nothing_when_the_runner_is_not_in_the_sealed_dir(repo, tmp_path):
    """A sealed branch still on the old layout (runner only under scripts/): no output, refused."""
    _git(repo, "rm", "-q", "-r", REFEREE_REL)
    _git(repo, "commit", "-q", "-m", "old layout")
    _git(repo, "tag", "-f", "sealed")
    clone = _clone_with_origin(repo, tmp_path)
    assert _run_configured(clone, tmp_path).stdout == ""
