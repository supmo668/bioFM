"""U-202 (R9): primary versus post-hoc result labels, and the draft mark.

Every result in the manuscript carries exactly one of the three exclusive labels. The abstract
and results name the literature-only result as the pre-registered primary result and the
regulatory source as added afterwards. Each verdict row names the assay system and tissue its
evidence was produced in. Material the author has not yet reviewed is marked "draft" at every
place it appears (this is the in-place working-draft mark of R9, distinct from the packaged-PDF
draft mark of R11).
"""

from __future__ import annotations

from pathlib import Path

from chipsim.paper.checks import Finding
from chipsim.paper.v2.plan import ResultLabel

#: The exclusive result labels, re-exported for the label check (R9).
RESULT_LABELS: tuple[ResultLabel, ...] = (
    "pre-registered",
    "added after version 1",
    "exploratory",
)


def check_result_labels(paper_dir: Path) -> list[Finding]:
    """Fail unless every result carries exactly one of :data:`RESULT_LABELS`, the literature-only
    result is named the pre-registered primary, the regulatory source is named added afterwards,
    and each verdict row names its assay system and tissue (R9)."""
    raise NotImplementedError("U-202")


def check_draft_marks(paper_dir: Path, reviewed: bool) -> list[Finding]:
    """When the final text is not yet reviewed, fail unless every place unreviewed material
    appears is marked "draft" in place (R9)."""
    raise NotImplementedError("U-202")
