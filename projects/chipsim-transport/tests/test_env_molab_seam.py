"""P3.2 — the molab pause-and-prompt seam (A&D §2.5, §7, D-3; approval row 3).

A stale session (410/401/403) PAUSES the GPU leg and surfaces a
`TokenRenewalRequired` (host netloc + leg, never the token) plus an UNAVAILABLE
LBM block; it writes no ledger finding, reads no vault, and never constructs a
`VertexRunner`. A genuine 5xx still classifies DOWN. No probe/error string names
Infisical (the owner-renewal framing of approval row 3).
"""

from __future__ import annotations

import inspect
from pathlib import Path

import pytest

from chipsim_transport.env.config import EnvConfig
from chipsim_transport.env.environment import TransportEnv
from chipsim_transport.env.outcome import TokenRenewalRequired
from chipsim_transport.runners.base import GpuLeg, RunnerHealth, RunnerState
from chipsim_transport.runners.molab import MolabRunner

MODULE_ROOT = Path(__file__).resolve().parents[1]


def _env() -> TransportEnv:
    cfg = EnvConfig.build(module_root=MODULE_ROOT, fetch=lambda a: "MELEEACDEFGHIK")
    return TransportEnv.configure(cfg)


class _FakeRunner:
    def __init__(self, state: RunnerState) -> None:
        self._state = state
        self.host = "sandbox.sb.molab.run"

    def probe(self) -> RunnerHealth:
        return RunnerHealth(
            state=self._state, detail=f"simulated {self._state.value} at {self.host}"
        )


@pytest.mark.parametrize("state", [RunnerState.TERMINATED, RunnerState.UNAUTHORISED])
def test_stale_session_pauses_with_renewal_and_unavailable_block(state) -> None:
    renewal, block = _env().resolve_lbm_session(_FakeRunner(state), GpuLeg.CORPUS_PASS)
    assert isinstance(renewal, TokenRenewalRequired)
    assert renewal.host == "sandbox.sb.molab.run"
    assert renewal.leg is GpuLeg.CORPUS_PASS
    assert not hasattr(renewal, "token")  # the token is never carried
    assert block is not None and not block.available
    assert "Infisical" not in (block.reason or "")


def test_down_is_not_a_renewal_but_still_unavailable() -> None:
    renewal, block = _env().resolve_lbm_session(_FakeRunner(RunnerState.DOWN), GpuLeg.CORPUS_PASS)
    assert renewal is None  # a genuine outage is not a credential renewal
    assert block is not None and not block.available


def test_ready_session_lets_the_caller_run_the_lbm_leg() -> None:
    renewal, block = _env().resolve_lbm_session(_FakeRunner(RunnerState.READY), GpuLeg.SANITY_PROBE)
    assert renewal is None and block is None


def test_classify_410_terminated_401_unauth_5xx_down() -> None:
    r = MolabRunner(url="https://x.sb.molab.run", token="t")
    assert r._classify(410).state is RunnerState.TERMINATED
    assert r._classify(401).state is RunnerState.UNAUTHORISED
    assert r._classify(503).state is RunnerState.DOWN
    # Only DOWN justifies a finding; a stale session never does.
    assert r._classify(410).justifies_finding is False
    assert r._classify(401).justifies_finding is False
    assert r._classify(503).justifies_finding is True


def test_no_probe_or_error_string_names_infisical() -> None:
    r = MolabRunner(url="https://x.sb.molab.run", token="t")
    assert "Infisical" not in r._classify(410).detail
    assert "Infisical" not in r._classify(401).detail
    assert "Infisical" not in MolabRunner(url="", token="").probe().detail
    # The whole module is scrubbed (approval row 3): no owner is ever pointed at
    # a vault the design does not use.
    assert "Infisical" not in inspect.getsource(MolabRunner)
    import chipsim_transport.runners.molab as molab_mod

    assert "Infisical" not in inspect.getsource(molab_mod)


def test_token_never_leaks_in_classification_or_renewal() -> None:
    r = MolabRunner(url="https://x.sb.molab.run", token="SECRET-TOKEN")
    assert "SECRET-TOKEN" not in r._classify(410).detail
    renewal = TokenRenewalRequired(host=r.host, leg=GpuLeg.CORPUS_PASS)
    assert "SECRET-TOKEN" not in str(renewal)


# -------------------------------------------------- Phase-5 defect: F-NETLOC


def test_host_is_the_hostname_never_embedded_userinfo() -> None:
    """F-NETLOC: `host` uses `urlparse().hostname`, so a URL that embedded
    credentials (`user:pass@`) could never leak them through a logged host.
    `netloc` keeps userinfo and the port; `hostname` is just the host."""
    r = MolabRunner(url="https://user:sEcReT@sb-abc.sb.molab.run:8443", token="t")
    assert r.host == "sb-abc.sb.molab.run"
    assert "sEcReT" not in r.host
    assert "user" not in r.host
    assert "8443" not in r.host


# --------------------------------------------------- Phase-5 defect: F-SCHEME


def test_non_https_url_is_refused_before_the_token_is_sent(monkeypatch) -> None:
    """F-SCHEME: a non-https `MOLAB_M8_URL` must be refused by `probe()` BEFORE
    the owner's bearer token is put on the wire. If the scheme check fired after
    the request, the token would already have left over cleartext http."""
    import requests

    def _must_not_be_called(*a, **k):  # pragma: no cover - asserts it is unused
        raise AssertionError("requests.get must not run for a non-https URL")

    monkeypatch.setattr(requests, "get", _must_not_be_called)

    r = MolabRunner(url="http://sb-abc.sb.molab.run", token="SECRET-TOKEN")
    health = r.probe()
    assert not health.usable
    assert health.justifies_finding is False  # a misconfig, never an outage finding
    assert "https" in health.detail.lower()
    assert "SECRET-TOKEN" not in health.detail


def test_https_url_still_probes_normally(monkeypatch) -> None:
    import requests

    class _Resp:
        status_code = 200

    monkeypatch.setattr(requests, "get", lambda *a, **k: _Resp())
    r = MolabRunner(url="https://sb-abc.sb.molab.run", token="t")
    assert r.probe().state is RunnerState.READY


# -------------------------------------------------- Phase-5 defect: F-MOLAB-ID


def test_module_docstring_names_the_right_requirement() -> None:
    """F-MOLAB-ID: the molab runner closes R6 (molab-first, $0-expected, session
    token at runtime). R9 is the Phase-B generator (no design here), so the
    docstring must not misattribute this module to it."""
    import chipsim_transport.runners.molab as molab_mod

    assert molab_mod.__doc__ is not None
    first_line = molab_mod.__doc__.strip().splitlines()[0]
    assert "R6" in first_line
    assert "R9" not in first_line
