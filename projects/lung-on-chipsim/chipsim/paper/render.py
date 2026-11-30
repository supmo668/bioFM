"""Subject-named TeX macros from the claims manifest (U-002).

Each claim becomes one macro that expands to the value AND its subject noun, so a count can only
be typeset beside what it counts. The bare value has its own ``...Value`` macro for tables; prose
uses the subject-carrying form, which the number check accepts as a manifest reference.
"""

from __future__ import annotations

from pathlib import Path

from chipsim.paper.claims import Claim, ClaimsManifest


def macro_name(key: str) -> str:
    """TeX-safe macro name for a manifest key (letters only, ``\\claim`` prefix)."""
    raise NotImplementedError("U-002")


def format_count(claim: Claim) -> str:
    """``"<value with thousands separator> <subject>"``, the text the macro expands to."""
    raise NotImplementedError("U-002")


def render_macros(manifest: ClaimsManifest) -> str:
    """One ``\\newcommand`` per claim (subject form and ``...Value`` form), deterministic."""
    raise NotImplementedError("U-002")


def write_macros(manifest: ClaimsManifest, path: Path) -> Path:
    """Write :func:`render_macros` to ``path`` (the generated ``sections/generated_claims.tex``)."""
    raise NotImplementedError("U-002")
