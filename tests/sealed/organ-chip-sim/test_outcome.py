"""The typed outcomes `env/outcome.py` exports (A&D §2.1; R1, R2, R3, R6).

These are the shapes `observe`/`score` return and the error `reset` raises; the suite pins them
directly because the rest of the suite builds on them, and because a type that quietly changed
shape (a dropped `uncertainty_kind`, a `limitation` that is allowed to be empty, a renewal signal
that smuggles the token) is a methodology defect that no numeric test would catch.
"""

from __future__ import annotations

import pytest

import cs_helpers as H
from chipsim_transport.env.outcome import (
    EnsemblePrediction,
    EnvError,
    MalformedCompoundError,
    TokenRenewalRequired,
    TransportOutcome,
)
from chipsim_transport.runners.base import GpuLeg


def test_r2_ensemble_prediction_carries_the_two_heads_and_their_spread() -> None:
    p = H.ensemble_prediction(log_papp_mean=-6.0, log_papp_sd=0.25, n_members=5)
    assert p.log_papp_mean == -6.0
    assert p.log_papp_sd == 0.25
    assert p.efflux_propensity_mean == pytest.approx(0.3)
    assert p.efflux_propensity_sd == pytest.approx(0.05)
    assert p.n_members == 5


def test_r2_ensemble_prediction_papp_is_ten_to_the_log_mean() -> None:
    """§2.1: `papp_cm_s_mean` is `10**log_papp_mean` — the one linear-scale conversion."""
    p = H.ensemble_prediction(log_papp_mean=-6.0, papp_cm_s_mean=10.0 ** -6.0)
    assert p.papp_cm_s_mean == pytest.approx(10.0 ** p.log_papp_mean)


def test_r2_ensemble_prediction_names_its_uncertainty_within_ensemble() -> None:
    """§A2/§2.1: U1 must be labelled `within_ensemble`, never "the epistemic uncertainty"."""
    assert H.ensemble_prediction().uncertainty_kind == "within_ensemble"


def test_r2_ensemble_prediction_is_frozen() -> None:
    p = H.ensemble_prediction()
    with pytest.raises((AttributeError, TypeError)):
        p.log_papp_mean = -1.0  # type: ignore[misc]


def test_r1_transport_outcome_carries_prediction_limitation_seed_and_digest() -> None:
    out = H.transport_outcome()
    assert isinstance(out.prediction, EnsemblePrediction)
    assert out.limitation.strip()
    assert isinstance(out.seed, int)
    assert isinstance(out.config_digest, str)
    assert isinstance(out.equilibrium_fraction, float)
    assert isinstance(out.basolateral_exposure, float)


def test_r2_transport_outcome_with_an_empty_limitation_is_refused() -> None:
    """R2: the intestinal->lung limitation is on every result surface. An outcome that can carry
    an empty one is an outcome a report can render without it."""
    with pytest.raises((EnvError, ValueError)):
        H.transport_outcome(limitation="")


def test_r3_transport_outcome_anchor_delta_is_optional_and_defaults_to_none() -> None:
    """R3/§2.3: `anchor_delta` is present only when `score(include_anchor=True)` computed it;
    while the LBM arm is UNAVAILABLE it is honestly `None`, not a fabricated number."""
    assert H.transport_outcome().anchor_delta is None


def test_r1_malformed_compound_error_is_an_env_error_is_a_runtime_error() -> None:
    """R1: `reset` raises its own typed error, not the engine's `CorpusError`."""
    assert issubclass(MalformedCompoundError, EnvError)
    assert issubclass(EnvError, RuntimeError)


def test_r6_token_renewal_required_carries_host_and_leg() -> None:
    trr = TokenRenewalRequired(host="sandbox-x.sb.molab.run", leg=GpuLeg.CORPUS_PASS)
    assert isinstance(trr, RuntimeError)
    assert trr.host == "sandbox-x.sb.molab.run"
    assert trr.leg == GpuLeg.CORPUS_PASS


def test_r6_token_renewal_required_never_carries_the_token() -> None:
    """§2.5/§7: the renewal signal is surfaced to the owner; the token is never in it. `host` is a
    netloc, and no attribute or rendering of the signal may contain the token string."""
    token = "super-secret-molab-token-42"
    trr = TokenRenewalRequired(host="sandbox-x.sb.molab.run", leg=GpuLeg.CORPUS_PASS)
    assert "/" not in trr.host, "host is a netloc, not a full URL that might embed the token"
    for value in vars(trr).values():
        assert token not in str(value)
    assert token not in str(trr)
    assert token not in repr(trr)
