"""pytest plugin that reports the sealed suite in the referee's RESULT dialect.

Loaded only by ``sealed_suite_results.sh`` (``-p referee_plugin``). It prints, on stdout:

- ``PLAN <n>`` once, after collection, where ``<n>`` is the number of collected test items;
- exactly one ``RESULT pass|fail|skip <category>`` per item that ran, at session end.

The category is the first argument of the item's ``v2r_category`` marker. An item without
one reports under ``uncategorised``, so the register halts on an absent category instead of
silently filing the result somewhere else.

A collection error is NOT turned into a result: the plan then counts fewer items than the
suite holds, or the run emits ``RESULT fail collection`` with no plan slot for it, and the
referee refuses the report as unaccounted. A gate that could not collect its test must halt,
never read as a test that ran and failed.

No assertion text, traceback or test name reaches stdout; the referee contract allows the
implementer to see per-category totals only.
"""

from __future__ import annotations

import re

import pytest

UNCATEGORISED = "uncategorised"
_SAFE = re.compile(r"[^A-Za-z0-9_./-]")

_outcomes: dict[str, str] = {}
_categories: dict[str, str] = {}


def _category(item: pytest.Item) -> str:
    marker = item.get_closest_marker("v2r_category")
    if marker is None or not marker.args:
        return UNCATEGORISED
    # A category is untrusted text; keep it to one whitespace-free token.
    return _SAFE.sub("_", str(marker.args[0])) or UNCATEGORISED


def _emit(line: str) -> None:
    # Leading newline: pytest's progress dots do not end their line, and a RESULT glued to
    # them would not match the referee's line shape and would be dropped as unaccounted.
    print(f"\n{line}", flush=True)


def pytest_configure(config: pytest.Config) -> None:
    config.addinivalue_line("markers", "v2r_category(name): the register category of a sealed test")


@pytest.hookimpl(trylast=True)
def pytest_collection_finish(session: pytest.Session) -> None:
    for item in session.items:
        _categories[item.nodeid] = _category(item)
    _emit(f"PLAN {len(session.items)}")


def pytest_collectreport(report: pytest.CollectReport) -> None:
    if report.failed:
        _emit("RESULT fail collection")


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
    # Emitted here, not per phase: during a test's phases pytest captures fd 1, so a line
    # printed from the report hook never reaches the referee. An item collected but never
    # reported (an interrupted run) emits nothing and is counted as unaccounted.
    for nodeid, category in _categories.items():
        if nodeid in _outcomes:
            _emit(f"RESULT {_outcomes[nodeid]} {category}")
