"""P2.* — the five verbs over the fallback arm (A&D §2.3, §3).

The implementer's own unit tests for `TransportEnv`. Offline: the corpus and
arms are injected, the LBM arm is absent (UNAVAILABLE), no network, no GPU.
Grouped by verb as the plan's P2.1-P2.5 tasks land.
"""

from __future__ import annotations

import os
from pathlib import Path

import numpy as np
import pytest

from chipsim_transport.corpus.scaffold import assign_scaffolds
from chipsim_transport.env.config import EnvConfig
from chipsim_transport.env.environment import TransportEnv
from chipsim_transport.env.outcome import EnvError, MalformedCompoundError
from chipsim_transport.env.state import FOLD_NOVEL
from chipsim_transport.features.base import ARM_FALLBACK, FeatureBlock
from chipsim_transport.features.fallback import FallbackArm
from chipsim_transport.sandbox.transport import TransportTrace

MODULE_ROOT = Path(__file__).resolve().parents[1]

# A novel candidate not in the fixture corpus (aspirin), and a malformed string.
NOVEL_SMILES = "CC(=O)Oc1ccccc1C(=O)O"
MALFORMED_SMILES = "C(C)(C)(C)(C)(C)C"  # pentavalent carbon: rdkit refuses it


def _config() -> EnvConfig:
    # K is small to keep the ensemble fit fast in unit tests.
    return EnvConfig.build(
        module_root=MODULE_ROOT,
        overrides={"ensemble_size": 4, "subsample": 0.7},
        fetch=lambda a: "MELEEACDEFGHIK",
    )


@pytest.fixture
def corpus(permeability_records, efflux_records):
    return assign_scaffolds([*permeability_records, *efflux_records])


def _env(corpus):
    return TransportEnv.configure(_config(), corpus=corpus)


# ------------------------------------------------------------------ P2.1 configure+reset


def test_configure_sets_the_weave_project() -> None:
    TransportEnv.configure(_config())
    assert os.environ["CHIPSIM_WANDB_PROJECT"] == "organ-chip-sim"


def test_reset_returns_state_with_finite_mean_and_within_ensemble_sd(corpus) -> None:
    state = _env(corpus).reset(smiles=NOVEL_SMILES)
    assert np.isfinite(state.prediction.log_papp_mean)
    assert np.isfinite(state.prediction.log_papp_sd)
    assert state.prediction.uncertainty_kind == "within_ensemble"
    assert state.fold_status == FOLD_NOVEL
    assert state.limitation.strip()
    # reset has not stepped: the trajectory is just the initial apical dose.
    assert state.c_basolateral == (0.0,)
    assert state.c_apical[0] == pytest.approx(state.dose_uM)


def test_reset_bagged_sd_is_strictly_positive_on_the_production_path(corpus) -> None:
    """K-3b on the real reset path: driven by env.yaml knobs (not a hand-wired
    fixture), the within-ensemble SD must be a genuine non-zero spread, so a
    vacuous zero-spread uncertainty cannot slip through the production config."""
    state = _env(corpus).reset(smiles=NOVEL_SMILES)
    assert state.prediction.log_papp_sd > 0.0


def test_reset_is_a_stage() -> None:
    assert getattr(TransportEnv.reset, "stage_name", None) == "env.reset"


def test_malformed_smiles_raises_and_emits_no_prediction(corpus) -> None:
    env = _env(corpus)
    with pytest.raises(MalformedCompoundError):
        env.reset(smiles=MALFORMED_SMILES)
    # No episode was recorded, so observe-style access is unavailable: a verb
    # that needs an episode raises rather than returning a stale/empty one.
    with pytest.raises(EnvError):
        env._require_episode()  # noqa: SLF001 - asserting no prediction leaked


def test_reset_refuses_a_synthetic_block(corpus) -> None:
    class _SyntheticArm:
        name = ARM_FALLBACK

        def featurize(self, records):
            real = FallbackArm().featurize(records)
            return FeatureBlock(
                arm=real.arm,
                compound_ids=real.compound_ids,
                matrix=real.matrix,
                feature_names=real.feature_names,
                synthetic=True,
            )

    env = TransportEnv.configure(_config(), corpus=corpus, fallback_arm=_SyntheticArm())
    with pytest.raises(EnvError):
        env.reset(smiles=NOVEL_SMILES)


def test_reset_is_deterministic_in_config_seed(corpus) -> None:
    a = _env(corpus).reset(smiles=NOVEL_SMILES)
    b = _env(corpus).reset(smiles=NOVEL_SMILES)
    assert a.prediction.log_papp_mean == b.prediction.log_papp_mean
    assert a.prediction.log_papp_sd == b.prediction.log_papp_sd
    assert a.config_digest == b.config_digest


# -------------------------------------------------------------------------- P2.2 step


def test_step_before_reset_raises(corpus) -> None:
    env = TransportEnv.configure(_config(), corpus=corpus)
    with pytest.raises(EnvError):
        env.step()


def test_reset_refuses_non_positive_dose(corpus) -> None:
    # The per-call override bypasses the config's own default validation, so the
    # reset guard (environment.py) is what refuses a non-positive dose here.
    env = _env(corpus)
    with pytest.raises(EnvError):
        env.reset(smiles=NOVEL_SMILES, dose_uM=0.0)


def test_step_refuses_non_positive_dt(corpus) -> None:
    env = _env(corpus)
    env.reset(smiles=NOVEL_SMILES)
    with pytest.raises(EnvError):
        env.step(dt_s=0.0)
    with pytest.raises(EnvError):
        env.step(dt_s=-1.0)


def test_step_is_a_stage() -> None:
    assert getattr(TransportEnv.step, "stage_name", None) == "env.step"


def test_step_conserves_mass_and_stays_non_negative(corpus) -> None:
    env = _env(corpus)
    env.reset(smiles=NOVEL_SMILES)
    state = env.step()
    for _ in range(5):
        state = env.step()
    trace = TransportTrace(
        times_s=state.times_s,
        c_apical=state.c_apical,
        c_basolateral=state.c_basolateral,
        barrier=env.config.barrier,
    )
    trace.assert_mass_conserved()
    assert all(c >= 0 for c in state.c_apical)
    assert all(c >= 0 for c in state.c_basolateral)
    # Passive transport moves some mass to the basolateral side over time.
    assert state.c_basolateral[-1] > 0.0
    assert state.n_steps == 6


# ----------------------------------------------------------------------- P2.3 observe


def test_observe_returns_state_u1_and_limitation(corpus) -> None:
    env = _env(corpus)
    env.reset(smiles=NOVEL_SMILES)
    obs = env.observe()
    assert obs.prediction.uncertainty_kind == "within_ensemble"
    assert obs.limitation.strip()
    assert np.isfinite(obs.prediction.log_papp_sd)


def test_observe_twice_without_step_is_identical(corpus) -> None:
    env = _env(corpus)
    env.reset(smiles=NOVEL_SMILES)
    assert env.observe() == env.observe()


def test_observe_is_not_a_stage() -> None:
    # A pure read must not trace or checkpoint (A&D §2.3).
    assert not hasattr(TransportEnv.observe, "stage_name")


# ------------------------------------------------------------------------- P2.4 score


def test_score_returns_finite_outcome_with_u1_and_limitation(corpus) -> None:
    env = _env(corpus)
    env.reset(smiles=NOVEL_SMILES)
    env.step()
    outcome = env.score()
    assert np.isfinite(outcome.equilibrium_fraction)
    assert np.isfinite(outcome.basolateral_exposure)
    assert outcome.prediction.uncertainty_kind == "within_ensemble"
    assert outcome.limitation.strip()


def test_score_is_a_stage() -> None:
    assert getattr(TransportEnv.score, "stage_name", None) == "env.score"


def test_score_is_exactly_reproducible_at_fixed_config_seed(corpus) -> None:
    def run():
        env = TransportEnv.configure(_config(), corpus=corpus)
        env.reset(smiles=NOVEL_SMILES)
        env.step()
        env.step()
        return env.score()

    a, b = run(), run()
    assert a.prediction.log_papp_mean == b.prediction.log_papp_mean
    assert a.equilibrium_fraction == b.equilibrium_fraction
    assert a.basolateral_exposure == b.basolateral_exposure
    assert a.config_digest == b.config_digest


# --------------------------------------------- P2.5 five-verb sanity case + Weave scope


def test_five_verb_sanity_case_runs_on_cpu_with_lbm_unavailable(corpus) -> None:
    env = TransportEnv.configure(_config(), corpus=corpus)  # configure
    env.reset(smiles=NOVEL_SMILES)  # reset
    env.step()  # step
    env.observe()  # observe
    outcome = env.score()  # score
    assert np.isfinite(outcome.prediction.log_papp_mean)
    assert outcome.limitation.strip()
    # Pre-Phase-5 the LBM arm is UNAVAILABLE, so there is no anchor delta -- an
    # honest None, never a fabricated number.
    assert outcome.anchor_delta is None


def test_resolved_weave_target_is_organ_chip_sim() -> None:
    from chipsim_transport.obs.weave import TracingConfig

    TransportEnv.configure(_config())
    assert TracingConfig.from_env().target == "wildcard-ml/organ-chip-sim"


def test_unreachable_weave_backend_fails_closed(monkeypatch) -> None:
    from chipsim_transport.obs.weave import (
        TracingError,
        init_tracing,
        reset_tracing_for_tests,
    )

    monkeypatch.delenv("WANDB_API_KEY", raising=False)
    monkeypatch.setenv("CHIPSIM_TRACING", "on")
    monkeypatch.setenv("CHIPSIM_WANDB_PROJECT", "organ-chip-sim")
    reset_tracing_for_tests()
    try:
        with pytest.raises(TracingError):
            init_tracing()
    finally:
        reset_tracing_for_tests()
