"""The molab pause-and-prompt seam (A&D §2.5, §7; D-3, approval row 3; R6).

The refine (D-3, principal ruling) changes a stale molab session from "raise" to "pause and
prompt the owner to renew", and removes the Infisical source: the token is an owner-supplied
session credential, never a vault read. Phase A seals three things this suite can check without a
live sandbox, driving a real local origin so the mapping is tested through whatever HTTP client
the implementation chose:

* the operator-facing probe strings no longer point the owner at "Infisical /dev/molab" (§2.5);
* a 410/401 is still **not** an availability finding (410 != finding, preserved), while a 5xx
  still is (unchanged); and
* the probe never leaks the token into any operator-visible string (preserved).

`TokenRenewalRequired`'s own shape (host netloc, leg, no token) is sealed in `test_outcome.py`.
"""

from __future__ import annotations

import pytest

import cs_helpers as H
from chipsim_transport.runners.base import RunnerState
from chipsim_transport.runners.molab import MolabRunner


def test_r6_the_unconfigured_probe_does_not_name_infisical() -> None:
    """§2.5: a missing-credential message must use the owner-renewal framing, not point at a
    vault the design does not use."""
    health = MolabRunner(url="", token="").probe()
    assert "infisical" not in health.detail.lower()


@pytest.mark.parametrize("status", [410, 401, 403])
def test_r6_a_credential_probe_does_not_name_infisical(status: int) -> None:
    with H.http_origin(status) as base:
        health = MolabRunner(url=base, token=H.FIXTURE_TOKEN).probe()
    assert "infisical" not in health.detail.lower()


def test_r6_a_terminated_sandbox_is_not_an_availability_finding() -> None:
    """410: our pointer is stale, not evidence molab is down. Reading it as a finding would turn
    a free credential refresh into a billed escalation."""
    with H.http_origin(410) as base:
        health = MolabRunner(url=base, token=H.FIXTURE_TOKEN).probe()
    assert health.state is RunnerState.TERMINATED
    assert health.justifies_finding is False


@pytest.mark.parametrize("status", [401, 403])
def test_r6_an_unauthorised_sandbox_is_not_an_availability_finding(status: int) -> None:
    with H.http_origin(status) as base:
        health = MolabRunner(url=base, token=H.FIXTURE_TOKEN).probe()
    assert health.state is RunnerState.UNAUTHORISED
    assert health.justifies_finding is False


def test_r6_a_5xx_still_justifies_a_finding() -> None:
    """The one state that is evidence about the runner itself — preserved by the refine."""
    with H.http_origin(503) as base:
        health = MolabRunner(url=base, token=H.FIXTURE_TOKEN).probe()
    assert health.state is RunnerState.DOWN
    assert health.justifies_finding is True


def test_r6_the_probe_never_leaks_the_token() -> None:
    with H.http_origin(410) as base:
        runner = MolabRunner(url=base, token=H.FIXTURE_TOKEN)
        health = runner.probe()
    assert H.FIXTURE_TOKEN not in health.detail
    assert H.FIXTURE_TOKEN not in runner.host
    assert H.FIXTURE_TOKEN not in repr(health)
