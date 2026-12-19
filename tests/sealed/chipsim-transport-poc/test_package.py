"""The shape of the contract itself: modules, exception homes, constants, enum values.

A&D §2 names every exception's module ("raises LeakageError" is not testable until the suite
knows what to import") and fixes the string value of every enum member. These are cheap, but
they are the vocabulary every other test is written in, so they are asserted first.
"""

from __future__ import annotations

import importlib

import pytest

MODULES = (
    "chipsim_transport.provenance",
    "chipsim_transport.corpus.ingest",
    "chipsim_transport.corpus.units",
    "chipsim_transport.corpus.scaffold",
    "chipsim_transport.corpus.split",
    "chipsim_transport.features.base",
    "chipsim_transport.features.fallback",
    "chipsim_transport.features.lbm",
    "chipsim_transport.features.cache",
    "chipsim_transport.features.panel",
    "chipsim_transport.runners.base",
    "chipsim_transport.runners.policy",
    "chipsim_transport.runners.insufficiency",
    "chipsim_transport.runners.molab",
    "chipsim_transport.runners.vertex",
    "chipsim_transport.runners.spend",
    "chipsim_transport.surrogate.model",
    "chipsim_transport.surrogate.scaler",
    "chipsim_transport.sandbox.transport",
    "chipsim_transport.sandbox.barrier",
    "chipsim_transport.eval.harness",
    "chipsim_transport.eval.nullbar",
    "chipsim_transport.obs.weave",
    "chipsim_transport.obs.checkpoint",
    "chipsim_transport.obs.stage",
    "chipsim_transport.report",
)

# (exception name, module) exactly as the A&D §2 table homes them.
EXCEPTIONS = (
    ("ProvenanceError", "chipsim_transport.provenance"),
    ("CorpusError", "chipsim_transport.corpus.ingest"),
    ("UnitError", "chipsim_transport.corpus.units"),
    ("ScaffoldError", "chipsim_transport.corpus.scaffold"),
    ("SplitError", "chipsim_transport.corpus.split"),
    ("LeakageError", "chipsim_transport.corpus.split"),
    ("SeedError", "chipsim_transport.eval.harness"),
    ("SyntheticDataError", "chipsim_transport.eval.harness"),
    ("ArmUnavailableError", "chipsim_transport.eval.harness"),
    ("NullBarError", "chipsim_transport.eval.nullbar"),
    ("InsufficiencyError", "chipsim_transport.runners.insufficiency"),
    ("SpendRefused", "chipsim_transport.runners.spend"),
    ("RunnerError", "chipsim_transport.runners.base"),
    ("TracingError", "chipsim_transport.obs.weave"),
    ("CheckpointError", "chipsim_transport.obs.checkpoint"),
    ("ReportError", "chipsim_transport.report"),
)


@pytest.mark.parametrize("name", MODULES)
def test_module_imports(name: str) -> None:
    """Every module §2 names imports, with no GPU, network or credential present."""
    assert importlib.import_module(name) is not None


@pytest.mark.parametrize(("name", "module"), EXCEPTIONS)
def test_exception_is_homed(name: str, module: str) -> None:
    """Each exception exists in the module §2 homes it to, and is raisable."""
    obj = getattr(importlib.import_module(module), name)
    assert isinstance(obj, type) and issubclass(obj, Exception)


def test_spend_refused_is_a_runtime_error() -> None:
    """§2: `class SpendRefused(RuntimeError)`."""
    from chipsim_transport.runners.spend import SpendRefused

    assert issubclass(SpendRefused, RuntimeError)


def test_enum_values() -> None:
    """Every enum member's string value, as §2 fixes it."""
    from chipsim_transport.corpus.ingest import TASK_EFFLUX, TASK_PERMEABILITY
    from chipsim_transport.features.base import ARM_FALLBACK, ARM_LBM, ArmStatus
    from chipsim_transport.provenance import Kind
    from chipsim_transport.runners.base import GpuLeg, RunnerState
    from chipsim_transport.runners.insufficiency import FindingKind
    from chipsim_transport.surrogate.model import Head

    assert (Kind.CITED, Kind.DERIVED, Kind.ASSUMED) == ("cited", "derived", "assumed")
    assert (ArmStatus.OK, ArmStatus.UNAVAILABLE) == ("ok", "unavailable")
    assert (ARM_FALLBACK, ARM_LBM) == ("fallback", "lbm")
    assert (TASK_PERMEABILITY, TASK_EFFLUX) == ("permeability", "efflux")
    assert (GpuLeg.SANITY_PROBE, GpuLeg.CORPUS_PASS, GpuLeg.FINE_TUNE) == (
        "sanity_probe",
        "corpus_pass",
        "fine_tune",
    )
    assert (RunnerState.READY, RunnerState.TERMINATED, RunnerState.DOWN, RunnerState.UNAUTHORISED) == (
        "ready",
        "terminated",
        "down",
        "unauthorised",
    )
    assert (FindingKind.FIT, FindingKind.FINISH, FindingKind.AVAILABILITY) == (
        "fit",
        "finish",
        "availability",
    )
    assert (Head.PERMEABILITY, Head.EFFLUX) == ("permeability", "efflux")


def test_constants() -> None:
    """The named constants other requirements are asserted against."""
    from chipsim_transport.corpus.ingest import SOURCES
    from chipsim_transport.corpus.scaffold import ACYCLIC
    from chipsim_transport.corpus.units import LOG_PAPP_MAX, LOG_PAPP_MIN
    from chipsim_transport.eval.harness import EvalHarness
    from chipsim_transport.obs.weave import DEFAULT_ENTITY, DEFAULT_PROJECT
    from chipsim_transport.report import LIMITATION_HEADING, REQUIRED_SECTIONS
    from chipsim_transport.runners.insufficiency import FINDINGS_HEADING
    from chipsim_transport.runners.spend import DEFAULT_CAP_USD

    assert (LOG_PAPP_MIN, LOG_PAPP_MAX) == (-10.0, -2.0)
    assert ACYCLIC == "<acyclic>"
    assert set(SOURCES) == {"Caco2_Wang", "pgp_broccatelli"}
    assert EvalHarness.MIN_SEEDS == 5
    assert DEFAULT_CAP_USD == 300.0
    assert (DEFAULT_ENTITY, DEFAULT_PROJECT) == ("wildcard-ml", "chipsim-transport-poc")
    assert FINDINGS_HEADING == "## Insufficiency findings"
    assert LIMITATION_HEADING == "## Limitations"
    assert LIMITATION_HEADING in REQUIRED_SECTIONS


def test_r2_the_efflux_source_is_the_name_that_loads() -> None:
    """A&D M-2: the loader name is `pgp_broccatelli`; `Pgp` raises in PyTDC 0.4.x.

    The PVR's R1 text says `Pgp`; §2 records that as a naming defect in an approved document
    and fixes `SOURCES` to the name that loads. A source map carrying `Pgp` would fail at the
    first ingest, so the name is pinned here rather than discovered on the runner.
    """
    from chipsim_transport.corpus.ingest import SOURCES

    assert "Pgp" not in SOURCES
    assert "pgp_broccatelli" in SOURCES
