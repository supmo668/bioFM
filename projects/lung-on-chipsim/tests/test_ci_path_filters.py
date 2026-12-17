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


@pytest.mark.parametrize("workflow", PINNED_WORKFLOWS)
@pytest.mark.parametrize("event", ("push", "pull_request"))
def test_agency_yaml_is_in_the_path_filter(workflow, event):
    wf = yaml.safe_load((WORKFLOWS / workflow).read_text())
    on = wf[True] if True in wf else wf["on"]  # YAML 1.1 reads a bare `on` key as True
    assert "agency.yaml" in on[event]["paths"], (
        f"{workflow}: agency.yaml missing from {event}.paths"
    )
