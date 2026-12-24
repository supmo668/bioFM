"""The organ-chip-sim referee line and its CI workflow are pinned (CONA-292, AIR-4491).

A diff to a `tests.referee_command_*` key is a change to the referee, so the whole line is pinned: a
diff fails here until REVIEWED_COMMAND changes in the same reviewed change. It must also stay the
chipsim-transport line with a different sealed branch, suite path and temp-dir name, because the two
test the same module and must build the same environment.
"""

from __future__ import annotations

from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[3]
WORKFLOW = ".github/workflows/organ-chip-sim-sealed.yml"
SUITE_JOB = "organ-chip-sim-sealed-suite"
SUITE_STEP = "tests.referee_command_organ-chip-sim"

REVIEWED_COMMAND = " && ".join(
    [
        "export GIT_NO_REPLACE_OBJECTS=1",
        "unset REFEREE_PYTHON",
        'for v in $(env | sed -n -E "s/^((UV_|PYTHON|PYTEST_)[A-Za-z0-9_]*)=.*/\\1/p"); '
        'do unset "$v"; done',
        "export PYTHONSAFEPATH=1",
        'rd="$(mktemp -d "${TMPDIR:?}/referee-organ-chip-sim.XXXXXXXX")"',
        "trap 'rm -rf \"$rd\"' EXIT",
        'export UV_CACHE_DIR="$rd/cache" UV_PYTHON_INSTALL_DIR="$rd/python"',
        "uv venv -q --no-config --no-project --managed-python --python 3.12 "
        '"$rd/venv" >/dev/null 2>&1',
        'uv pip install -q --no-config --python "$rd/venv/bin/python" pytest==9.0.3 '
        '"setuptools<81" "numpy<2" "rdkit<2024.3.1" pandas scikit-learn PyTDC==0.4.17 '
        ">/dev/null 2>&1",
        'REFEREE_PYTHON="$rd/venv/bin/python"',
        "export REFEREE_PYTHON",
        "git fetch -q origin refs/heads/test/organ-chip-sim-sealed",
        "git show FETCH_HEAD:tests/sealed/organ-chip-sim/_referee/sealed_suite_results.sh"
        " | sh -s -- FETCH_HEAD",
    ]
)


def _tests_config() -> dict:
    return yaml.safe_load((ROOT / "agency.yaml").read_text())["tests"]


def _workflow() -> dict:
    return yaml.safe_load((ROOT / WORKFLOW).read_text())


def test_the_configured_line_is_the_reviewed_one():
    assert _tests_config()["referee_command_organ-chip-sim"] == REVIEWED_COMMAND


def test_the_line_is_the_module_line_on_its_own_sealed_suite():
    tests = _tests_config()
    assert tests["referee_command_organ-chip-sim"] == (
        tests["referee_command_chipsim-transport"]
        .replace("referee-chipsim-transport.", "referee-organ-chip-sim.")
        .replace("chipsim-transport-poc", "organ-chip-sim")
    )


@pytest.mark.parametrize("event", ("push", "pull_request"))
def test_ci_runs_the_suite_when_the_module_or_the_wiring_changes(event):
    workflow = _workflow()
    on = workflow[True] if True in workflow else workflow["on"]  # YAML 1.1 reads `on` as True
    assert {
        "projects/chipsim-transport/**",
        "tests/sealed/organ-chip-sim/**",
        "agency.yaml",
        WORKFLOW,
    } <= set(on[event]["paths"])


def test_no_code_from_the_checkout_runs_before_the_suite():
    """A step that ran the PR's code first could replace uv or git's config and forge the result."""
    *before, suite = _workflow()["jobs"][SUITE_JOB]["steps"]
    assert suite["name"] == SUITE_STEP
    assert [s.get("uses", "").split("@")[0] for s in before] == [
        "actions/checkout",
        "astral-sh/setup-uv",
    ]
