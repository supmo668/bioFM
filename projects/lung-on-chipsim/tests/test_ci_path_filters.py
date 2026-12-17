"""The referee-key pin tests run when agency.yaml alone changes (CONA-179, CONA-184).

Both workflows that run a referee-key pin test list agency.yaml in their push and pull_request
path filters. Dropping it would let a referee-key change land with no check run, silently, so this
test holds the filters themselves.
"""

from __future__ import annotations

from pathlib import Path

import pytest
import yaml

WORKFLOWS = Path(__file__).resolve().parents[3] / ".github" / "workflows"
PINNED_WORKFLOWS = ("chipsim-m1-inputs.yml", "perturb-seq-eval-tests.yml")
# Workflows outside the project that the chipsim suite reads (test_referee_runner.py, this file).
WORKFLOWS_READ_BY_CHIPSIM = (
    ".github/workflows/sealed-dir-guard.yml",
    ".github/workflows/perturb-seq-eval-tests.yml",
)


def _paths(workflow: str, event: str) -> list[str]:
    wf = yaml.safe_load((WORKFLOWS / workflow).read_text())
    on = wf[True] if True in wf else wf["on"]  # YAML 1.1 reads a bare `on` key as True
    return on[event]["paths"]


@pytest.mark.parametrize("workflow", PINNED_WORKFLOWS)
@pytest.mark.parametrize("event", ("push", "pull_request"))
def test_agency_yaml_is_in_the_path_filter(workflow, event):
    assert "agency.yaml" in _paths(workflow, event), (
        f"{workflow}: agency.yaml missing from {event}.paths"
    )


@pytest.mark.parametrize("read", WORKFLOWS_READ_BY_CHIPSIM)
@pytest.mark.parametrize("event", ("push", "pull_request"))
def test_chipsim_filter_lists_the_workflows_its_suite_reads(read, event):
    assert read in _paths("chipsim-m1-inputs.yml", event), (
        f"chipsim-m1-inputs.yml: {read} missing from {event}.paths"
    )
