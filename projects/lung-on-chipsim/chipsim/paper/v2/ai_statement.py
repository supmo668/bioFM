"""U-208 (R7): the one plain statement of AI assistance, and the paper check that enforces it.

The paper carries exactly one section headed "Use of AI tools", at most 150 words. It says what
the tools were used for and that the author made every scientific decision and verdict, reviewed
all content and is responsible for it. A term from the AI term list fixed in the analysis plan
(R1) in the title, the abstract, a section heading, or any sentence outside that statement is a
finding; the project's own software or command names in the methods or availability section pass.
No result, table or figure measures the AI workflow or the paper's automated checks, and no
sentence presents the way of working, its validators or the build checks as a contribution or a
finding. The title names the evidence finding only.
"""

from __future__ import annotations

from pathlib import Path

from chipsim.paper.checks import Finding

#: The required heading and word ceiling for the single AI-assistance statement (R7).
AI_STATEMENT_HEADING: str = "Use of AI tools"
MAX_WORDS: int = 150


def check_ai_statement(paper_dir: Path, ai_terms: tuple[str, ...]) -> list[Finding]:
    """Fail unless there is exactly one "Use of AI tools" section of at most 150 words that states
    the tools' use and the author's responsibility; fail naming any title/abstract/heading or any
    sentence outside it that holds a term from ``ai_terms``; the project's own software and command
    names pass; no result, table or figure measures the AI workflow and no sentence presents the
    way of working as a contribution or finding (R7)."""
    raise NotImplementedError("U-208")
