"""The eval harness: seeds, spread, the integrity refusal and the honest-unavailable path.

Five plausible wrong implementations are targeted here:

1. a harness that averages five seeds and reports no spread (or reports a population SD, so
   the number nobody can reproduce looks tighter than it is — §2 pins ddof=1);
2. a harness with a single-seed path to fall into when seeds are scarce;
3. a harness that scores a `synthetic=True` block, which is how a fabricated LBM arm reaches
   a reported delta (§A3);
4. a harness that *raises* when an arm is unavailable, which would make the molab outage
   (M-4) fail the whole pipeline instead of producing the honest, publishable state AM-1
   decided on: score what is available, emit no delta for the pair, record the reason;
5. (AM-6) a harness that holds one scaffold split fixed across all five eval seeds and
   reseeds only the surrogate, so the across-seed SD the §6.3 null bar is calibrated against
   collapses to surrogate tie-break noise (~98× too tight) and a split artifact can cross the
   2×SD bar. `score`/`score_arm` therefore take no `split` argument: the harness derives
   `scaffold_split(records, seed=<eval seed>)` per seed, resampling the split (§6.2). The
   split's seed-sensitivity and per-seed disjointness are asserted in `test_split.py`.

Metric names: AM-4 (gap 2) pinned them. The first pass of this suite had to guess, and guessed
`"auc"` where the registered name is `roc_auc` — a drift that would have scored a metric the
bar has no direction for. They are now imported, never spelled, and `test_the_metric_vocabulary`
below asserts the vocabulary itself.

`EvalReport.arms` is nested `arm -> metric -> ArmScore` (AM-4): one run scores both permeability
metrics, which AM-1's flat mapping could not hold.
"""

from __future__ import annotations

import inspect
import statistics

import pytest

import cs_helpers as H
from chipsim_transport.corpus.scaffold import assign_scaffolds
from chipsim_transport.eval.harness import (
    METRIC_DIRECTION,
    METRIC_RMSE,
    METRIC_ROC_AUC,
    METRIC_SPEARMAN,
    ArmScore,
    ArmUnavailableError,
    EvalHarness,
    SeedError,
    SyntheticDataError,
)
from chipsim_transport.eval.nullbar import (
    HIGHER_IS_BETTER,
    LOWER_IS_BETTER,
    VERDICT_NEGATIVE,
    VERDICT_NULL,
    VERDICT_POSITIVE,
    NullBarError,
    load_null_bar,
)
from chipsim_transport.features.base import ARM_FALLBACK, ARM_LBM, FeatureBlock

SEEDS = (0, 1, 2, 3, 4)
METRIC = METRIC_RMSE

BAR = H.bar()


def fixture():
    # AM-6: the harness takes no `split` argument -- it derives
    # `scaffold_split(records, seed=<eval seed>)` for each eval seed itself, so a fixture
    # that handed in one fixed split would be testing an interface the contract removed.
    return assign_scaffolds(H.permeability_records())


def ok_blocks(records, *, noise=0.05):
    return {
        ARM_FALLBACK: H.block_for(records, arm=ARM_FALLBACK, noise=noise, seed=1),
        ARM_LBM: H.block_for(records, arm=ARM_LBM, noise=noise / 2, seed=2),
    }


# ── ArmScore arithmetic ──────────────────────────────────────────────────────


def test_r5_arm_score_mean_is_the_mean_of_its_seeds() -> None:
    score = ArmScore(arm=ARM_LBM, metric=METRIC, per_seed=(1.0, 2.0, 3.0, 4.0, 5.0))
    assert score.mean == pytest.approx(3.0)


def test_m8_spread_is_the_sample_standard_deviation() -> None:
    """ddof=1, as §2 pins it. The population SD of these five seeds is 1.4142; the sample SD
    is 1.5811. "An unstated ddof is a number nobody can reproduce" — and the population form
    reads tighter, which is the direction that flatters a delta."""
    per_seed = (1.0, 2.0, 3.0, 4.0, 5.0)
    score = ArmScore(arm=ARM_LBM, metric=METRIC, per_seed=per_seed)
    assert score.spread == pytest.approx(statistics.stdev(per_seed))
    assert score.spread != pytest.approx(statistics.pstdev(per_seed))


def test_m8_identical_seeds_have_zero_spread() -> None:
    score = ArmScore(arm=ARM_LBM, metric=METRIC, per_seed=(2.0,) * 5)
    assert score.spread == pytest.approx(0.0)


# ── The seed floor ───────────────────────────────────────────────────────────


def test_m8_min_seeds_is_five() -> None:
    assert EvalHarness.MIN_SEEDS == 5


@pytest.mark.parametrize("seeds", [(), (0,), (0, 1, 2, 3)])
def test_m8_score_arm_refuses_fewer_than_five_seeds(seeds) -> None:
    records = fixture()
    harness = EvalHarness(BAR)
    with pytest.raises(SeedError):
        harness.score_arm(
            ok_blocks(records)[ARM_FALLBACK], records, seeds=seeds, metric=METRIC
        )


@pytest.mark.parametrize("seeds", [(), (0,), (0, 1, 2, 3)])
def test_m8_score_refuses_fewer_than_five_seeds(seeds) -> None:
    """"In `score_arm` and `score` alike": the floor is not something a caller can route
    around by using the other entry point."""
    records = fixture()
    with pytest.raises(SeedError):
        EvalHarness(BAR).score(ok_blocks(records), records, seeds=seeds)


def test_m8_five_seeds_are_accepted_and_each_one_is_reported() -> None:
    records = fixture()
    score = EvalHarness(BAR).score_arm(
        ok_blocks(records)[ARM_FALLBACK], records, seeds=SEEDS, metric=METRIC
    )
    assert score.arm == ARM_FALLBACK
    assert score.metric == METRIC
    assert len(score.per_seed) == len(SEEDS)


# ── §A3: synthetic data never reaches a result ───────────────────────────────


def test_a3_scoring_a_synthetic_block_is_refused() -> None:
    records = fixture()
    blocks = ok_blocks(records)
    blocks[ARM_LBM] = H.block_for(records, arm=ARM_LBM, synthetic=True)
    with pytest.raises(SyntheticDataError):
        EvalHarness(BAR).score(blocks, records, seeds=SEEDS)


def test_a3_score_arm_refuses_a_synthetic_block_too() -> None:
    records = fixture()
    block = H.block_for(records, arm=ARM_LBM, synthetic=True)
    with pytest.raises(SyntheticDataError):
        EvalHarness(BAR).score_arm(block, records, seeds=SEEDS, metric=METRIC)


def test_a3_one_synthetic_block_poisons_the_whole_scoring_call() -> None:
    """Not "score the clean arm and drop the other": a run that scored half a fabricated
    pair would report a delta against nothing and call it a result."""
    records = fixture()
    blocks = ok_blocks(records)
    blocks[ARM_LBM] = H.block_for(records, arm=ARM_LBM, synthetic=True)
    with pytest.raises(SyntheticDataError):
        EvalHarness(BAR).score(blocks, records, seeds=SEEDS)


# ── The unavailable arm: complete and say what is missing ────────────────────


def test_a3_an_unavailable_arm_completes_the_run_and_records_its_reason() -> None:
    records = fixture()
    blocks = ok_blocks(records)
    blocks[ARM_LBM] = FeatureBlock.unavailable(ARM_LBM, "molab terminated (HTTP 410)")

    report = EvalHarness(BAR).score(blocks, records, seeds=SEEDS)

    assert ARM_FALLBACK in report.arms
    assert report.arms[ARM_FALLBACK][METRIC_RMSE].arm == ARM_FALLBACK
    assert ARM_LBM in report.unavailable
    assert "410" in report.unavailable[ARM_LBM]
    assert report.deltas == ()
    assert tuple(report.seeds) == SEEDS
    assert report.complete is False, "an incomplete run must say so; it is a reportable state"


def test_a3_an_unavailable_arm_is_never_scored_as_zero() -> None:
    """The fabrication this forbids is quiet: an arm scored at 0.0 is a number, and a
    delta against it is a finding about nothing."""
    records = fixture()
    blocks = ok_blocks(records)
    blocks[ARM_LBM] = FeatureBlock.unavailable(ARM_LBM, "no runner")
    report = EvalHarness(BAR).score(blocks, records, seeds=SEEDS)
    assert ARM_FALLBACK in report.arms
    assert ARM_LBM not in report.arms


def test_r5_two_available_arms_produce_a_delta_with_a_verdict() -> None:
    records = fixture()
    report = EvalHarness(BAR).score(ok_blocks(records), records, seeds=SEEDS)
    assert set(report.arms) == {ARM_FALLBACK, ARM_LBM}
    assert dict(report.unavailable) == {}
    assert report.complete is True
    assert len(report.deltas) >= 1
    for delta in report.deltas:
        assert delta.verdict in {VERDICT_POSITIVE, VERDICT_NULL, VERDICT_NEGATIVE}
        assert delta.null_bar == BAR
        assert delta.verdict == BAR.verdict(delta.value, delta.spread, delta.metric)
        assert delta.is_null is (delta.verdict == VERDICT_NULL)


def test_r5_a_run_scores_both_permeability_metrics() -> None:
    """§6.1 asks for RMSE *and* Spearman on one run, which is why AM-4 nested `arms` by
    metric. A report that can hold only one score per arm quietly drops the second endpoint."""
    records = fixture()
    report = EvalHarness(BAR).score(ok_blocks(records), records, seeds=SEEDS)
    for arm in (ARM_FALLBACK, ARM_LBM):
        assert set(report.arms[arm]) == {METRIC_RMSE, METRIC_SPEARMAN}
        for metric, score in report.arms[arm].items():
            assert score.metric == metric
            assert score.arm == arm
    assert {d.metric for d in report.deltas} == {METRIC_RMSE, METRIC_SPEARMAN}


def test_r5_the_metrics_a_run_exercises_are_the_run_s_to_choose() -> None:
    """`metrics=` is an argument because which head a run scores is a property of the run.
    Asking for one metric must produce exactly that one, not the default pair."""
    records = fixture()
    report = EvalHarness(BAR).score(
        ok_blocks(records), records, seeds=SEEDS, metrics=(METRIC_SPEARMAN,)
    )
    assert set(report.arms[ARM_FALLBACK]) == {METRIC_SPEARMAN}
    assert {d.metric for d in report.deltas} == {METRIC_SPEARMAN}


def test_r5_an_unknown_metric_name_is_refused() -> None:
    """A metric outside the registered vocabulary is not a spelling difference: the bar has
    no direction for it, so no verdict computed on it means anything."""
    records = fixture()
    with pytest.raises(ValueError):
        EvalHarness(BAR).score_arm(
            ok_blocks(records)[ARM_FALLBACK], records, seeds=SEEDS, metric="auc"
        )


# ── AM-6: a seed resamples the split; the harness derives it, not the caller ──


def test_m7_score_and_score_arm_take_no_split_argument() -> None:
    """§2 (AM-6): `score`/`score_arm` dropped the passed-in `split`. The harness derives
    `scaffold_split(records, seed=<eval seed>)` per seed itself, so the across-seed SD the
    §6.3 null bar is calibrated against measures split variance, not a single fixed split's
    surrogate tie-break noise. The pre-AM-6 shape -- a fixed `split` shared across all seeds
    -- is exactly what this forbids, so the absence of the parameter is the invariant.

    `seeds` is keyword-only in the §2 contract (callers write `seeds=`), so its name is
    contractual: it is the set the split is resampled over, and its presence is asserted too.
    """
    for method in (EvalHarness.score, EvalHarness.score_arm):
        params = inspect.signature(method).parameters
        assert "split" not in params, f"{method.__name__} must not take a fixed split (AM-6)"
        assert "seeds" in params, f"{method.__name__} resamples the split over its seeds"


def test_m8_an_eval_seed_resamples_the_scaffold_split() -> None:
    """The across-seed spread is not the degenerate fixed-split value (§6.2, AM-6).

    Each eval seed drives its own `scaffold_split(records, seed=<eval seed>)`, so the five
    held-out folds differ and the five held-out scores differ. A harness that fixed one split
    across every seed and reseeded only the surrogate would collapse the per-seed scores to
    tie-break noise. The block carries real noise so held-out error genuinely depends on which
    scaffolds land in the held-out fold; with a resampled split the per-seed values cannot all
    be identical, and the sample spread is strictly positive.
    """
    records = fixture()
    block = H.block_for(records, arm=ARM_FALLBACK, noise=0.5, seed=11)
    score = EvalHarness(BAR).score_arm(block, records, seeds=SEEDS, metric=METRIC)
    assert len(score.per_seed) == len(SEEDS)
    assert len(set(score.per_seed)) > 1, "a fixed split across seeds collapses the spread"
    assert score.spread > 0.0


# ── The pre-registered null bar (R5, D-4) ────────────────────────────────────


def test_r5_a_delta_inside_the_band_is_a_null() -> None:
    assert BAR.verdict(-1.0, 1.0, METRIC_RMSE) == VERDICT_NULL
    assert BAR.verdict(1.0, 1.0, METRIC_ROC_AUC) == VERDICT_NULL
    assert BAR.verdict(0.0, 0.0001, METRIC_RMSE) == VERDICT_NULL


def test_r5_a_delta_beyond_the_band_in_the_right_direction_is_positive() -> None:
    assert BAR.verdict(-3.0, 1.0, METRIC_RMSE) == VERDICT_POSITIVE   # lower RMSE is better
    assert BAR.verdict(3.0, 1.0, METRIC_ROC_AUC) == VERDICT_POSITIVE


def test_r5_a_delta_beyond_the_band_in_the_wrong_direction_is_negative() -> None:
    assert BAR.verdict(3.0, 1.0, METRIC_RMSE) == VERDICT_NEGATIVE
    assert BAR.verdict(-3.0, 1.0, METRIC_ROC_AUC) == VERDICT_NEGATIVE


def test_r5_the_band_scales_with_the_spread_not_with_the_value() -> None:
    """2x the pooled SD: a large improvement with a larger spread is still a null, which is
    the whole point of pre-registering a bar in units of seed variance."""
    assert BAR.verdict(-3.0, 10.0, METRIC_RMSE) == VERDICT_NULL
    assert BAR.verdict(-3.0, 0.1, METRIC_RMSE) == VERDICT_POSITIVE


def test_r5_the_threshold_is_the_sd_multiple_times_the_spread() -> None:
    """Stated so the band is arithmetic a reader can check, not a number inside a method."""
    assert BAR.threshold(1.0) == pytest.approx(2.0)
    assert BAR.threshold(0.25) == pytest.approx(0.5)
    assert BAR.threshold(0.0) == pytest.approx(0.0)


def test_r5_a_zero_spread_is_a_null_and_never_a_free_significance() -> None:
    """AM-4 states it outright: with five seeds an exactly-zero spread is far more often a
    degenerate setup than perfect agreement. A bar that divided by it would turn every
    non-zero delta, however tiny, into a positive finding."""
    assert BAR.verdict(-5.0, 0.0, METRIC_RMSE) == VERDICT_NULL
    assert BAR.verdict(5.0, 0.0, METRIC_ROC_AUC) == VERDICT_NULL


def test_r5_the_bar_knows_each_registered_metric_s_direction() -> None:
    assert BAR.direction(METRIC_RMSE) == LOWER_IS_BETTER
    assert BAR.direction(METRIC_SPEARMAN) == HIGHER_IS_BETTER
    assert BAR.direction(METRIC_ROC_AUC) == HIGHER_IS_BETTER


@pytest.mark.parametrize("metric", ["auc", "rmse ", "RMSE", "accuracy"])
def test_r5_an_unregistered_metric_has_no_direction_and_no_verdict(metric: str) -> None:
    """The failure AM-4's gap 2 prevented, asserted rather than assumed: a near-miss name is
    an unregistered metric, and a bar that guessed a direction for it would report a verdict
    nobody pre-registered."""
    with pytest.raises(NullBarError):
        BAR.direction(metric)
    with pytest.raises(NullBarError):
        BAR.verdict(-3.0, 0.1, metric)


def test_the_metric_vocabulary_is_the_three_registered_names() -> None:
    """AM-4 gap 2. These strings are the contract between the bar's file, the harness and the
    report; pinning them here is what keeps `auc` from drifting back in."""
    assert METRIC_RMSE == "rmse"
    assert METRIC_SPEARMAN == "spearman"
    assert METRIC_ROC_AUC == "roc_auc"
    assert dict(METRIC_DIRECTION) == {
        METRIC_RMSE: LOWER_IS_BETTER,
        METRIC_SPEARMAN: HIGHER_IS_BETTER,
        METRIC_ROC_AUC: HIGHER_IS_BETTER,
    }


# ── gap 3: where ArmUnavailableError actually comes from ─────────────────────


def test_a3_score_arm_refuses_an_unavailable_block() -> None:
    """AM-4 corrected the trigger: `score_arm`, not `delta()`. An unavailable block has no
    rows, so a score computed from it would be a number about nothing."""
    records = fixture()
    block = FeatureBlock.unavailable(ARM_LBM, "molab terminated (HTTP 410)")
    with pytest.raises(ArmUnavailableError):
        EvalHarness(BAR).score_arm(block, records, seeds=SEEDS, metric=METRIC)


def test_r5_delta_refuses_two_scores_on_different_metrics() -> None:
    """Subtracting an RMSE from a Spearman produces a float, and the float is meaningless."""
    lbm = ArmScore(arm=ARM_LBM, metric=METRIC_RMSE, per_seed=(1.0, 2.0, 3.0, 4.0, 5.0))
    fallback = ArmScore(arm=ARM_FALLBACK, metric=METRIC_SPEARMAN, per_seed=(1.0, 2.0, 3.0, 4.0, 5.0))
    with pytest.raises(ValueError):
        EvalHarness(BAR).delta(lbm, fallback)


def test_r5_delta_computes_the_difference_and_the_pooled_spread() -> None:
    """§2's arithmetic, asserted: value is lbm - fallback, spread is the quadrature sum. A
    delta that reported one arm's spread would understate the uncertainty it is judged against."""
    lbm = ArmScore(arm=ARM_LBM, metric=METRIC_RMSE, per_seed=(1.0, 1.0, 1.0, 3.0, 4.0))
    fallback = ArmScore(arm=ARM_FALLBACK, metric=METRIC_RMSE, per_seed=(2.0, 2.0, 4.0, 4.0, 6.0))
    delta = EvalHarness(BAR).delta(lbm, fallback)
    assert delta.metric == METRIC_RMSE
    assert delta.value == pytest.approx(lbm.mean - fallback.mean)
    assert delta.spread == pytest.approx((lbm.spread**2 + fallback.spread**2) ** 0.5)
    assert delta.verdict == BAR.verdict(delta.value, delta.spread, METRIC_RMSE)


def test_r5_an_absent_null_bar_is_an_error_not_a_default(tmp_path) -> None:
    """"We will pre-register it" is a promise; a missing file must not become a free pass."""
    with pytest.raises(NullBarError):
        load_null_bar(tmp_path / "nullbar.yaml")


# ── Seeds, as AM-4 restated them ─────────────────────────────────────────────


@pytest.mark.parametrize("seeds", [(0, 1, 2, 3, 0), (7, 7, 7, 7, 7)])
def test_m8_a_repeated_seed_is_refused(seeds) -> None:
    """Five runs of the same seed are one run reported five times: the spread collapses to
    zero and the mean gains a precision it does not have. The count is not the point; the
    independence is."""
    records = fixture()
    with pytest.raises(SeedError):
        EvalHarness(BAR).score_arm(
            ok_blocks(records)[ARM_FALLBACK], records, seeds=seeds, metric=METRIC
        )


@pytest.mark.parametrize("seeds", [(0, 1, 2, 3, 0), (7, 7, 7, 7, 7)])
def test_m8_score_refuses_a_repeated_seed_too(seeds) -> None:
    records = fixture()
    with pytest.raises(SeedError):
        EvalHarness(BAR).score(ok_blocks(records), records, seeds=seeds)


@pytest.mark.parametrize("per_seed", [(), (2.0,)])
def test_m8_a_score_with_fewer_than_two_values_has_zero_spread(per_seed) -> None:
    """AM-4: a single value has no sample spread, and ddof=1 on one value is a division by
    zero — a NaN that would propagate into a pooled spread and poison a verdict. `score_arm`
    cannot reach this state (MIN_SEEDS is 5); an ArmScore built directly can."""
    score = ArmScore(arm=ARM_LBM, metric=METRIC, per_seed=per_seed)
    assert score.spread == pytest.approx(0.0)


def test_a3_a_non_finite_metric_is_a_non_result() -> None:
    """AM-4 gap 3's second trigger, exercised through the contract rather than by forcing a
    NaN: a block of constant features makes Spearman undefined on at least one seed, and a
    harness that reported the NaN as a score would publish it as a number.

    Either refusal is correct — `ArmUnavailableError` for the non-finite metric, or no
    accepted score at all. What may not happen is a finished `ArmScore` carrying a NaN.
    """
    import dataclasses
    import math

    import numpy as np

    records = fixture()
    block = H.block_for(records, arm=ARM_FALLBACK, n_features=3, noise=0.0, seed=3)
    flat = dataclasses.replace(
        block, matrix=np.zeros_like(np.asarray(block.matrix, dtype=float))
    )
    try:
        score = EvalHarness(BAR).score_arm(
            flat, records, seeds=SEEDS, metric=METRIC_SPEARMAN
        )
    except ArmUnavailableError:
        return
    assert all(math.isfinite(v) for v in score.per_seed)
    assert math.isfinite(score.mean) and math.isfinite(score.spread)
