"""The referee command for this module is pinned (CONA-170, AIR-4491).

`tools/referee run --module perturb-seq-eval` runs `tests.referee_command_perturb-seq-eval` from
agency.yaml. That line decides how the sealed suite of the perturb-seq-peer-review workstream
(CONA-169) is run, so any change to it is a change to the referee. This test pins its whole value:
a diff to the key fails here until the expected value below is changed in the same reviewed change.

What the reviewed value does, in order (see the comment on the key in agency.yaml):
- ignores git replace refs and any REFEREE_PYTHON the caller exported;
- unsets every inherited UV_*, PYTHON* and PYTEST_* variable: uv's --no-config covers config files
  only, and a PYTHON* variable such as PYTHONOPTIMIZE would otherwise reach the pytest run;
- builds its own env in a fresh dir under $TMPDIR (removed on exit) with a uv-managed Python 3.12
  and pinned pytest, pyyaml and requests, setting only UV_CACHE_DIR and UV_PYTHON_INSTALL_DIR;
- fetches the sealed branch and pipes the runner from the sealed dir, never from the branch under
  test; with $TMPDIR unset or a failed build or fetch no PLAN or RESULT line is printed, which the
  referee refuses.
"""

from __future__ import annotations

from pathlib import Path

import yaml

KEY = "referee_command_perturb-seq-eval"
SEALED_BRANCH = "test/perturb-seq-peer-review-sealed"
RUNNER = "tests/sealed/perturb-seq-peer-review/_referee/sealed_suite_results.sh"

REVIEWED_COMMAND = " && ".join(
    [
        "export GIT_NO_REPLACE_OBJECTS=1",
        "unset REFEREE_PYTHON",
        'for v in $(env | sed -n -E "s/^((UV_|PYTHON|PYTEST_)[A-Za-z0-9_]*)=.*/\\1/p"); do unset "$v"; done',
        'rd="$(mktemp -d "${TMPDIR:?}/referee-perturb-seq-eval.XXXXXXXX")"',
        "trap 'rm -rf \"$rd\"' EXIT",
        'export UV_CACHE_DIR="$rd/cache" UV_PYTHON_INSTALL_DIR="$rd/python"',
        'uv venv -q --no-config --no-project --managed-python --python 3.12 "$rd/venv" >/dev/null 2>&1',
        'uv pip install -q --no-config --python "$rd/venv/bin/python"'
        " pytest==9.0.3 pyyaml==6.0.3 requests==2.34.2 >/dev/null 2>&1",
        'REFEREE_PYTHON="$rd/venv/bin/python"',
        "export REFEREE_PYTHON",
        f"git fetch -q origin refs/heads/{SEALED_BRANCH}",
        f"git show FETCH_HEAD:{RUNNER} | sh -s -- FETCH_HEAD",
    ]
)


def _agency_tests() -> dict:
    agency = Path(__file__).resolve().parents[3] / "agency.yaml"
    return yaml.safe_load(agency.read_text())["tests"]


def test_the_configured_referee_command_is_the_reviewed_one():
    assert _agency_tests()[KEY] == REVIEWED_COMMAND
