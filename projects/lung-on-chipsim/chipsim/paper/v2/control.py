"""U-205 (R2): the control set and the blinded control run that calibrates the search.

The search protocol is run on compounds, none on the roster, whose P-gp class a regulator has
stated and the author has ruled. Each control's search verdict is recorded before its class or
regulator quote is made available to the run, and the regulator document the class was taken from
is excluded from that control's search. A control counts as detected only when its search verdict
matches its class; "unknown" is not detected; the opposite verdict is a misclassification.

The report gives, for each class, one detection rate on the literature-only sources and one on
all sources, each with a 95% Wilson interval, compared with the minimum fixed in the analysis
plan (R1). A comparability table shows each control's publication count and approval year beside
the same figures for the roster. With fewer than 10 ratified controls in a class the report
states the count reached and the bound it supports; the section states that well-known controls
limit the blinding, and that a rate measured on well-studied controls is an upper limit for the
sparsely studied roster. Because fewer than 20 roster searches were logged (R4), the abstract
calls this a calibration of a reconstructed protocol.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Literal

from chipsim.paper.checks import Finding

#: A control's established P-gp class (R2).
ControlClass = Literal["substrate", "non-substrate"]

#: The sources a detection rate is measured over (R2).
SourceSet = Literal["literature-only", "all sources"]


@dataclass(frozen=True)
class Control:
    """One control compound: its class, the verbatim regulator quote and the source it came from."""

    compound: str
    control_class: ControlClass
    quote: str
    regulator_source: str
    ruled: bool


@dataclass(frozen=True)
class ControlVerdict:
    """The search verdict for one control, recorded blind to its class."""

    compound: str
    search_verdict: Literal["substrate", "non-substrate", "unknown"]
    excluded_source: str


@dataclass(frozen=True)
class DetectionRate:
    """A detection rate for one class on one source set, with its 95% Wilson interval."""

    control_class: ControlClass
    source_set: SourceSet
    detected: int
    total: int
    rate: float
    wilson_low: float
    wilson_high: float


def load_controls(project_root: Path) -> tuple[Control, ...]:
    """Load the ruled control set (R2); none may be on the 26-row roster."""
    raise NotImplementedError("U-205")


def run_control_protocol(
    controls: tuple[Control, ...], project_root: Path
) -> tuple[ControlVerdict, ...]:
    """Run the search protocol on each control blind to its class, excluding its defining document."""
    raise NotImplementedError("U-205")


def detection_rates(
    controls: tuple[Control, ...], verdicts: tuple[ControlVerdict, ...]
) -> tuple[DetectionRate, ...]:
    """The detection rate per class on literature-only and on all sources, each with its interval."""
    raise NotImplementedError("U-205")


def check_controls(paper_dir: Path, project_root: Path) -> list[Finding]:
    """Fail unless each control is sourced and ruled and off-roster, the run was blinded, the rates
    carry Wilson intervals and the plan comparison, and the reconstructed-protocol wording holds."""
    raise NotImplementedError("U-205")
