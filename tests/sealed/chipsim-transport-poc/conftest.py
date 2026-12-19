"""pytest wiring for the chipsim-transport-poc sealed suite.

Written from `workstreams/chipsim-transport-poc/A-and-D.md` §2 (the interface contract, as
revised by AM-1 and AM-2) plus `PVR.md` R1-R9 and the ml lens M6-M8, with no sight of
`projects/chipsim-transport/`. Helpers live in `cs_helpers.py`.

Every test reports under one referee category, `<deliverable>/<requirement>`, derived from the
module it lives in and the requirement token its name starts with:

    test_r2_molab_is_the_default_for_every_leg   in test_policy.py   -> runner-policy/R2
    test_m7_cache_key_is_the_compound            anywhere            -> functional/learning-validity

The ml-lens tests (M6/M7/M8) all report under `functional/learning-validity`: this workstream's
lens profile is `ml`, M1-M5 (RL policy) do not apply to a supervised POC, and the lens's
learning-validity category is the one the register expects to carry M6-M8.

A test whose name carries no requirement token reports under `<deliverable>/contract`, which is
a real category (the shape of the contract itself) rather than a silent miss.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))

_DELIVERABLE = {
    "test_package": "package",
    "test_provenance": "provenance",
    "test_corpus": "corpus",
    "test_split": "corpus",
    # AM-4 (gap 7): the three §2.1 file schemas. Their own deliverable, because "the
    # pre-registered bar as a file" is a different thing from the bar as an object: the
    # config is what a reviewer reads, and a failure here is a failure of pre-registration
    # rather than of arithmetic.
    "test_configs": "config",
    "test_features": "features",
    "test_policy": "runner-policy",
    "test_runners": "runner-policy",
    "test_surrogate": "surrogate",
    "test_sandbox": "sandbox",
    "test_eval": "eval",
    "test_report": "report",
    "test_obs": "obs",
}

_ML_LENS = {"M6", "M7", "M8"}
_REQ = re.compile(r"^test_(?P<req>r[1-9]|m[6-8]|a[23])_")


def requirement_category(module: str, name: str) -> str:
    deliverable = _DELIVERABLE.get(module, "package")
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
