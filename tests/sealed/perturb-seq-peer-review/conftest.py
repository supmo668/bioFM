"""pytest wiring for the perturb-seq-peer-review sealed suite; the helpers live in prs_helpers.py."""

from __future__ import annotations

import re
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))

from prs_helpers import FixtureRepo, build_repo  # noqa: E402


def pytest_configure(config: pytest.Config) -> None:
    config.addinivalue_line("markers", "v2r_category(name): the register category of a sealed test")


# The referee reports each test under one category, ``<deliverable>/<requirement>``, read from the
# test's name: ``test_t3_4b_...`` in test_venues.py is ``venues/T3.4b``, ``test_c9_...`` is
# ``cli/C9``, ``test_cr12_...`` (an AND.md contract reading) in test_venues.py is ``venues/CR12``.
# ``test_lock_...`` is the C9 lock check (``lock/C9``); ``test_schema_...`` checks the
# review_report.yaml schema of AND.md "Data & state" (``review/data-state``). This per-test marker
# overrides the module-level one. A name that matches no rule keeps the module's category, which is
# not a requirement and shows as a defect in the register.
_DELIVERABLE = {
    "test_cli_and_lock": "cli",
    "test_venues": "venues",
    "test_review": "review",
    "test_changes": "changes",
    "test_changes_merge": "changes",
    "test_package": "package",
    "test_evidence": "evidence",
    "test_caltech": "caltech",
    "test_citations": "citations",
}
_REQ = re.compile(r"^test_(?:(?P<t>t\d+)(?:_(?P<sub>\d+[a-z]?)(?=_))?|(?P<cr>(?:cr|c|r)\d+))_")


def requirement_category(module: str, name: str) -> str | None:
    deliverable = _DELIVERABLE.get(module)
    if deliverable is None:
        return None
    if name.startswith("test_lock_"):
        return "lock/C9"
    if name.startswith("test_schema_"):
        return f"{deliverable}/data-state"
    m = _REQ.match(name)
    if not m:
        return None
    if m.group("cr"):
        return f"{deliverable}/{m.group('cr').upper()}"
    req = m.group("t").upper()
    if m.group("sub"):
        req += "." + m.group("sub")
    return f"{deliverable}/{req}"


def pytest_collection_modifyitems(items: list[pytest.Item]) -> None:
    for item in items:
        module = Path(str(item.fspath)).stem
        category = requirement_category(module, getattr(item, "originalname", item.name))
        if category:
            item.add_marker(pytest.mark.v2r_category(category))


@pytest.fixture
def repo(tmp_path: Path) -> FixtureRepo:
    """A clean fixture root: the lock is clean, approvals rows 1-13 exist (row 6 with its card), PR/ is empty."""
    return build_repo(tmp_path)
