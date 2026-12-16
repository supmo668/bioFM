"""U-210 (R10): the version 2 deposit bundle and the change list against version 1.

The CI packaging job produces the compiled PDF and the source bundle. The version 1 checks for
derived numbers, citations in evidence and forbidden content still pass; the version 1 checks
that required the ratification notice or the agent wording are replaced by the R7 and R11 checks,
and the change list names each one it replaces. The change list names every number in the version
1 results that differs in version 2, with the reason. The provenance check fails naming any new
biological value with no quote, source or ruling, and passes an assumed simulator range only if
it is labelled "assumed" and carries a stated width.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from chipsim.paper.checks import Finding


@dataclass(frozen=True)
class ChangeListEntry:
    """One difference from version 1: the quantity, its two values and the reason for the change."""

    quantity: str
    version1_value: str
    version2_value: str
    reason: str


def build_change_list(project_root: Path, version1_ref: str) -> tuple[ChangeListEntry, ...]:
    """The change list: every version 1 results number that differs in version 2, with its reason,
    and each version 1 check replaced by R7/R11 (R10)."""
    raise NotImplementedError("U-210")


def check_new_value_provenance(project_root: Path) -> list[Finding]:
    """Fail naming any new biological value with no quote, source or ruling; an assumed simulator
    range passes only if labelled "assumed" with a stated width (R10)."""
    raise NotImplementedError("U-210")
