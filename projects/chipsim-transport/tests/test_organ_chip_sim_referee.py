"""The organ-chip-sim referee line and its CI path filter are pinned (CONA-292, AIR-4491).

A diff to a `tests.referee_command_*` key is a change to the referee. The organ-chip-sim line is the
chipsim-transport line with a different sealed branch, suite path and temp-dir name, so it is pinned
against that one: the two test the same module and must build the same environment.
"""

from __future__ import annotations

from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[3]
WORKFLOW = ".github/workflows/organ-chip-sim-sealed.yml"


def test_the_line_is_the_module_line_on_its_own_sealed_suite():
    tests = yaml.safe_load((ROOT / "agency.yaml").read_text())["tests"]
    line = tests["referee_command_organ-chip-sim"]
    assert line == (
        tests["referee_command_chipsim-transport"]
        .replace("referee-chipsim-transport.", "referee-organ-chip-sim.")
        .replace("chipsim-transport-poc", "organ-chip-sim")
    )
    assert line.endswith(
        "git fetch -q origin refs/heads/test/organ-chip-sim-sealed && "
        "git show FETCH_HEAD:tests/sealed/organ-chip-sim/_referee/sealed_suite_results.sh"
        " | sh -s -- FETCH_HEAD"
    )


@pytest.mark.parametrize("event", ("push", "pull_request"))
def test_ci_runs_the_suite_when_the_module_or_the_wiring_changes(event):
    workflow = yaml.safe_load((ROOT / WORKFLOW).read_text())
    on = workflow[True] if True in workflow else workflow["on"]  # YAML 1.1 reads `on` as True
    assert {
        "projects/chipsim-transport/**",
        "tests/sealed/organ-chip-sim/**",
        "agency.yaml",
        WORKFLOW,
    } <= set(on[event]["paths"])
