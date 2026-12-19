"""The report (R6, A&D §10, §A3).

Two things the renderer must refuse and one it must always say:

- a `synthetic=True` block reaching the page is the §A3 hazard at its last exit;
- a missing mandatory section is a `ReportError`, because "the limitations section was
  dropped" is the failure mode of every rushed write-up;
- the intestinal-source / lung-target gap is stated, and a null is rendered as a
  method-validation contribution rather than as an absence (R6 acceptance 1 and 2).
"""

from __future__ import annotations

import pytest

import cs_helpers as H
from chipsim_transport.corpus.scaffold import assign_scaffolds
from chipsim_transport.corpus.split import scaffold_split
from chipsim_transport.eval.harness import EvalHarness, SyntheticDataError
from chipsim_transport.eval.nullbar import NullBar
from chipsim_transport.features.base import ARM_FALLBACK, ARM_LBM, FeatureBlock
from chipsim_transport.report import LIMITATION_HEADING, REQUIRED_SECTIONS, render_report

SEEDS = (0, 1, 2, 3, 4)
BAR = NullBar(
    sd_multiple=2.0,
    registered_sha256="0" * 64,
    metrics={"rmse": "lower_is_better", "auc": "higher_is_better"},
)


def representative_split(records):
    """A&D §2 AM-6: `score` derives a split per eval seed and takes none; `render_report`
    keeps its single `split`, which the caller feeds the representative
    `scaffold_split(records, seed=seeds[0])` at the §2 default fractions."""
    return scaffold_split(records, seed=SEEDS[0])


def rendered(*, lbm_unavailable: bool = True, synthetic: bool = False):
    records = assign_scaffolds(H.permeability_records())
    split = representative_split(records)
    blocks = {ARM_FALLBACK: H.block_for(records, arm=ARM_FALLBACK, noise=0.05, seed=1)}
    if lbm_unavailable:
        blocks[ARM_LBM] = FeatureBlock.unavailable(ARM_LBM, "molab sandbox terminated (HTTP 410)")
    else:
        blocks[ARM_LBM] = H.block_for(records, arm=ARM_LBM, noise=0.02, seed=2)
    result = EvalHarness(BAR).score(blocks, records, seeds=SEEDS)
    if synthetic:
        blocks[ARM_FALLBACK] = H.block_for(records, arm=ARM_FALLBACK, synthetic=True)
    return render_report(result, blocks=blocks, corpus_size=len(records), split=split), blocks


def test_r6_every_required_section_is_present() -> None:
    text, _ = rendered()
    for section in REQUIRED_SECTIONS:
        assert section in text, f"missing {section!r}"


def test_r6_the_limitations_section_is_mandatory_and_present() -> None:
    text, _ = rendered()
    assert LIMITATION_HEADING in REQUIRED_SECTIONS
    assert LIMITATION_HEADING in text


def test_r6_the_intestinal_to_lung_gap_is_stated_under_limitations() -> None:
    """R6 acceptance 1. The corpus is intestinal Caco-2; the programme's target is lung.
    A reader who stops at the headline must still meet that gap."""
    text, _ = rendered()
    limitations = text.split(LIMITATION_HEADING, 1)[1].lower()
    assert "lung" in limitations
    assert "intestin" in limitations or "caco" in limitations


def test_r6_an_unavailable_arm_is_reported_as_unavailable() -> None:
    """The normal state of this branch (M-4). The page must say the LBM arm did not run —
    silence would read as "it ran and added nothing"."""
    text, _ = rendered(lbm_unavailable=True)
    assert "410" in text or "terminated" in text.lower()
    assert ARM_LBM in text or "lbm" in text.lower()


def test_a3_a_synthetic_block_is_refused_by_the_renderer() -> None:
    """The last exit §A3 closes: scoring refused it, so the page must too."""
    with pytest.raises(SyntheticDataError):
        rendered(synthetic=True)


def test_r6_the_report_is_text_a_person_can_read() -> None:
    text, _ = rendered()
    assert isinstance(text, str)
    assert len(text.splitlines()) > 5
    assert text.lstrip().startswith("#"), "the report is markdown with a heading"


def test_r6_the_corpus_size_and_split_sizes_are_stated() -> None:
    """Evidence a reviewer can check: how many molecules, and how they were divided."""
    records = assign_scaffolds(H.permeability_records())
    split = representative_split(records)
    blocks = {
        ARM_FALLBACK: H.block_for(records, arm=ARM_FALLBACK, noise=0.05, seed=1),
        ARM_LBM: FeatureBlock.unavailable(ARM_LBM, "no runner"),
    }
    result = EvalHarness(BAR).score(blocks, records, seeds=SEEDS)
    text = render_report(result, blocks=blocks, corpus_size=len(records), split=split)
    assert str(len(records)) in text
    assert str(len(split.held_out)) in text
