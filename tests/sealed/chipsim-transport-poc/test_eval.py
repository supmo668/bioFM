"""The eval harness: seeds, spread, the integrity refusal and the honest-unavailable path.

Four plausible wrong implementations are targeted here:

1. a harness that averages five seeds and reports no spread (or reports a population SD, so
   the number nobody can reproduce looks tighter than it is — §2 pins ddof=1);
2. a harness with a single-seed path to fall into when seeds are scarce;
3. a harness that scores a `synthetic=True` block, which is how a fabricated LBM arm reaches
   a reported delta (§A3);
4. a harness that *raises* when an arm is unavailable, which would make the molab outage
   (M-4) fail the whole pipeline instead of producing the honest, publishable state AM-1
   decided on: score what is available, emit no delta for the pair, record the reason.

Metric names: §2 types `metric` as a bare `str` and names no constants, so this suite uses the
lowercase names of §6.1 (`rmse`, `auc`) and declares them in the null bar it builds. That is
reported as a residual §2 gap on HACA-648 rather than silently assumed.
"""

from __future__ import annotations

import statistics

import pytest

import cs_helpers as H
from chipsim_transport.corpus.scaffold import assign_scaffolds
from chipsim_transport.corpus.split import LeakageError, Split, scaffold_split
from chipsim_transport.eval.harness import (
    ArmScore,
    EvalHarness,
    SeedError,
    SyntheticDataError,
)
from chipsim_transport.eval.nullbar import NullBar, NullBarError, load_null_bar
from chipsim_transport.features.base import ARM_FALLBACK, ARM_LBM, FeatureBlock

SEEDS = (0, 1, 2, 3, 4)
METRIC = "rmse"

BAR = NullBar(
    sd_multiple=2.0,
    registered_sha256="0" * 64,
    metrics={"rmse": "lower_is_better", "auc": "higher_is_better"},
)


def fixture():
    records = assign_scaffolds(H.permeability_records())
    split = scaffold_split(records, held_out_frac=0.3, val_frac=0.2, seed=0)
    return records, split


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
    records, split = fixture()
    harness = EvalHarness(BAR)
    with pytest.raises(SeedError):
        harness.score_arm(
            ok_blocks(records)[ARM_FALLBACK], records, split, seeds=seeds, metric=METRIC
        )


@pytest.mark.parametrize("seeds", [(), (0,), (0, 1, 2, 3)])
def test_m8_score_refuses_fewer_than_five_seeds(seeds) -> None:
    """"In `score_arm` and `score` alike": the floor is not something a caller can route
    around by using the other entry point."""
    records, split = fixture()
    with pytest.raises(SeedError):
        EvalHarness(BAR).score(ok_blocks(records), records, split, seeds=seeds)


def test_m8_five_seeds_are_accepted_and_each_one_is_reported() -> None:
    records, split = fixture()
    score = EvalHarness(BAR).score_arm(
        ok_blocks(records)[ARM_FALLBACK], records, split, seeds=SEEDS, metric=METRIC
    )
    assert score.arm == ARM_FALLBACK
    assert score.metric == METRIC
    assert len(score.per_seed) == len(SEEDS)


# ── §A3: synthetic data never reaches a result ───────────────────────────────


def test_a3_scoring_a_synthetic_block_is_refused() -> None:
    records, split = fixture()
    blocks = ok_blocks(records)
    blocks[ARM_LBM] = H.block_for(records, arm=ARM_LBM, synthetic=True)
    with pytest.raises(SyntheticDataError):
        EvalHarness(BAR).score(blocks, records, split, seeds=SEEDS)


def test_a3_score_arm_refuses_a_synthetic_block_too() -> None:
    records, split = fixture()
    block = H.block_for(records, arm=ARM_LBM, synthetic=True)
    with pytest.raises(SyntheticDataError):
        EvalHarness(BAR).score_arm(block, records, split, seeds=SEEDS, metric=METRIC)


def test_a3_one_synthetic_block_poisons_the_whole_scoring_call() -> None:
    """Not "score the clean arm and drop the other": a run that scored half a fabricated
    pair would report a delta against nothing and call it a result."""
    records, split = fixture()
    blocks = ok_blocks(records)
    blocks[ARM_LBM] = H.block_for(records, arm=ARM_LBM, synthetic=True)
    with pytest.raises(SyntheticDataError):
        EvalHarness(BAR).score(blocks, records, split, seeds=SEEDS)


# ── The unavailable arm: complete and say what is missing ────────────────────


def test_a3_an_unavailable_arm_completes_the_run_and_records_its_reason() -> None:
    records, split = fixture()
    blocks = ok_blocks(records)
    blocks[ARM_LBM] = FeatureBlock.unavailable(ARM_LBM, "molab terminated (HTTP 410)")

    report = EvalHarness(BAR).score(blocks, records, split, seeds=SEEDS)

    assert ARM_FALLBACK in report.arms
    assert ARM_LBM in report.unavailable
    assert "410" in report.unavailable[ARM_LBM]
    assert report.deltas == ()
    assert tuple(report.seeds) == SEEDS


def test_a3_an_unavailable_arm_is_never_scored_as_zero() -> None:
    """The fabrication this forbids is quiet: an arm scored at 0.0 is a number, and a
    delta against it is a finding about nothing."""
    records, split = fixture()
    blocks = ok_blocks(records)
    blocks[ARM_LBM] = FeatureBlock.unavailable(ARM_LBM, "no runner")
    report = EvalHarness(BAR).score(blocks, records, split, seeds=SEEDS)
    assert ARM_FALLBACK in report.arms
    assert ARM_LBM not in report.arms


def test_r5_two_available_arms_produce_a_delta_with_a_verdict() -> None:
    records, split = fixture()
    report = EvalHarness(BAR).score(ok_blocks(records), records, split, seeds=SEEDS)
    assert set(report.arms) == {ARM_FALLBACK, ARM_LBM}
    assert dict(report.unavailable) == {}
    assert len(report.deltas) >= 1
    for delta in report.deltas:
        assert delta.verdict in {"positive", "null", "negative"}
        assert delta.null_bar == BAR
        assert delta.verdict == BAR.verdict(delta.value, delta.spread, delta.metric)


# ── M7: leakage is re-checked at score time ──────────────────────────────────


def test_m7_a_leaking_split_is_refused_at_score_time() -> None:
    """A split can be correct and then be corrupted by a later join (§A5). The harness
    re-asserts disjointness rather than trusting the split object it was handed."""
    records, split = fixture()
    ids = [r.compound_id for r in records]
    scaffolds = {r.compound_id: r.scaffold for r in records}
    # Put two compounds that share a scaffold on opposite sides.
    pairs = [
        (a, b)
        for i, a in enumerate(ids)
        for b in ids[i + 1 :]
        if scaffolds[a] == scaffolds[b]
    ]
    assert pairs, "the fixture must contain a shared scaffold"
    a, b = pairs[0]
    rest = [i for i in ids if i not in (a, b)]
    leaking = Split(train=(a, *rest[:2]), val=tuple(rest[2:4]), held_out=(b, *rest[4:]))

    with pytest.raises(LeakageError):
        EvalHarness(BAR).score_arm(
            H.block_for(records, arm=ARM_FALLBACK), records, leaking, seeds=SEEDS, metric=METRIC
        )


# ── The pre-registered null bar (R5, D-4) ────────────────────────────────────


def test_r5_a_delta_inside_the_band_is_a_null() -> None:
    assert BAR.verdict(-1.0, 1.0, "rmse") == "null"
    assert BAR.verdict(1.0, 1.0, "auc") == "null"
    assert BAR.verdict(0.0, 0.0001, "rmse") == "null"


def test_r5_a_delta_beyond_the_band_in_the_right_direction_is_positive() -> None:
    assert BAR.verdict(-3.0, 1.0, "rmse") == "positive"   # lower RMSE is better
    assert BAR.verdict(3.0, 1.0, "auc") == "positive"


def test_r5_a_delta_beyond_the_band_in_the_wrong_direction_is_negative() -> None:
    assert BAR.verdict(3.0, 1.0, "rmse") == "negative"
    assert BAR.verdict(-3.0, 1.0, "auc") == "negative"


def test_r5_the_band_scales_with_the_spread_not_with_the_value() -> None:
    """2x the pooled SD: a large improvement with a larger spread is still a null, which is
    the whole point of pre-registering a bar in units of seed variance."""
    assert BAR.verdict(-3.0, 10.0, "rmse") == "null"
    assert BAR.verdict(-3.0, 0.1, "rmse") == "positive"


def test_r5_an_absent_null_bar_is_an_error_not_a_default(tmp_path) -> None:
    """"We will pre-register it" is a promise; a missing file must not become a free pass."""
    with pytest.raises(NullBarError):
        load_null_bar(tmp_path / "nullbar.yaml")
