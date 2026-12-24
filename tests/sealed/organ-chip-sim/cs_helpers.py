"""Fixtures and stubs for the organ-chip-sim (Phase A) sealed suite.

Everything here is built from `AND.md` §2 (the interface contract) and the sealed invariants it
names, with no sight of the implementation. The module imports the **new** surfaces the suite
seals at the top (`env.outcome`, `env.config`, `env.environment`, `surrogate.ensemble`). Until
those exist, importing this module raises `ImportError`, so every test module that imports it
reports a collection failure — which is exactly P0.1's acceptance: every test fails or errors
against the empty `env/` and `ensemble.py` modules.

Fixture numbers are fixture numbers: they never leave the suite, and none is a biological claim
(A&D §A3). Panel sequences used here are dummy strings, never real UniProt content.
"""

from __future__ import annotations

import contextlib
import http.server
import threading
from datetime import date
from typing import Any, Iterator, Mapping, Sequence

import numpy as np

# ── The new surfaces this suite seals (do not exist until the Phase A build) ──
from chipsim_transport.env.config import EnvConfig
from chipsim_transport.env.environment import TransportEnv
from chipsim_transport.env.outcome import (
    EnsemblePrediction,
    EnvError,
    MalformedCompoundError,
    TokenRenewalRequired,
    TransportOutcome,
)
from chipsim_transport.surrogate.ensemble import SurrogateEnsemble

# ── The reused engine (landed dependency, not under test) ─────────────────────
from chipsim_transport.corpus.ingest import (
    TASK_EFFLUX,
    TASK_PERMEABILITY,
    CompoundRecord,
    canonical_id,
)
from chipsim_transport.corpus.scaffold import assign_scaffolds
from chipsim_transport.corpus.split import Split, scaffold_split
from chipsim_transport.corpus.units import LOG_PAPP_MAX, LOG_PAPP_MIN
from chipsim_transport.features.base import ARM_FALLBACK, ArmStatus, FeatureBlock
from chipsim_transport.features.panel import Panel, PanelMember
from chipsim_transport.provenance import assumed, cited
from chipsim_transport.runners.base import GpuLeg
from chipsim_transport.sandbox.barrier import BarrierParams

__all__ = [
    "EnvConfig",
    "TransportEnv",
    "EnsemblePrediction",
    "EnvError",
    "MalformedCompoundError",
    "TokenRenewalRequired",
    "TransportOutcome",
    "SurrogateEnsemble",
    "GpuLeg",
    "LOG_PAPP_MIN",
    "LOG_PAPP_MAX",
]

RETRIEVED = date(2026, 12, 18)

# Thirty molecules over three ring systems and one acyclic bucket. The groupings are properties of
# the molecules (each homologous series shares one Bemis-Murcko scaffold), not of any
# implementation; the acyclic alkanols have no ring system at all.
BENZENE = tuple("c1ccccc1" + "C" * n for n in range(1, 11))
PYRIDINE = tuple("c1ccncc1" + "C" * n for n in range(1, 8))
INDOLE = tuple("c1ccc2[nH]ccc2c1" + "C" * n for n in range(1, 8))
ALKANOLS = tuple("C" * n + "O" for n in range(2, 10))
ALL_SMILES = BENZENE + PYRIDINE + INDOLE + ALKANOLS


def _log_papp(i: int) -> float:
    """A fixture permeability target inside the measured Caco2_Wang band ([-7.76, -3.51], M-1).

    These are fixture numbers chosen to sit inside the physically-admissible unit envelope the
    contract declares (`corpus/units.py` `[LOG_PAPP_MIN, LOG_PAPP_MAX]`); they never leave the
    suite and are not a biological claim.
    """
    return round(-7.4 + 3.5 * ((i * 7) % 17) / 16.0, 3)


def record(
    smiles: str,
    *,
    target: float,
    task: str = TASK_PERMEABILITY,
    source: str = "Caco2_Wang",
    source_id: str = "fixture",
) -> CompoundRecord:
    cid = canonical_id(smiles)
    return CompoundRecord(
        compound_id=cid,
        smiles=cid,
        source_id=source_id,
        source=source,
        target=target,
        task=task,
        provenance=cited(source, f"fixture row for {smiles}", RETRIEVED),
    )


def permeability_records(smiles: Sequence[str] = ALL_SMILES) -> list[CompoundRecord]:
    records = [record(s, target=_log_papp(i), source_id=f"P{i}") for i, s in enumerate(smiles)]
    return assign_scaffolds(records)


def efflux_records(smiles: Sequence[str] = ALL_SMILES) -> list[CompoundRecord]:
    records = [
        record(s, target=float(i % 2), task=TASK_EFFLUX, source="pgp_broccatelli", source_id=f"E{i}")
        for i, s in enumerate(smiles)
    ]
    return assign_scaffolds(records)


def make_split(records: Sequence[CompoundRecord], *, seed: int = 0) -> Split:
    return scaffold_split(records, held_out_frac=0.3, val_frac=0.2, seed=seed)


def block_for(
    records: Sequence[CompoundRecord],
    *,
    arm: str = ARM_FALLBACK,
    n_features: int = 4,
    synthetic: bool = False,
    noise: float = 0.1,
    seed: int = 0,
) -> FeatureBlock:
    """A fabricated but non-`synthetic` feature block whose first column tracks the target.

    `synthetic` is the contract's integrity flag (A&D §A3), not "is this fixture data": a block a
    test wants fit/scored must be `synthetic=False`. The numbers are fixture numbers.
    """
    rng = np.random.default_rng(seed)
    rows = []
    for rec in records:
        base = float(rec.target)
        row = [base + noise * float(rng.normal())]
        row += [float(rng.normal()) for _ in range(n_features - 1)]
        rows.append(row)
    matrix = np.asarray(rows, dtype=float)
    return FeatureBlock(
        arm=arm,
        compound_ids=tuple(r.compound_id for r in records),
        matrix=matrix,
        feature_names=tuple(f"f{i}" for i in range(n_features)),
        status=ArmStatus.OK,
        synthetic=synthetic,
    )


def ensemble_fixture(*, seed: int = 0, noise: float = 0.1):
    """`(block, records, split)` in the shape `SurrogateEnsemble.fit` requires (§2.4)."""
    records = permeability_records()
    split = make_split(records, seed=seed)
    block = block_for(records, noise=noise, seed=seed)
    return block, records, split


# ── Barrier, panel and config fixtures (A&D §2.1/§2.2) ────────────────────────

BARRIER_VALUES = {"area_cm2": 1.12, "volume_apical_ml": 0.5, "volume_basolateral_ml": 1.5}


def make_barrier(values: Mapping[str, float] | None = None) -> BarrierParams:
    v = dict(BARRIER_VALUES if values is None else values)
    prov = {
        name: assumed("sealed-suite fixture geometry", "fixture, +/- 50%") for name in v
    }
    return BarrierParams(**v, provenance=prov)


def make_panel() -> Panel:
    """A one-member panel with a dummy (non-biological) sequence, built through the public type."""
    member = PanelMember(
        gene="ABCB1",
        accession="P08183",
        sequence="MKLVACDEFG",
        provenance=cited("sealed-suite fixture", "fixture sequence, 10 aa", RETRIEVED),
    )
    return Panel(members=(member,))


LIMITATION = (
    "This models intestinal (Caco-2) passive permeability and ABCB1 efflux; it is not lung "
    "epithelial transport. The intestinal->lung transfer gap is unquantified."
)


def config_kwargs(**overrides: Any) -> dict[str, Any]:
    kwargs: dict[str, Any] = dict(
        barrier=make_barrier(),
        panel=make_panel(),
        surrogate_model="gbt",
        seed=7,
        ensemble_size=5,
        subsample=0.8,
        anchor_seeds=(0, 1, 2, 3, 4),
        dose_uM=10.0,
        duration_s=3600.0,
        dt_s=1.0,
        limitation=LIMITATION,
        weave_project="organ-chip-sim",
    )
    kwargs.update(overrides)
    return kwargs


def make_config(**overrides: Any) -> EnvConfig:
    """A valid `EnvConfig` (§2.2); pass overrides to vary exactly one field."""
    return EnvConfig(**config_kwargs(**overrides))


def ensemble_prediction(**overrides: Any) -> EnsemblePrediction:
    kwargs: dict[str, Any] = dict(
        log_papp_mean=-6.0,
        log_papp_sd=0.25,
        papp_cm_s_mean=10.0 ** -6.0,
        efflux_propensity_mean=0.3,
        efflux_propensity_sd=0.05,
        n_members=5,
        uncertainty_kind="within_ensemble",
    )
    kwargs.update(overrides)
    return EnsemblePrediction(**kwargs)


def transport_outcome(**overrides: Any) -> TransportOutcome:
    kwargs: dict[str, Any] = dict(
        prediction=ensemble_prediction(),
        equilibrium_fraction=0.42,
        basolateral_exposure=1.23,
        limitation=LIMITATION,
        seed=7,
        config_digest="fixture-digest",
        anchor_delta=None,
    )
    kwargs.update(overrides)
    return TransportOutcome(**kwargs)


# ── A local HTTP origin, so MolabRunner.probe() can be tested whatever client it uses ──

FIXTURE_TOKEN = "sealed-fixture-token-DO-NOT-LEAK-7f3a"


class _Handler(http.server.BaseHTTPRequestHandler):
    status = 200

    def _respond(self) -> None:
        self.send_response(type(self).status)
        body = b'{"ok": true}'
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    do_GET = _respond
    do_POST = _respond
    do_HEAD = _respond

    def log_message(self, *args: Any) -> None:  # keep the suite's output clean
        return


@contextlib.contextmanager
def http_origin(status: int) -> Iterator[str]:
    """Serve `status` on 127.0.0.1 for the body of the with-block; yield its base URL.

    Used instead of monkeypatching an HTTP client, because §2 does not say which client
    `MolabRunner` uses and the suite may not look. A real socket tests the mapping the contract
    actually states (410 -> TERMINATED, 401/403 -> UNAUTHORISED, 5xx -> DOWN, 200 -> READY)
    through whatever client the implementation chose.
    """
    handler = type("Handler", (_Handler,), {"status": status})
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        yield f"http://127.0.0.1:{server.server_address[1]}"
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=5)
