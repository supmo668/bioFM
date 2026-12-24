"""U-211 (R11): the author's decisions record and the sign-off gate on packaging.

The decision record lists each key decision with the author's ruling and its date: each
analysis-plan threshold, each control, each verdict change, each audit verdict and each OCT1
verdict carried from version 1, the simulator parameter file, the title and the final text. The
decision check fails naming any key decision with no ruling. With no recorded sign-off of the
final text the packaging job produces a PDF marked "draft" on every page and no deposit bundle; a
sign-off recorded against an earlier text than the one being packaged is refused, naming the
files that changed since. With the author's sign-off the packaged PDF carries no draft mark and
no ratification notice.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from chipsim.paper.checks import Finding


@dataclass(frozen=True)
class Decision:
    """One key decision recorded as the author's, with its ruling and date."""

    key: str
    description: str
    ruling: str | None
    date: str | None


@dataclass(frozen=True)
class SignoffState:
    """Whether a sign-off exists and whether it matches the text being packaged."""

    signed: bool
    signed_text_digest: str | None
    changed_since: tuple[str, ...]


def build_decision_record(project_root: Path) -> tuple[Decision, ...]:
    """The decision record: every key decision with the author's ruling and date (R11)."""
    raise NotImplementedError("U-211")


def check_decisions(project_root: Path) -> list[Finding]:
    """Fail naming any key decision with no ruling by the author (R11)."""
    raise NotImplementedError("U-211")


def signoff_state(project_root: Path, paper_dir: Path) -> SignoffState:
    """Whether the final text is signed off and matches the text being packaged (R11)."""
    raise NotImplementedError("U-211")


def check_signoff_for_packaging(project_root: Path, paper_dir: Path) -> list[Finding]:
    """Fail unless the packaging precondition holds: a draft-marked PDF and no bundle with no
    sign-off; a refusal naming changed files when the sign-off predates the packaged text (R11)."""
    raise NotImplementedError("U-211")
