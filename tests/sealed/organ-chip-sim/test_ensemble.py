"""`SurrogateEnsemble` — within-ensemble uncertainty U1 (A&D §2.4, §5.1; R2, M6/M7, §A3).

This is the one genuinely new modelling surface. The contract (§2.4) is: K `TransportSurrogate`,
each fit on an **independent bootstrap resample of `split.train`**, `predict` returning the mean
and the between-member SD (ddof=1). Two invariants are sharper than "returns a number":

* **K-3b (the review's CRITICAL finding).** On a fixture whose train rows genuinely vary the SD
  must be **strictly > 0**. A seed-only / `subsample=1.0` ensemble over the inherited estimators
  collapses to SD == 0 — a vacuous uncertainty — and must fail here, not merely be `>= 0`.
* **M6/M7.** Every member is fit on the train fold only; corrupting the held-out targets must not
  move one prediction, and the ensemble exposes no `select_on` (selection stays single-model on
  val).
"""

from __future__ import annotations

import dataclasses

import numpy as np
import pytest

import cs_helpers as H
from chipsim_transport.env.outcome import EnsemblePrediction
from chipsim_transport.surrogate.ensemble import SurrogateEnsemble


def _fit(*, seed: int = 0, k: int = 5, subsample: float = 0.8, records=None, split=None, block=None):
    if block is None:
        block, records, split = H.ensemble_fixture(seed=seed)
    return SurrogateEnsemble.fit(
        block,
        records,
        split,
        model="gbt",
        seed=seed,
        k=k,
        subsample=subsample,
        max_features=0.8,
    )


def test_r2_fit_returns_an_ensemble_and_predict_returns_ensemble_predictions() -> None:
    block, records, split = H.ensemble_fixture()
    ens = _fit(block=block, records=records, split=split)
    assert isinstance(ens, SurrogateEnsemble)
    preds = ens.predict(block, split.held_out)
    assert len(preds) == len(split.held_out) > 0
    for p in preds:
        assert isinstance(p, EnsemblePrediction)


def test_r2_predict_reports_a_finite_mean_and_a_finite_sd() -> None:
    block, records, split = H.ensemble_fixture()
    ens = _fit(block=block, records=records, split=split)
    for p in ens.predict(block, split.held_out):
        assert np.isfinite(p.log_papp_mean)
        assert np.isfinite(p.log_papp_sd)
        assert p.log_papp_sd >= 0.0
        assert p.papp_cm_s_mean == pytest.approx(10.0 ** p.log_papp_mean)


def test_r2_n_members_equals_k_and_uncertainty_is_within_ensemble() -> None:
    block, records, split = H.ensemble_fixture()
    ens = _fit(block=block, records=records, split=split, k=5)
    for p in ens.predict(block, split.held_out):
        assert p.n_members == 5
        assert p.uncertainty_kind == "within_ensemble"


def test_r2_a_non_degenerate_fixture_gives_strictly_positive_sd() -> None:
    """K-3b: the uncertainty must be real. A bagged ensemble over varying train rows disagrees
    about at least one compound; a collapsed (SD == 0) ensemble fails the gate."""
    block, records, split = H.ensemble_fixture(noise=0.15)
    ens = _fit(block=block, records=records, split=split, k=5, subsample=0.8)
    sds = [p.log_papp_sd for p in ens.predict(block, split.held_out)]
    assert max(sds) > 0.0, "a zero-spread ensemble reports a vacuous within-ensemble uncertainty"


def test_r5_the_ensemble_is_deterministic_for_a_seed() -> None:
    block, records, split = H.ensemble_fixture()
    a = _fit(block=block, records=records, split=split, seed=11).predict(block, split.held_out)
    b = _fit(block=block, records=records, split=split, seed=11).predict(block, split.held_out)
    assert [p.log_papp_mean for p in a] == [p.log_papp_mean for p in b]
    assert [p.log_papp_sd for p in a] == [p.log_papp_sd for p in b]


def test_m6_every_member_is_fit_on_the_train_fold_only() -> None:
    """Corrupt the held-out targets beyond recognition; every train prediction must be unchanged.
    If any of the K members touched a held-out row the poisoned fit would move the predictions —
    the ordinary, invisible slip M6 names, now across a whole ensemble."""
    block, records, split = H.ensemble_fixture()
    clean = _fit(block=block, records=records, split=split, seed=3)
    before = [p.log_papp_mean for p in clean.predict(block, split.train)]
    assert len(before) == len(split.train) > 0

    held = set(split.held_out)
    poisoned = [
        dataclasses.replace(r, target=-9.99) if r.compound_id in held else r for r in records
    ]
    dirty = _fit(block=block, records=poisoned, split=split, seed=3)
    after = [p.log_papp_mean for p in dirty.predict(block, split.train)]
    assert np.allclose(before, after), "held-out targets reached the ensemble fit"


def test_m7_the_ensemble_exposes_no_select_on() -> None:
    """§2.4/§5.1: model selection stays single-model on val; the ensemble must not grow a path
    that selects K members against any fold."""
    assert not hasattr(SurrogateEnsemble, "select_on")


def test_a3_fit_refuses_a_synthetic_feature_block() -> None:
    """§A3: synthetic data may reach a test and may never reach a result. The ensemble the env
    fits at `reset` refuses a synthetic block exactly as the landed `score()` does, so no
    agent-invented number can flow into a prediction."""
    block, records, split = H.ensemble_fixture()
    synthetic = H.block_for(records, synthetic=True)
    with pytest.raises(RuntimeError) as exc:
        SurrogateEnsemble.fit(
            synthetic, records, split, model="gbt", seed=0, k=5, subsample=0.8, max_features=0.8
        )
    # Guard against a false pass from an unrelated RuntimeError: the refusal must be about the
    # synthetic flag, as the landed `EvalHarness.score` / report writer phrase it.
    assert "synthetic" in str(exc.value).lower()
