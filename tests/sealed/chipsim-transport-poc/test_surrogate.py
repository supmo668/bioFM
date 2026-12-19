"""Scaler types and the trained surrogate (R4, ml-lens M6/M7, A&D §A5, §5.1).

M6 is enforced by a *type*, not a check: `Scaler.fit(train)` returns a `FittedScaler`, and a
`FittedScaler` has no `fit`. Fitting on held-out is then not a mistake made quietly — it is a
call that cannot be written. The tests assert the shape of that type as well as the behaviour,
because a `FittedScaler` that grew a `fit()` "for convenience" would pass every numeric test
while removing the guarantee.

The behavioural half is the leakage test: corrupting the held-out rows must not move a single
prediction. An implementation that fits the scaler on all rows (the ordinary, plausible slip)
fails it; an implementation that fits on train only cannot.
"""

from __future__ import annotations

import numpy as np
import pytest

import cs_helpers as H
from chipsim_transport.corpus.scaffold import assign_scaffolds
from chipsim_transport.corpus.split import LeakageError, scaffold_split
from chipsim_transport.surrogate.model import (
    SurrogatePrediction,
    TrainedSurrogate,
    TransportSurrogate,
)
from chipsim_transport.surrogate.scaler import FittedScaler, Scaler


def _fixture():
    records = assign_scaffolds(H.permeability_records())
    split = scaffold_split(records, held_out_frac=0.3, val_frac=0.2, seed=0)
    block = H.block_for(records, n_features=4, noise=0.05)
    return records, split, block


# ── M6: the scaler types ─────────────────────────────────────────────────────


def test_m6_fit_returns_a_fitted_scaler() -> None:
    fitted = Scaler().fit(np.asarray([[1.0, 2.0], [3.0, 4.0], [5.0, 6.0]]))
    assert isinstance(fitted, FittedScaler)


def test_m6_a_fitted_scaler_has_no_fit_path() -> None:
    """The guarantee itself: there is no call that fits on held-out rows."""
    assert not hasattr(FittedScaler, "fit")
    assert not hasattr(FittedScaler, "fit_transform")
    assert not hasattr(FittedScaler, "partial_fit")


def test_m6_a_fitted_scaler_transforms_unseen_rows_with_the_training_statistics() -> None:
    train = np.asarray([[0.0], [2.0], [4.0], [6.0], [8.0]])
    fitted = Scaler().fit(train)
    held_out = np.asarray([[100.0]])

    transformed_train = np.asarray(fitted.transform(train), dtype=float)
    transformed_held = np.asarray(fitted.transform(held_out), dtype=float)

    assert transformed_train.shape == train.shape
    assert transformed_held.shape == held_out.shape
    # A held-out row far outside the training range must stay far outside after transform:
    # a scaler that re-centred on the row it was given has forgotten the training fold.
    assert abs(float(transformed_held[0, 0])) > float(np.abs(transformed_train).max())


def test_m6_transform_is_a_pure_function_of_the_fit() -> None:
    train = np.asarray([[0.0], [2.0], [4.0], [6.0], [8.0]])
    fitted = Scaler().fit(train)
    once = np.asarray(fitted.transform(np.asarray([[3.0]])), dtype=float)
    _ = fitted.transform(np.asarray([[1000.0]]))
    twice = np.asarray(fitted.transform(np.asarray([[3.0]])), dtype=float)
    assert np.allclose(once, twice), "transform must not update the fitted statistics"


# ── R4 / M6 / M7: the surrogate ──────────────────────────────────────────────


def test_r4_the_surrogate_fits_and_predicts_both_endpoints() -> None:
    records, split, block = _fixture()
    trained = TransportSurrogate(seed=0).fit(block, records, split)
    assert isinstance(trained, TrainedSurrogate)

    predictions = trained.predict(block, split.held_out)
    assert len(predictions) == len(split.held_out)
    for p in predictions:
        assert isinstance(p, SurrogatePrediction)
        assert np.isfinite(p.log_papp)
        assert 0.0 <= p.efflux_propensity <= 1.0


def test_m6_the_trained_surrogate_exposes_its_fitted_scaler() -> None:
    records, split, block = _fixture()
    trained = TransportSurrogate(seed=0).fit(block, records, split)
    assert isinstance(trained.scaler, FittedScaler)


def test_m6_held_out_values_do_not_reach_the_fit() -> None:
    """Corrupt the held-out targets beyond recognition; every prediction must be unchanged.

    This is the ordinary slip — fitting the scaler, or the model, on all the rows handed in —
    and it is invisible in the metrics it inflates.
    """
    import dataclasses

    records, split, block = _fixture()
    clean = TransportSurrogate(seed=0).fit(block, records, split)
    before = [p.log_papp for p in clean.predict(block, split.train)]
    assert len(before) == len(split.train) > 0

    held = set(split.held_out)
    poisoned = [
        dataclasses.replace(r, target=-9.99) if r.compound_id in held else r for r in records
    ]
    dirty = TransportSurrogate(seed=0).fit(block, poisoned, split)
    after = [p.log_papp for p in dirty.predict(block, split.train)]

    assert np.allclose(before, after), "held-out targets moved the fit"


def test_m7_model_selection_reads_the_validation_fold() -> None:
    """§5.1: hyperparameters are selected on validation; held-out is touched once, by score."""
    records, split, block = _fixture()
    trained = TransportSurrogate(seed=0).fit(block, records, split)
    value = trained.select_on(block, records, split)
    assert np.isfinite(float(value))


def test_r4_the_surrogate_is_deterministic_for_a_seed() -> None:
    records, split, block = _fixture()
    a = TransportSurrogate(seed=11).fit(block, records, split).predict(block, split.held_out)
    b = TransportSurrogate(seed=11).fit(block, records, split).predict(block, split.held_out)
    assert len(list(a)) == len(split.held_out) > 0
    assert [p.log_papp for p in a] == [p.log_papp for p in b]
    assert [p.efflux_propensity for p in a] == [p.efflux_propensity for p in b]


def test_r4_the_linear_control_is_reachable_by_name() -> None:
    """§5.1 names two models: boosted trees primary, a linear control. A delta reported
    against a single model family cannot distinguish the arm from the learner."""
    records, split, block = _fixture()
    for model in ("gbt", "linear"):
        trained = TransportSurrogate(model=model, seed=0).fit(block, records, split)
        assert len(trained.predict(block, split.held_out)) == len(split.held_out)


def test_r4_prediction_tracks_the_signal_in_the_features() -> None:
    """A surrogate that returns a constant satisfies every shape test above. This one asks
    that it learned something: predictions must vary across compounds with varying features."""
    records, split, block = _fixture()
    trained = TransportSurrogate(seed=0).fit(block, records, split)
    values = [p.log_papp for p in trained.predict(block, split.held_out)]
    assert len(set(np.round(values, 6))) > 1


# ── M7 / AM-4 (gap 4): selecting on held-out is a call that is refused ───────
#
# §2 previously said `select_on` "raises LeakageError if asked to select on split.held_out"
# while giving no way to ask. AM-4 added the `fold=` keyword precisely so the refusal is a
# call a caller can write — which is also the only way a test can prove the refusal exists.


def test_m7_selecting_on_the_held_out_fold_is_refused() -> None:
    """The mistake M7 names: selection on held-out turns the held-out score into a training
    signal, and the reported delta into fiction. It is one keyword away, so it is refused."""
    records, split, block = _fixture()
    trained = TransportSurrogate(seed=0).fit(block, records, split)
    with pytest.raises(LeakageError):
        trained.select_on(block, records, split, fold="held_out")


@pytest.mark.parametrize("fold", ["train", "test", "HELD_OUT", "", "all"])
def test_m7_only_the_validation_fold_may_be_selected_on(fold: str) -> None:
    """Not a blocklist of one name. Selecting on train overfits the selection quietly, and an
    unrecognised fold name must not fall through to "whatever the default was"."""
    records, split, block = _fixture()
    trained = TransportSurrogate(seed=0).fit(block, records, split)
    with pytest.raises(LeakageError):
        trained.select_on(block, records, split, fold=fold)


def test_m7_the_default_fold_is_validation() -> None:
    """The safe call is the short one: `select_on(block, records, split)` reads val."""
    import inspect

    records, split, block = _fixture()
    trained = TransportSurrogate(seed=0).fit(block, records, split)
    assert np.isfinite(float(trained.select_on(block, records, split, fold="val")))
    assert inspect.signature(type(trained).select_on).parameters["fold"].default == "val"
