"""pytest wiring for the organ-chip-sim (Phase A) sealed challenge suite.

Written from `workstreams/organ-chip-sim/AND.md` §2 (the interface contract) plus the sealed
invariants it names — §2.4 (the ensemble), §5.2 (the sandbox floor), §6/§A6 (the EnvOpt
do-nothing/known-good pair), §A3 (integrity), §A5 (the ml lens M6/M7/M8) — and PLAN task P0.1,
with **no sight of the implementation**. The implementation (`chipsim_transport.env`,
`chipsim_transport.surrogate.ensemble`, and the `runners/molab.py` pause-prompt refine) does not
exist when this suite is authored; the implementer never reads this suite. Helpers live in
`cs_helpers.py`.

Scope (P0.1): only the **new** surfaces are sealed — `env/`, `surrogate/ensemble.py`, and the
molab pause-prompt seam. The reused `chipsim_transport` engine (surrogate/features/eval/obs/
runners/report) is **not** re-tested here; it is driven only as a dependency of the new surfaces.

Every test reports under one referee category, `<deliverable>/<requirement>`, derived from the
module it lives in and the requirement token its name starts with:

    test_r1_step_before_reset_raises           in test_environment.py -> environment/R1
    test_m6_every_member_is_fit_on_train_only  anywhere               -> functional/learning-validity

The ml-lens tests (M6/M7/M8) all report under `functional/learning-validity`: this workstream's
lens profile is `ml` (A&D §A5), M1-M5 (RL policy) do not apply to a supervised ensemble, and the
lens's learning-validity category is the one the register expects to carry M6-M8.

A test whose name carries no requirement token reports under `<deliverable>/contract` — a real
category (the shape of the contract itself) rather than a silent miss.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))

_DELIVERABLE = {
    "test_outcome": "outcome",
    "test_config": "config",
    "test_ensemble": "ensemble",
    "test_sanity_pair": "sanity",
    "test_leakage": "leakage",
    "test_molab": "molab",
    "test_environment": "environment",
}

_ML_LENS = {"M6", "M7", "M8"}
_REQ = re.compile(r"^test_(?P<req>r[1-7]|m[6-8]|a3)_")


def requirement_category(module: str, name: str) -> str:
    deliverable = _DELIVERABLE.get(module, "environment")
    match = _REQ.match(name)
    if match is None:
        return f"{deliverable}/contract"
    req = match.group("req").upper()
    if req in _ML_LENS:
        return "functional/learning-validity"
    return f"{deliverable}/{req}"


def pytest_configure(config: pytest.Config) -> None:
    config.addinivalue_line("markers", "v2r_category(name): the register category of a sealed test")


def pytest_collection_modifyitems(items: list[pytest.Item]) -> None:
    for item in items:
        module = Path(str(item.fspath)).stem
        name = getattr(item, "originalname", None) or item.name
        item.add_marker(pytest.mark.v2r_category(requirement_category(module, name)))
