"""Runner health: the 410/5xx distinction the escalation decision hangs on (R2, §A2.4).

A&D §A2.4 is the whole reason `RunnerState` has four members instead of two. The measured
state of molab (M-4) is a *terminated sandbox* — a stale credential the board refreshes for
free. Reading that as an availability finding would convert a free fix into a billed
escalation: spending money to avoid asking for a token. So only `DOWN` justifies a finding,
and `probe()` has to tell the cases apart from the response itself.

`probe()` is exercised against a real loopback HTTP origin rather than a patched client,
because §2 does not say which HTTP client `MolabRunner` uses and this suite may not look.
"""

from __future__ import annotations

import pytest

import cs_helpers as H
from chipsim_transport.runners.base import GpuJob, GpuLeg, GpuResult, RunnerHealth, RunnerState
from chipsim_transport.runners.molab import MolabRunner

TOKEN = "fixture-token-not-a-credential"


@pytest.mark.parametrize(
    ("state", "usable", "justifies"),
    [
        (RunnerState.READY, True, False),
        (RunnerState.TERMINATED, False, False),
        (RunnerState.UNAUTHORISED, False, False),
        (RunnerState.DOWN, False, True),
    ],
)
def test_r2_only_down_justifies_a_finding(state: RunnerState, usable: bool, justifies: bool) -> None:
    health = RunnerHealth(state=state, detail=f"HTTP fixture {state}")
    assert health.usable is usable
    assert health.justifies_finding is justifies


@pytest.mark.parametrize(
    ("status", "expected"),
    [
        (200, RunnerState.READY),
        (410, RunnerState.TERMINATED),
        (401, RunnerState.UNAUTHORISED),
        (403, RunnerState.UNAUTHORISED),
        (500, RunnerState.DOWN),
        (503, RunnerState.DOWN),
    ],
)
def test_r2_probe_maps_the_response_to_a_state(status: int, expected: RunnerState) -> None:
    with H.http_origin(status) as url:
        health = MolabRunner(url, TOKEN).probe()
    assert health.state == expected
    assert health.detail, "a health must carry a human-readable detail"


def test_r2_a_terminated_sandbox_is_not_an_availability_finding() -> None:
    """The M-4 state, end to end: 410 must not reach the ledger as a finding."""
    with H.http_origin(410) as url:
        health = MolabRunner(url, TOKEN).probe()
    assert health.state == RunnerState.TERMINATED
    assert health.justifies_finding is False
    assert health.usable is False


def test_r2_an_unauthorised_sandbox_is_not_an_availability_finding() -> None:
    """A credential problem is reported and fixed for free; it is never billed around."""
    with H.http_origin(403) as url:
        health = MolabRunner(url, TOKEN).probe()
    assert health.justifies_finding is False


def test_r2_a_down_sandbox_is_the_one_state_that_justifies_a_finding() -> None:
    with H.http_origin(503) as url:
        health = MolabRunner(url, TOKEN).probe()
    assert health.state == RunnerState.DOWN
    assert health.justifies_finding is True


def test_r2_probe_does_not_raise_on_a_failing_origin() -> None:
    """`probe()` reports; it is `run()` that raises. A probe that threw would make the
    policy's "ask the runner how it is" step itself a failure path."""
    with H.http_origin(500) as url:
        MolabRunner(url, TOKEN).probe()


def test_r2_probe_carries_the_status_into_the_detail() -> None:
    """§2's example detail is "HTTP 410 sandbox terminated": the evidence a ledger row
    would quote has to come from somewhere."""
    with H.http_origin(410) as url:
        health = MolabRunner(url, TOKEN).probe()
    assert "410" in health.detail


def test_r2_a_gpu_job_is_opaque_to_the_policy() -> None:
    job = GpuJob(leg=GpuLeg.SANITY_PROBE, payload={"anything": [1, 2, 3]}, compound_ids=("a", "b"))
    assert job.leg == GpuLeg.SANITY_PROBE
    assert job.payload["anything"] == [1, 2, 3]
    assert job.compound_ids == ("a", "b")


def test_r2_a_gpu_result_defaults_to_no_spend() -> None:
    """R2 acceptance 4: a leg that completes on molab is accounted at $0."""
    result = GpuResult(leg=GpuLeg.CORPUS_PASS, rows={"a": (1.0,)}, seconds=1.5)
    assert result.usd == 0.0
    assert result.seconds == 1.5
    assert result.peak_vram_gb is None
