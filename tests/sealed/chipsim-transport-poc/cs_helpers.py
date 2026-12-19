"""Fixtures and stubs for the chipsim-transport-poc sealed suite.

Everything here is built from the A&D §2 interface contract only. Nothing imports, reads or
reasons about `projects/chipsim-transport/`'s internals: the stubs below implement the §2
protocols (`Runner`, and the duck-typed surface `RunnerPolicy` exposes to `BoltzArm`) so the
suite can exercise the contract boundary without a GPU, a network or a credential.
"""

from __future__ import annotations

import contextlib
import http.server
import threading
from dataclasses import dataclass
from datetime import date, datetime, timezone
from pathlib import Path
from typing import Any, Iterator, Mapping, Sequence

import numpy as np

from chipsim_transport.corpus.ingest import (
    TASK_EFFLUX,
    TASK_PERMEABILITY,
    CompoundRecord,
    canonical_id,
)
from chipsim_transport.features.base import ARM_FALLBACK, ArmStatus, FeatureBlock
from chipsim_transport.provenance import cited
from chipsim_transport.runners.base import GpuResult, RunnerHealth, RunnerState

RETRIEVED = date(2026, 12, 18)
MEASURED_AT = datetime(2026, 12, 18, 12, 0, 0, tzinfo=timezone.utc)

# Thirty-six molecules over four ring systems and one acyclic bucket. The groupings are
# properties of the molecules, not of any implementation: each homologous series shares one
# Bemis-Murcko scaffold, and the alkanols have no ring system at all.
BENZENE = tuple("c1ccccc1" + "C" * n for n in range(1, 11))
NAPHTHALENE = tuple("c1ccc2ccccc2c1" + "C" * n for n in range(1, 7))
PYRIDINE = tuple("c1ccncc1" + "C" * n for n in range(1, 7))
INDOLE = tuple("c1ccc2[nH]ccc2c1" + "C" * n for n in range(1, 7))
ALKANOLS = tuple("C" * n + "O" for n in range(2, 10))

ALL_SMILES = BENZENE + NAPHTHALENE + PYRIDINE + INDOLE + ALKANOLS


def _log_papp(i: int) -> float:
    """A fixture target inside the measured Caco2_Wang band.

    A&D M-1 measured `Y` already on the log10(Papp) scale, range -7.76 .. -3.51. Nothing
    here is a biological claim: these are fixture numbers chosen to sit inside the unit
    envelope the contract declares, and they never leave the suite.
    """
    return round(-7.4 + 3.6 * ((i * 7) % 17) / 16.0, 3)


def record(
    smiles: str,
    *,
    target: float,
    task: str = TASK_PERMEABILITY,
    source: str = "Caco2_Wang",
    source_id: str = "fixture",
) -> CompoundRecord:
    """One CompoundRecord with `cited` provenance, built through the public constructor."""
    return CompoundRecord(
        compound_id=canonical_id(smiles),
        smiles=canonical_id(smiles),
        source_id=source_id,
        source=source,
        target=target,
        task=task,
        provenance=cited(source, f"fixture row for {smiles}", RETRIEVED),
    )


def permeability_records(smiles: Sequence[str] = ALL_SMILES) -> list[CompoundRecord]:
    return [record(s, target=_log_papp(i), source_id=f"P{i}") for i, s in enumerate(smiles)]


def efflux_records(smiles: Sequence[str] = ALL_SMILES) -> list[CompoundRecord]:
    return [
        record(
            s,
            target=float(i % 2),
            task=TASK_EFFLUX,
            source="pgp_broccatelli",
            source_id=f"E{i}",
        )
        for i, s in enumerate(smiles)
    ]


def block_for(
    records: Sequence[CompoundRecord],
    *,
    arm: str = ARM_FALLBACK,
    n_features: int = 4,
    synthetic: bool = False,
    noise: float = 0.0,
    seed: int = 0,
) -> FeatureBlock:
    """A fabricated but non-`synthetic` feature block whose first column tracks the target.

    `synthetic` is the contract's integrity flag (A&D §A3), not "is this fixture data": a
    block a test wants *scored* must be `synthetic=False`, because §A3 makes scoring refuse a
    synthetic block. The numbers below are fixture numbers and are never reported anywhere.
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


# ── Runner stubs (the §2 `Runner` protocol) ──────────────────────────────────


@dataclass
class StubRunner:
    """A `Runner` with a fixed health. Records whether anything asked it to run."""

    name: str = "stub"
    health: RunnerHealth = RunnerHealth(state=RunnerState.READY, detail="stub ready")
    rows: Mapping[str, tuple[float, ...]] | None = None
    probes: int = 0
    jobs: list[Any] = None  # type: ignore[assignment]

    def __post_init__(self) -> None:
        if self.jobs is None:
            self.jobs = []

    def probe(self) -> RunnerHealth:
        self.probes += 1
        return self.health

    def run(self, job: Any) -> GpuResult:
        self.jobs.append(job)
        rows = self.rows or {cid: (1.0, 2.0) for cid in getattr(job, "compound_ids", ())}
        return GpuResult(leg=job.leg, rows=rows, seconds=0.01, usd=0.0)


def unusable_runner(state: RunnerState) -> StubRunner:
    return StubRunner(name="stub", health=RunnerHealth(state=state, detail=f"stub {state}"))


@dataclass
class StubPolicy:
    """The surface `BoltzArm` is given: `select(leg) -> Runner`, or a refusal."""

    runner: Any = None
    raises: BaseException | None = None
    legs: list[Any] = None  # type: ignore[assignment]

    def __post_init__(self) -> None:
        if self.legs is None:
            self.legs = []

    def select(self, leg: Any) -> Any:
        self.legs.append(leg)
        if self.raises is not None:
            raise self.raises
        return self.runner


# ── tools/spend fixtures ─────────────────────────────────────────────────────


def write_spend_tool(repo_root: Path, *, exit_code: int = 0, executable: bool = True) -> Path:
    """Write a `tools/spend` stand-in under `repo_root` with the given exit code."""
    tools = repo_root / "tools"
    tools.mkdir(parents=True, exist_ok=True)
    spend = tools / "spend"
    spend.write_text(f"#!/bin/sh\nexit {exit_code}\n", encoding="utf-8")
    if executable:
        spend.chmod(0o755)
    else:
        spend.chmod(0o644)
    return spend


# ── A local HTTP origin, so probe() can be tested whatever client it uses ────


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
    `MolabRunner` uses and the suite may not look. A real socket tests the mapping the
    contract actually states (410 -> TERMINATED, 401/403 -> UNAUTHORISED, 5xx -> DOWN,
    200 -> READY) through whatever client the implementation chose.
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


@contextlib.contextmanager
def closed_port() -> Iterator[str]:
    """Yield a base URL on 127.0.0.1 whose port has just been closed."""
    import socket

    sock = socket.socket()
    sock.bind(("127.0.0.1", 0))
    port = sock.getsockname()[1]
    sock.close()
    yield f"http://127.0.0.1:{port}"


# ── ledger fixtures ──────────────────────────────────────────────────────────

FINDING_ROW = "| {leg} | {kind} | {measured_at} | {evidence} |"


def write_ledger(path: Path, rows: Sequence[str] = (), *, heading: str | None = None) -> Path:
    """Write a ledger whose `## Insufficiency findings` table holds `rows` verbatim."""
    from chipsim_transport.runners.insufficiency import FINDINGS_HEADING

    head = FINDINGS_HEADING if heading is None else heading
    lines = [
        "# Ledger",
        "",
        "Some prose the parser must not mistake for a finding.",
        "",
        head,
        "",
        "| leg | kind | measured_at | evidence |",
        "| --- | --- | --- | --- |",
    ]
    lines.extend(rows)
    lines.append("")
    path.write_text("\n".join(lines), encoding="utf-8")
    return path


def finding_row(leg: str, kind: str, *, measured_at: str | None = None, evidence: str = "measured") -> str:
    stamp = measured_at if measured_at is not None else MEASURED_AT.isoformat()
    return FINDING_ROW.format(leg=leg, kind=kind, measured_at=stamp, evidence=evidence)
