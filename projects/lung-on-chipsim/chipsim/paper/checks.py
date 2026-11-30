"""The paper checks. Each returns findings; an empty list is a pass. Each fails closed.

A :class:`Finding` names the check, the file, the line (when there is one) and what was found,
so a failure points at the place to fix. :func:`run_all` is what ``python -m chipsim.paper
check`` and CI run.
"""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass
from pathlib import Path

from chipsim.paper.claims import ClaimsManifest
from chipsim.paper.ledgers import Ledger

#: Manuscript sections whose numerals must each resolve to a manifest entry (R1).
RESULTS_SECTIONS: tuple[str, ...] = ("sections/results.tex", "sections/audit.tex")

#: Repository-relative paths no branch of this workstream may change (R9).
PROTECTED_PATHS: tuple[str, ...] = (
    "workstreams/lung-on-chipsim/qgr/",
    "workstreams/lung-on-chipsim/paper/",
    "projects/lung-on-chipsim/configs/poc_compounds.yaml",
    "projects/lung-on-chipsim/configs/pgp_adjudication.csv",
)

#: Repository-relative files whose DOIs a bibliography entry may cite (R2).
EVIDENCE_FILES: tuple[str, ...] = (
    "projects/lung-on-chipsim/configs/poc_compounds.yaml",
    "projects/lung-on-chipsim/configs/pgp_adjudication.csv",
    "workstreams/lung-on-chipsim/approvals.md",
)


@dataclass(frozen=True)
class Finding:
    """One failure of one check."""

    check: str
    path: str
    line: int | None
    message: str


def check_numbers(paper_dir: Path, manifest: ClaimsManifest) -> list[Finding]:
    """R1 (U-001): every numeral in a results section is a manifest macro or equals a manifest
    value it is declared against; a manifest value differing from the written number fails and
    names the quantity; an unmanifested numeral fails and names the line."""
    raise NotImplementedError("U-001")


def check_references(paper_dir: Path, repo_root: Path) -> list[Finding]:
    """R2 (U-003): every bibliography entry has a DOI found in :data:`EVIDENCE_FILES`; every
    citation key used in the text has an entry."""
    raise NotImplementedError("U-003")


def check_content(paper_dir: Path) -> list[Finding]:
    """R3 (U-004): no InChIKey-shaped string, DrugBank accession or ``claude.ai`` artifact URL in
    any file of the paper tree (text files; generated files included)."""
    raise NotImplementedError("U-004")


def check_labels(paper_dir: Path, ledgers: Iterable[Ledger]) -> list[Finding]:
    """R4 (U-005): a section that cites an unratified ledger carries an in-place label; the
    exploratory OCT1 material says "exploratory" in its heading or first sentence."""
    raise NotImplementedError("U-005")


def check_structure(paper_dir: Path) -> list[Finding]:
    """R7 (U-007): a limitations section states zero simulation, fit and evaluation runs; the
    scope statement says the claim concerns the literature and the method, not lung biology."""
    raise NotImplementedError("U-007")


def check_protected(repo_root: Path, base: str) -> list[Finding]:
    """R9 (U-009): no path in :data:`PROTECTED_PATHS` differs between ``base`` and ``HEAD``.
    An unresolvable ``base`` is a finding, never a pass."""
    raise NotImplementedError("U-009")


def run_all(paper_dir: Path, repo_root: Path, base: str) -> list[Finding]:
    """Every check above, in order, over one manifest built from ``repo_root``."""
    raise NotImplementedError("U-001")
