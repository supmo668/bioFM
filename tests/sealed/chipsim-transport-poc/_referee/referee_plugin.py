"""pytest plugin that reports the sealed suite in the referee's RESULT dialect.

Loaded only by ``sealed_suite_results.sh``, which stages this file from the sealed branch under a
per-run module name (HACA-498). It appends, to the file named by ``REFEREE_RESULTS_FILE``:

- ``PLAN <n>`` once, after collection, where ``<n>`` is the suite's fixed expected size, read from
  ``REFEREE_EXPECTED_COUNT`` (the runner takes it from ``_referee/expected_count`` on the sealed
  branch), never the number of items that happened to collect;
- one ``RESULT fail collection/<area>`` per test module (or directory) that failed to collect,
  where ``<area>`` is the module name without its ``test_`` prefix (``test_report.py`` ->
  ``collection/report``);
- exactly one ``RESULT pass|fail|skip <category>`` per collected item that ran, at session end.

The category is the first argument of the item's ``v2r_category`` marker. An item without
one reports under ``uncategorised``, so the register halts on an absent category instead of
silently filing the result somewhere else.

HACA-655: the runner passes ``--continue-on-collection-errors``, so one module that cannot import
no longer blanks the run: every other module's tests still run and report. The module that did
not collect still fails the run, under ``collection/<area>``, and its tests' slots stay missing
from the plan: ``PLAN`` is the fixed expected count, so a run with a collection error has fewer
results than its plan and can never be fully accounted, let alone green.

If nothing failed to collect but the number of collected items differs from the expected count
(a test added without bumping ``expected_count``, a module-level skip, a parametrize list that
shrank), or collected items plus failed modules exceed it, the plugin emits
``RESULT fail collection/plan-mismatch``. That too can never be green.

No assertion text, traceback or test name is written; the referee contract allows the
implementer to see per-category totals only.

The lines go to a private file, not stdout: the runner discards pytest's stdout, so a ``RESULT``
line printed by a conftest, a plugin or the code under test never reaches the referee. Without
``REFEREE_RESULTS_FILE`` nothing is written, and the referee refuses the empty report.
"""

from __future__ import annotations

import os
import re

import pytest

UNCATEGORISED = "uncategorised"
_SAFE = re.compile(r"[^A-Za-z0-9_./-]")

_outcomes: dict[str, str] = {}
_categories: dict[str, str] = {}
_collection_failures: list[str] = []


def _expected() -> int | None:
    raw = os.environ.get("REFEREE_EXPECTED_COUNT", "")
    return int(raw) if re.fullmatch(r"[1-9][0-9]*", raw) else None


def _area(nodeid: str) -> str:
    """``sealed/test_report.py`` -> ``report``; a directory (conftest) failure -> its name."""
    head = nodeid.split("::", 1)[0].rstrip("/")
    stem = head.rsplit("/", 1)[-1]
    if stem.endswith(".py"):
        stem = stem[: -len(".py")]
    if stem.startswith("test_"):
        stem = stem[len("test_") :]
    return _SAFE.sub("_", stem) or "suite"


def _category(item: pytest.Item) -> str:
    marker = item.get_closest_marker("v2r_category")
    if marker is None or not marker.args:
        return UNCATEGORISED
    # A category is untrusted text; keep it to one whitespace-free token.
    return _SAFE.sub("_", str(marker.args[0])) or UNCATEGORISED


def _emit(line: str) -> None:
    path = os.environ.get("REFEREE_RESULTS_FILE")
    if not path:
        return
    with open(path, "a", encoding="utf-8") as fh:
        fh.write(f"{line}\n")


def pytest_configure(config: pytest.Config) -> None:
    config.addinivalue_line("markers", "v2r_category(name): the register category of a sealed test")


@pytest.hookimpl(trylast=True)
def pytest_collection_finish(session: pytest.Session) -> None:
    for item in session.items:
        _categories[item.nodeid] = _category(item)
    collected = len(session.items)
    expected = _expected()
    # Without an expected count (the runner always sets one) the plan falls back to what
    # collected plus one slot per failed module, which still never lets a failed module pass.
    plan = expected if expected is not None else collected + len(_collection_failures)
    _emit(f"PLAN {plan}")
    for area in _collection_failures:
        _emit(f"RESULT fail collection/{area}")
    if expected is not None:
        if (not _collection_failures and collected != expected) or (
            collected + len(_collection_failures) > expected
        ):
            _emit("RESULT fail collection/plan-mismatch")


def pytest_collectreport(report: pytest.CollectReport) -> None:
    if report.failed:
        _collection_failures.append(_area(report.nodeid))


def pytest_runtest_logreport(report: pytest.TestReport) -> None:
    nodeid = report.nodeid
    previous = _outcomes.get(nodeid, "pass")
    if report.failed:
        current = "fail"
    elif report.skipped:
        # A skip in setup or call is a skip; an xfail is reported as skipped by pytest and is
        # not evidence the code works, so it lands in the same bucket.
        current = "skip"
    else:
        current = "pass"
    rank = {"pass": 0, "skip": 1, "fail": 2}
    _outcomes[nodeid] = current if rank[current] > rank[previous] else previous


@pytest.hookimpl(trylast=True)
def pytest_sessionfinish(session: pytest.Session) -> None:
    # Emitted once, at the end, from the outcomes pytest itself reported. An item collected but
    # never reported (an interrupted run) emits nothing and is counted as unaccounted.
    for nodeid, category in _categories.items():
        if nodeid in _outcomes:
            _emit(f"RESULT {_outcomes[nodeid]} {category}")
