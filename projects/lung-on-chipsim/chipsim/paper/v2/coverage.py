"""U-204 (R3): the structured-source sweep and its 26-row coverage table.

Every roster row is checked against each structured source class (product labels, regulator
reviews, public assay databases). The coverage table has 26 rows and one column per source
class, and every cell is "found", "not found" or "unread" with a reason. A found cell carries a
verbatim quote, the source identifier and the assay system the statement was made in; a not-found
cell carries the lookup or query and its date.

A drafted value the author has not ruled is excluded from every verdict count. A verdict changed
by the author's ruling shows the version 1 and version 2 counts side by side, labelled as made
after version 1. The provenance check confirms a dated snapshot of the version 1 verdicts exists
and is identical to version 1's verdict file, and fails naming any tracked verdict that differs
from that snapshot with no matching ruling. The two wrong-source rows keep their defect label.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Literal

from chipsim.paper.checks import Finding

#: The state of one coverage cell (R3).
CellState = Literal["found", "not found", "unread"]


@dataclass(frozen=True)
class CoverageCell:
    """One (roster row, source class) cell of the coverage table."""

    compound: str
    source_class: str
    state: CellState
    quote: str | None
    source_id: str | None
    assay_system: str | None
    lookup: str | None
    lookup_date: str | None
    reason: str | None


def build_coverage_table(project_root: Path) -> tuple[CoverageCell, ...]:
    """Build the 26-row coverage table with one cell per source class, no empty cell (R3)."""
    raise NotImplementedError("U-204")


def check_coverage(paper_dir: Path, project_root: Path) -> list[Finding]:
    """Fail unless the table is 26 rows by source class with every cell complete for its state,
    and no drafted-but-unruled value enters a verdict count (R3)."""
    raise NotImplementedError("U-204")


def check_provenance(repo_root: Path, project_root: Path) -> list[Finding]:
    """Fail unless the dated version 1 verdict snapshot exists and matches version 1's file, and
    no tracked verdict differs from it without a matching ruling of the author (R3, R10)."""
    raise NotImplementedError("U-204")
