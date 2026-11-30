"""Generated tables and figures (U-006). Nothing in ``paper/tables`` or ``paper/figures`` is drawn
by hand.

Tables are LaTeX (``booktabs``); figures are pgfplots source (``.tex``) compiled with the paper,
so the generator needs no plotting dependency and every output is a deterministic text file:
two runs over the same tracked files are byte-identical.
"""

from __future__ import annotations

from pathlib import Path

from chipsim.paper.claims import ClaimsManifest
from chipsim.paper.ledgers import EvidenceBarRow

#: File names the manuscript ``\\input``s, relative to the paper directory.
ADJUDICATION_TABLE = Path("tables/adjudication_outcome.tex")
EVIDENCE_BAR_TABLE = Path("tables/evidence_bars.tex")
ADJUDICATION_FIGURE = Path("figures/fig_adjudication_outcome.tex")
EVIDENCE_BAR_FIGURE = Path("figures/fig_evidence_bars.tex")


def adjudication_table(manifest: ClaimsManifest) -> str:
    """The P-gp adjudication outcome by verdict, every cell a manifest value."""
    raise NotImplementedError("U-006")


def evidence_bar_table(rows: tuple[EvidenceBarRow, ...]) -> str:
    """One line per roster row naming its bar; the wrong-source rows marked as defects; captioned
    as drafted and unratified per row."""
    raise NotImplementedError("U-006")


def adjudication_figure(manifest: ClaimsManifest) -> str:
    """pgfplots source of the adjudication outcome."""
    raise NotImplementedError("U-006")


def evidence_bar_figure(rows: tuple[EvidenceBarRow, ...]) -> str:
    """pgfplots source of the evidence-bar distribution over the roster."""
    raise NotImplementedError("U-006")


def generate(project_root: Path, paper_dir: Path) -> list[Path]:
    """Write the claims macros, both tables and both figures; return the written paths."""
    raise NotImplementedError("U-006")
