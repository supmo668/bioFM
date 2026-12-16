"""U-201 (R1): the analysis plan fixed before any run, and the plan check.

One dated commit holds every version 2 analysis, its rule, and whether it is confirmatory or
exploratory. The check proves, from the repository history, that the plan commit is older than
every version 2 result file and was pushed before the first result was committed; that every
result has a plan entry; and that an entry amended after its result existed, or introduced by a
commit not older than its result, forces the "exploratory" label at build time.

The plan also states the five numbers and rules the build may not invent: the control inclusion
rule, the minimum detection rate for the control run, the test for the yes-versus-no contrast,
the simulator's detection threshold and range rule, and the AI term list for the paper check
(R7). The author sets each at the blueprint review; this module reads them, it does not choose
them.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Literal

from chipsim.paper.checks import Finding

#: The three exclusive result labels (PVR Requirements preamble, R9). "pre-registered" is the
#: version 1 literature-only primary result and nothing else.
ResultLabel = Literal["pre-registered", "added after version 1", "exploratory"]


@dataclass(frozen=True)
class PlanEntry:
    """One analysis named in the plan, with the rule fixed before its result existed."""

    analysis: str
    rule: str
    confirmatory: bool
    result_files: tuple[str, ...]


@dataclass(frozen=True)
class AnalysisPlan:
    """The whole analysis plan: its entries and the numbers/rules the build may not invent."""

    entries: tuple[PlanEntry, ...]
    control_inclusion_rule: str
    min_detection_rate: float
    contrast_test: str
    sim_detection_threshold: float
    sim_range_rule: str
    ai_term_list: tuple[str, ...]


def load_plan(plan_path: Path) -> AnalysisPlan:
    """Parse the analysis-plan file into an :class:`AnalysisPlan`."""
    raise NotImplementedError("U-201")


def label_for(entry: PlanEntry, plan_commit_time: int, result_commit_time: int) -> ResultLabel:
    """The label a result earns: confirmatory only if its rule predates it and was not amended."""
    raise NotImplementedError("U-201")


def check_plan(repo_root: Path, paper_dir: Path, plan_path: Path) -> list[Finding]:
    """Fail closed unless the plan commit predates and was pushed before every version 2 result,
    every result has an entry, and the plan states all five required numbers and rules (R1)."""
    raise NotImplementedError("U-201")
