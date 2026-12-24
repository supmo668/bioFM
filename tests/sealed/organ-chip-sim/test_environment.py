"""The five-verb contract: the guards that hold with no corpus, no GPU, no network (A&D §2.3).

`configure` is pure (no compute, no trace), so it — and the ordering guarantees around it — can be
sealed offline: a verb called before `reset` has no state and must raise `EnvError`; a malformed
SMILES is rejected with the env's own typed error at step 1 of `reset`, before any prediction
exists (R1); and `configure` fixes the Weave project before any `@stage` runs (R7, §8), so a run
traces to `organ-chip-sim` and not the predecessor's project.

The full valid-path five-verb episode (`reset`->`step`->`observe`->`score` over real features) is
driven by the plan's P2.5 module test, because it needs the frozen-anchor corpus; the sealed suite
pins the contract guards that do not.
"""

from __future__ import annotations

import os

import pytest

import cs_helpers as H
from chipsim_transport.env.environment import TransportEnv
from chipsim_transport.env.outcome import EnvError, MalformedCompoundError
from chipsim_transport.obs.weave import TracingConfig


def test_r5_configure_is_pure_and_carries_the_config_digest() -> None:
    """Two `TransportEnv` built from an equal `EnvConfig` share the digest replay keys on (R5)."""
    cfg = H.make_config()
    env = TransportEnv.configure(cfg)
    assert env.config_digest == cfg.config_digest
    assert TransportEnv.configure(cfg).config_digest == env.config_digest


def test_r7_configure_sets_the_weave_project_to_organ_chip_sim() -> None:
    """§8: `configure` sets `CHIPSIM_WANDB_PROJECT` before any `@stage` runs, so the resolved
    trace target is `wildcard-ml/organ-chip-sim`, not the inherited `chipsim-transport-poc`."""
    saved = os.environ.get("CHIPSIM_WANDB_PROJECT")
    try:
        TransportEnv.configure(H.make_config(weave_project="organ-chip-sim"))
        assert os.environ.get("CHIPSIM_WANDB_PROJECT") == "organ-chip-sim"
        assert TracingConfig.from_env().target == "wildcard-ml/organ-chip-sim"
    finally:
        if saved is None:
            os.environ.pop("CHIPSIM_WANDB_PROJECT", None)
        else:
            os.environ["CHIPSIM_WANDB_PROJECT"] = saved


def test_r1_step_before_reset_raises_an_env_error() -> None:
    env = TransportEnv.configure(H.make_config())
    with pytest.raises(EnvError):
        env.step()


def test_r1_score_before_reset_raises_an_env_error() -> None:
    env = TransportEnv.configure(H.make_config())
    with pytest.raises(EnvError):
        env.score()


def test_r1_reset_rejects_a_malformed_smiles_with_a_typed_error() -> None:
    """R1: a malformed SMILES raises the env's own `MalformedCompoundError` (not the engine's
    `CorpusError`) and emits no prediction — the rejection is step 1 of `reset`."""
    env = TransportEnv.configure(H.make_config())
    with pytest.raises(MalformedCompoundError):
        env.reset(smiles="this is definitely not a molecule")
