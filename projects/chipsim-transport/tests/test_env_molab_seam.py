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


# -------------------------------------------------------- probe is scheme-blind

# R6 pins `probe()` as the liveness classifier: it reads the HTTP status and
# maps it to a RunnerState regardless of URL scheme (a session URL is always
# owner-supplied as https). The bearer-token cleartext guard lives at the heavy
# execution call sites instead (F-SCHEME scoped to the co-fold path) — see
# `test_molab_sandbox_calls_refuse_a_non_https_url` in test_runners.py.
#
# N-3 (never leak the token): classification is scheme-blind, but the *token* is
# not. `probe()` attaches the bearer header only over https; on a cleartext
# (`http://`) URL it probes UNAUTHENTICATED and still classifies by HTTP status,
# so the owner's session token never transits cleartext — not even on the one
# probe request `run()` issues before the execution-path guard fires.


def test_https_url_still_probes_normally(monkeypatch) -> None:
    import requests

    class _Resp:
        status_code = 200

    monkeypatch.setattr(requests, "get", lambda *a, **k: _Resp())
    r = MolabRunner(url="https://sb-abc.sb.molab.run", token="t")
    assert r.probe().state is RunnerState.READY


def test_probe_never_sends_the_token_over_cleartext(monkeypatch) -> None:
    """N-3 / CWE-319: `run()` calls `probe()` before the execution-path
    `_require_https()` guard, so if `probe()` attached the bearer token on a
    cleartext URL the owner's session token would leave the process over http on
    the very first request. The token must never be put on a non-https wire."""
    import requests

    secret = "super-secret-session-token"
    seen: dict[str, object] = {}

    class _Resp:
        status_code = 200

    def _capture(url, *, headers=None, timeout=None, **k):
        seen["url"] = url
        seen["headers"] = headers or {}
        return _Resp()

    monkeypatch.setattr(requests, "get", _capture)
    r = MolabRunner(url="http://sb-abc.sb.molab.run", token=secret)
    health = r.probe()

    # The request was still made (liveness is scheme-blind) and classified...
    assert seen["url"] == "http://sb-abc.sb.molab.run/"
    assert health.state is RunnerState.READY
    # ...but the token never went on the cleartext wire.
    auth = str(seen["headers"].get("Authorization", ""))  # type: ignore[union-attr]
    assert secret not in auth
    assert "Bearer" not in auth


def test_non_https_url_still_classifies_by_status(monkeypatch) -> None:
    """F-SCHEME scoping: a non-https URL must NOT short-circuit `probe()` to a
    refusal (that broke the sealed molab/R6 liveness contract). It still reads
    the HTTP status and maps it — here 410 → TERMINATED (renew the session)."""
    import requests

    class _Resp:
        status_code = 410

    monkeypatch.setattr(requests, "get", lambda *a, **k: _Resp())
    r = MolabRunner(url="http://sb-abc.sb.molab.run", token="t")
    assert r.probe().state is RunnerState.TERMINATED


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
