"""U-203 (R4): the search protocol, the 26-row flow table, and the roster-selection flow.

The methods name each database, the query template, the search dates and the rule for reading a
hit. The flow table gives, for each of the 26 roster rows, the sources searched, the query
string, the date, hits, screened, read in full and the resulting verdict. A step reconstructed
from the record rather than logged at the time is labelled "reconstructed", and the methods state
how many of the 26 rows are reconstructed.

Counted from the project's own record at design (A&D §5): 11 of 26 rows carry an exact query
string and a hit count; the remaining 15 do not and are reconstructed. Because fewer than 20 rows
were logged at the time, the control run (R2) tests a reconstructed protocol and the paper says so.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from chipsim.paper.checks import Finding


@dataclass(frozen=True)
class FlowRow:
    """One roster row's search flow. A count is ``None`` when it was not logged at the time."""

    compound: str
    sources: tuple[str, ...]
    query: str
    date: str
    hits: int | None
    screened: int | None
    read_full: int | None
    verdict: str
    reconstructed: bool


@dataclass(frozen=True)
class ExclusionStep:
    """One step of the roster selection: a named filter and how many it removed."""

    description: str
    removed: int
    reconstructed: bool


def build_flow_table(project_root: Path) -> tuple[FlowRow, ...]:
    """Assemble the 26-row flow table from the tracked search record (R4)."""
    raise NotImplementedError("U-203")


def reconstructed_count(rows: tuple[FlowRow, ...]) -> int:
    """How many of the rows are reconstructed rather than logged at the time (R4)."""
    raise NotImplementedError("U-203")


def roster_selection_flow(project_root: Path) -> tuple[ExclusionStep, ...]:
    """The candidate-set size, each exclusion step with its count, and the 26 selected (R4)."""
    raise NotImplementedError("U-203")


def check_flow(paper_dir: Path, project_root: Path) -> list[Finding]:
    """Fail unless the methods name the databases/query template/dates/read rule, every row has a
    full flow record, each reconstructed step is labelled, and the reconstructed count is stated."""
    raise NotImplementedError("U-203")
