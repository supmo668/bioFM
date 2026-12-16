"""U-206 (R5): intervals on every proportion, the power statement, and the approval-era analysis.

Every proportion in the results carries a 95% interval; the paper check fails naming any line
that does not. The power section names the test fixed in the analysis plan, the two-sided 0.05
level, and the smallest departure that test can detect at 80% power with the number of ruled
rows; it calls the 4-versus-2 contrast informative only if the observed departure is at least
that smallest detectable departure. A power figure computed from the observed counts is a
finding. The approval-era analysis reports the unknown rate by approval era with intervals and is
labelled "exploratory".
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from chipsim.paper.checks import Finding


@dataclass(frozen=True)
class EraRate:
    """The unknown rate for one approval era, with its 95% interval (R5, exploratory)."""

    era: str
    unknown: int
    total: int
    rate: float
    interval_low: float
    interval_high: float


def wilson_interval(successes: int, total: int, confidence: float = 0.95) -> tuple[float, float]:
    """The Wilson score interval for a binomial proportion, named as such in the report (R5)."""
    raise NotImplementedError("U-206")


def smallest_detectable_departure(
    n_rows: int, test: str, alpha: float = 0.05, power: float = 0.80
) -> float:
    """The smallest departure the plan-fixed contrast test can detect at ``power`` and ``alpha``."""
    raise NotImplementedError("U-206")


def era_unknown_rates(project_root: Path) -> tuple[EraRate, ...]:
    """The unknown rate by approval era, each with its interval; labelled exploratory (R5)."""
    raise NotImplementedError("U-206")


def check_intervals(paper_dir: Path) -> list[Finding]:
    """Fail naming any proportion in the results with no 95% interval beside it (R5)."""
    raise NotImplementedError("U-206")


def check_power_section(paper_dir: Path) -> list[Finding]:
    """Fail unless the power section names its plan-fixed test and the smallest detectable
    departure, and fail if a power figure computed from the observed counts is reported (R5)."""
    raise NotImplementedError("U-206")
