"""Read the staged findings ledgers without editing them (U-005, U-006).

The seven ledgers under ``workstreams/lung-on-chipsim/findings-staging/`` arrive byte-identical
from ``origin/lung-on-chipsim-staging``. Each carries its own ratification status in its front
matter (``status:``, ``exploratory:``). This module parses that status and, for the roster
re-audit, the per-row evidence bar the ledger assigns; it never rewrites a ledger.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Literal

Ratification = Literal["ratified", "partly_ratified", "unratified"]

#: Repository-relative directory of the staged ledgers.
LEDGER_DIR = Path("workstreams/lung-on-chipsim/findings-staging")


@dataclass(frozen=True)
class Ledger:
    """One staged ledger and the status it declares about itself."""

    path: Path
    slug: str
    ratification: Ratification
    exploratory: bool
    status_text: str


@dataclass(frozen=True)
class EvidenceBarRow:
    """One roster row as the re-audit ledger classifies it (a DRAFTED, unratified verdict)."""

    compound: str
    doi: str
    bar: str
    defect: bool


def load_ledger(path: Path) -> Ledger:
    """Parse one ledger's front matter; refuse a ledger with no ``status``."""
    raise NotImplementedError("U-005")


def load_ledgers(directory: Path) -> tuple[Ledger, ...]:
    """Every ``*.md`` ledger in ``directory``, sorted by file name."""
    raise NotImplementedError("U-005")


def evidence_bar_rows(reaudit: Path) -> tuple[EvidenceBarRow, ...]:
    """The roster rows of the re-audit ledger, one per compound, each with its bar.

    Refuses (raises ``ValueError`` naming the cause) unless every roster compound appears exactly
    once and the measured-target-site count equals the ratified claim.
    """
    raise NotImplementedError("U-006")
