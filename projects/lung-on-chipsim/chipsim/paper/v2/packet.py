"""U-209 (R8): the blinded adjudication packet and the agreement statistic.

The packet writes one entry per roster row with the evidence quotes and sources and no verdict,
ruling note or verdict count, so a second reader can rule from it without seeing the author's
verdicts. The blinding check fails if any entry holds a verdict, a ruling note or a count. When a
test packet is completed with known verdicts, the agreement command reports the raw agreement and
Cohen's kappa with a 95% interval and lists the rows that disagree. Version 2 ships the packet
without a second adjudicator; the limitations state that all verdicts are one person's.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from chipsim.paper.checks import Finding


@dataclass(frozen=True)
class Agreement:
    """Agreement between two readers over the roster: raw agreement and Cohen's kappa."""

    raw_agreement: float
    kappa: float
    kappa_low: float
    kappa_high: float
    disagreements: tuple[str, ...]


def build_blinded_packet(project_root: Path, out_dir: Path) -> Path:
    """Write one blinded entry per roster row: evidence quotes and sources, no verdict (R8)."""
    raise NotImplementedError("U-209")


def check_blinding(packet_dir: Path) -> list[Finding]:
    """Fail if any packet entry holds a verdict, a ruling note or a verdict count (R8)."""
    raise NotImplementedError("U-209")


def agreement(author_verdicts: Path, second_reader_verdicts: Path) -> Agreement:
    """Raw agreement and Cohen's kappa with a 95% interval, and the disagreeing rows (R8)."""
    raise NotImplementedError("U-209")
