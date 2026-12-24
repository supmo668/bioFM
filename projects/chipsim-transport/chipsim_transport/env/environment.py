"""R1/R2/R5/R7 — the five-verb transport Environment (A&D §2.3, §3, §A1).

`TransportEnv` is a verb-shaped view of the landed DAG for one compound at a
time: `configure` (pure) holds the config; `reset`/`step`/`score` do real work
and are each a `@stage` (D-4), so every run that computes anything is traced and
checkpointed, fail-closed (§8); `observe` is a pure read. No physics or
surrogate is re-implemented here -- every verb delegates to the reused engine
(`corpus`, `features`, `surrogate.ensemble`, `sandbox.simulate`, `eval`),
keeping the five verbs from drifting from the pipeline's guarantees (S7, K-5).

Two uncertainties are kept structurally separate (A&D §A2): `observe`/`score`
carry the **within-ensemble** U1 (`EnsemblePrediction`), never the across-seed
delta spread U2 (which lives on the anchor `Delta`).
"""

from __future__ import annotations

from typing import TYPE_CHECKING

import numpy as np

from chipsim_transport.corpus.ingest import (
    TASK_PERMEABILITY,
    CompoundRecord,
    CorpusError,
    canonical_id,
    load_corpus,
)
from chipsim_transport.corpus.scaffold import assign_scaffolds
from chipsim_transport.corpus.split import Split, scaffold_split
from chipsim_transport.env.outcome import (
    EnsemblePrediction,
    EnvError,
    MalformedCompoundError,
    TransportOutcome,
)
from chipsim_transport.env.state import (
    FOLD_HELD_OUT,
    FOLD_NOVEL,
    FOLD_TRAIN,
    FOLD_VAL,
    EpisodeState,
)
from chipsim_transport.features.base import ARM_LBM, FeatureBlock, FeatureError
from chipsim_transport.features.fallback import FallbackArm
from chipsim_transport.obs.stage import stage
from chipsim_transport.provenance import assumed
from chipsim_transport.sandbox.transport import TransportTrace, simulate
from chipsim_transport.surrogate.ensemble import SurrogateEnsemble

if TYPE_CHECKING:
    from collections.abc import Sequence

    from chipsim_transport.corpus.ingest import Loader
    from chipsim_transport.env.config import EnvConfig
    from chipsim_transport.features.base import FeatureArm

#: The frozen anchor corpus (S4): TDC Caco2_Wang (passive permeability) +
#: pgp_broccatelli (ABCB1 efflux). The ensemble trains on its scaffold split.
ANCHOR_SOURCES = ("Caco2_Wang", "pgp_broccatelli")


class _Episode:
    """The mutable per-episode state the env carries between verbs.

    Not exposed: the public surface is the immutable `EpisodeState` snapshot
    `reset`/`step`/`observe` return. `reset` fixes the prediction; `step` only
    advances the trajectory over that frozen prediction (A&D §3), so a trajectory
    is a deterministic function of (config, smiles, dose, dt, n_steps) -- which is
    what makes R5's exact replay hold and keeps `step` free of any paid call.
    """

    def __init__(
        self,
        *,
        compound_id: str,
        smiles: str,
        dose_uM: float,
        prediction: EnsemblePrediction,
        fold_status: str,
        ensemble: SurrogateEnsemble,
        records: Sequence[CompoundRecord],
        split: Split,
        trace: TransportTrace,
    ) -> None:
        self.compound_id = compound_id
        self.smiles = smiles
        self.dose_uM = dose_uM
        self.prediction = prediction
        self.fold_status = fold_status
        self.ensemble = ensemble
        self.records = records
        self.split = split
        self.trace = trace
        self.n_steps = 0


class TransportEnv:
    """The five-verb Environment over one configured corpus/surrogate/sandbox."""

    def __init__(
        self,
        config: EnvConfig,
        *,
        corpus: Sequence[CompoundRecord] | None,
        fallback_arm: FeatureArm,
        lbm_arm: FeatureArm | None,
        corpus_loader: Loader | None,
        cache_dir,
    ) -> None:
        self.config = config
        self._corpus = corpus
        self._fallback_arm = fallback_arm
        self._lbm_arm = lbm_arm
        self._corpus_loader = corpus_loader
        self._cache_dir = cache_dir
        self._episode: _Episode | None = None

    # ---------------------------------------------------------------- configure

    @classmethod
    def configure(
        cls,
        config: EnvConfig,
        *,
        corpus: Sequence[CompoundRecord] | None = None,
        fallback_arm: FeatureArm | None = None,
        lbm_arm: FeatureArm | None = None,
        corpus_loader: Loader | None = None,
        cache_dir=None,
    ) -> TransportEnv:
        """Build an env from a config. Pure: no compute, no trace (A&D §2.3).

        Sets `CHIPSIM_WANDB_PROJECT` from `config.weave_project` **before any
        `@stage` runs**, so every trace targets `wildcard-ml/organ-chip-sim`
        without touching the inherited `obs/` seam (§8). The corpus and arms are
        injectable so a build runs offline (the fallback arm needs no network;
        the frozen anchor corpus is loaded lazily at `reset` otherwise).
        """
        import os

        os.environ["CHIPSIM_WANDB_PROJECT"] = config.weave_project
        return cls(
            config,
            corpus=corpus,
            fallback_arm=fallback_arm or FallbackArm(),
            lbm_arm=lbm_arm,
            corpus_loader=corpus_loader,
            cache_dir=cache_dir,
        )

    @property
    def config_digest(self) -> str:
        return self.config.config_digest

    # -------------------------------------------------------------------- reset

    @stage("env.reset")
    def reset(self, *, smiles: str, dose_uM: float | None = None) -> EpisodeState:
        """Validate + featurize the compound, fit the K-ensemble, init the state.

        Raises:
            MalformedCompoundError: the SMILES does not canonicalise (R1); no
                prediction is emitted.
            EnvError: the fitting feature block is synthetic (§A3).
        """
        try:
            compound_id = canonical_id(smiles)
        except CorpusError as exc:
            # Re-raise as the env's OWN typed error (A&D §2.3 step 1), and emit
            # no prediction (R1).
            raise MalformedCompoundError(
                f"cannot canonicalise SMILES {smiles!r}: {exc}"
            ) from exc

        records = self._load_corpus()
        split = scaffold_split(records, seed=self.config.seed)

        episode_record = CompoundRecord(
            compound_id=compound_id,
            smiles=compound_id,
            source_id="episode",
            source="episode",
            target=float("nan"),  # no measured target: a candidate, not a datum
            task=TASK_PERMEABILITY,
            provenance=assumed(
                source="episode input (user-supplied candidate SMILES)",
                width="no measured target; a featurisation vehicle only, never a result",
            ),
        )
        block = self._fallback_arm.featurize([*records, episode_record])
        if block.synthetic:
            raise EnvError(
                "the fitting feature block is synthetic; synthetic data may reach a "
                "test and may never reach a result (§A3), so reset refuses it"
            )

        ensemble = SurrogateEnsemble.fit(
            block,
            records,
            split,
            model=self.config.surrogate_model,
            seed=self.config.seed,
            k=self.config.ensemble_size,
            subsample=self.config.subsample,
            max_features=self.config.max_features,
        )
        [prediction] = ensemble.predict(block, [compound_id])

        dose = self.config.dose_uM if dose_uM is None else dose_uM
        if dose <= 0:
            raise EnvError(f"dose_uM must be positive, got {dose}")

        trace = TransportTrace(
            times_s=(0.0,),
            c_apical=(float(dose),),
            c_basolateral=(0.0,),
            barrier=self.config.barrier,
        )

        self._episode = _Episode(
            compound_id=compound_id,
            smiles=smiles,
            dose_uM=float(dose),
            prediction=prediction,
            fold_status=_fold_status(compound_id, split),
            ensemble=ensemble,
            records=records,
            split=split,
            trace=trace,
        )
        return self._snapshot()

    # --------------------------------------------------------------------- step

    @stage("env.step")
    def step(self, *, dt_s: float | None = None) -> EpisodeState:
        """Advance the two-compartment ODE one dt over the frozen prediction.

        Reuses `sandbox.simulate` verbatim (no second implementation of the
        physics, S7): the trajectory to step n is `simulate(..., duration=n*dt)`,
        a deterministic function of the prediction fixed at `reset` plus
        (dose, dt, n) -- which is what makes R5 exact and keeps `step` free of any
        paid call (§3).

        Raises:
            EnvError: called before `reset`, or a non-positive `dt`.
        """
        ep = self._require_episode()
        dt = self.config.dt_s if dt_s is None else dt_s
        if dt <= 0:
            raise EnvError(f"dt_s must be positive, got {dt}")
        ep.n_steps += 1
        ep.trace = simulate(
            ep.prediction.papp_cm_s_mean,
            _clamp_unit(ep.prediction.efflux_propensity_mean),
            self.config.barrier,
            dose_uM=ep.dose_uM,
            duration_s=ep.n_steps * dt,
            dt_s=dt,
        )
        return self._snapshot()

    # ------------------------------------------------------------------ observe

    def observe(self) -> EpisodeState:
        """Pure read: the current state, the ensemble prediction (U1) and the
        limitation. Never recomputes, never traces (A&D §2.3)."""
        self._require_episode()
        return self._snapshot()

    # -------------------------------------------------------------------- score

    @stage("env.score")
    def score(self) -> TransportOutcome:
        """Summarise the trajectory into a `TransportOutcome` (+ U1 + limitation).

        The anchor delta is wired in P3.1 (`score(include_anchor=...)`); this
        summary path carries `anchor_delta=None` -- the honest state while the
        LBM arm is unavailable.
        """
        ep = self._require_episode()
        trace = ep.trace
        # numpy renamed trapz -> trapezoid in 2.0; the module pins numpy<2, but
        # resolve robustly so the AUC works on either line.
        _trapezoid = getattr(np, "trapezoid", getattr(np, "trapz", None))
        exposure = float(_trapezoid(trace.c_basolateral, trace.times_s))
        return TransportOutcome(
            prediction=ep.prediction,
            equilibrium_fraction=trace.equilibrium_fraction,
            basolateral_exposure=exposure,
            limitation=self.config.limitation,
            seed=self.config.seed,
            config_digest=self.config.config_digest,
            anchor_delta=None,
        )

    # --------------------------------------------------------------- internals

    def _load_corpus(self) -> list[CompoundRecord]:
        if self._corpus is not None:
            return assign_scaffolds(self._corpus)
        from pathlib import Path

        cache_dir = Path(self._cache_dir) if self._cache_dir is not None else Path(".cache")
        return assign_scaffolds(
            load_corpus(list(ANCHOR_SOURCES), cache_dir, loader=self._corpus_loader)
        )

    def _require_episode(self) -> _Episode:
        if self._episode is None:
            raise EnvError("no episode: call reset(smiles=...) before this verb")
        return self._episode

    def _snapshot(self) -> EpisodeState:
        ep = self._require_episode()
        return EpisodeState(
            compound_id=ep.compound_id,
            smiles=ep.smiles,
            dose_uM=ep.dose_uM,
            prediction=ep.prediction,
            limitation=self.config.limitation,
            fold_status=ep.fold_status,
            seed=self.config.seed,
            config_digest=self.config.config_digest,
            n_steps=ep.n_steps,
            times_s=ep.trace.times_s,
            c_apical=ep.trace.c_apical,
            c_basolateral=ep.trace.c_basolateral,
        )


def _clamp_unit(value: float) -> float:
    """Clamp to [0, 1] for `sandbox.simulate`'s efflux_propensity guard.

    The ensemble-mean efflux is a mean of per-member probabilities already in
    [0, 1]; the clamp only absorbs floating-point drift at the endpoints.
    """
    return min(1.0, max(0.0, float(value)))


def _fold_status(compound_id: str, split: Split) -> str:
    """Where the episode compound sits relative to the frozen split.

    `novel` is the normal case; the others flag an in-sample read so it is never
    silently presented as an out-of-sample prediction (A&D §2.3 step 3).
    """
    if compound_id in set(split.train):
        return FOLD_TRAIN
    if compound_id in set(split.val):
        return FOLD_VAL
    if compound_id in set(split.held_out):
        return FOLD_HELD_OUT
    return FOLD_NOVEL
