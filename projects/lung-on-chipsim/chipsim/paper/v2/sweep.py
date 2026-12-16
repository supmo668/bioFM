"""U-207 (R6): the simulator sensitivity sweep under a parameter file a person puts in place.

The sweep needs a parameter file the author copies into place; no agent creates it
(``configs/theta_priors.yaml`` / ``configs/assumptions.yaml`` must not exist in the tree). With
no parameter file the sweep command exits with an error and writes no result, and the paper keeps
the statement that no simulation was run. A parameter file in which an assumed range has no
stated width is refused, naming the parameter. Two runs under the ratified file are byte
identical. The result is a detectability map across the assumed ranges, showing where the two
groups differ by more than the detection threshold fixed in the analysis plan (R1); the figure's
caption or an adjacent table lists every assumed range with its width. The section's first
paragraph carries the words "assumed values" and "not a prediction".
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from chipsim.paper.checks import Finding

#: The parameter filenames a person copies into place; never created by an agent (A&D §4, R6).
PRIORS_FILENAME: str = "theta_priors.yaml"
ASSUMPTIONS_FILENAME: str = "assumptions.yaml"


@dataclass(frozen=True)
class AssumedRange:
    """One assumed efflux-term range: its parameter, bounds and stated width. Never a quote."""

    parameter: str
    low: float
    high: float
    width: float


def run_sweep(project_root: Path, params_path: Path, out_path: Path) -> Path:
    """Run the sweep under ``params_path``; error with no result if it is absent, or refuse and
    name the parameter if any assumed range has no stated width (R6). Deterministic across runs."""
    raise NotImplementedError("U-207")


def check_sweep_section(paper_dir: Path, has_result: bool) -> list[Finding]:
    """Fail unless the sweep section carries "assumed values" and "not a prediction" in its first
    paragraph and lists every assumed range with its width; when there is no result, fail unless
    the paper keeps the statement that no simulation was run (R6)."""
    raise NotImplementedError("U-207")
