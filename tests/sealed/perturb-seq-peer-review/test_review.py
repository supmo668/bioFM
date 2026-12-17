"""R1 review report: `check.py review` against T1.1-T1.3 and the `review_report.yaml` schema.

Spec: AND.md Data & state (`review_report.yaml`, `change_list.yaml`), Per-requirement spec R1 (T1.1-T1.3),
Invariants ("every not_changed blocking finding has an accepted_row that exists in approvals.md, or a valid
stopped"); PLAN 1.5 Test first. Phase 1 holds open findings, so an `open` blocking finding passes here
(T2.1 binds only at the end of phase 3).
"""

from __future__ import annotations

import pytest

from prs_helpers import (
    SECTIONS,
    Date,
    assert_fails,
    assert_passes,
    finding,
    valid_review,
)

pytestmark = pytest.mark.v2r_category("peer-review-review")


def run(repo, data):
    repo.write_yaml("review_report.yaml", data)
    return repo.check("review")


def get(data, fid):
    return next(f for f in data["findings"] if f["id"] == fid)


# ------------------------------------------------------------------ positive controls
def test_t1_valid_report_passes(repo):
    """T1.1-T1.3: five sections each with a finding, valid fields, the out_of_scope finding with a ticket."""
    assert_passes(run(repo, valid_review()))


def test_t1_several_findings_per_section_pass(repo):
    """T1.1: at least one finding per section; more is fine."""
    data = valid_review()
    data["findings"].append(finding("F06", "statistics", "minor"))
    data["findings"].append(finding("F107", "statistics", "major"))   # F + two or more digits
    assert_passes(run(repo, data))


def test_r2_not_changed_with_reason_passes(repo):
    """Data & state: a minor `not_changed` finding with a reason passes (no accepted_row needed below blocking)."""
    data = valid_review()
    get(data, "F03").update(status="not_changed", reason="locked generator output")
    assert_passes(run(repo, data))


def test_r2_not_changed_blocking_with_existing_row_passes(repo):
    """Invariant: a blocking `not_changed` finding with an `accepted_row` that exists (row 12) passes."""
    data = valid_review()
    get(data, "F01").update(status="not_changed", reason="locked generator output", accepted_row=12)
    assert_passes(run(repo, data))


def test_t0_1_not_changed_blocking_stopped_passes(repo):
    """T0.1 / Data & state: a valid `stopped` (K2, 14 days) stands in for the blocking finding's accepted_row."""
    data = valid_review()
    get(data, "F01").update(status="not_changed", reason="locked generator output",
                            stopped={"since": Date("2026-11-15"), "card": "K2", "raised": Date("2026-11-01")})
    assert_passes(run(repo, data))


# ------------------------------------------------------------------ T1.1: sections
@pytest.mark.parametrize("section", SECTIONS)
def test_t1_1_missing_listed_section_fails(repo, section):
    """T1.1: all five sections are listed; one missing from `sections` fails."""
    data = valid_review()
    data["sections"] = [s for s in SECTIONS if s != section]
    assert_fails(run(repo, data))


@pytest.mark.parametrize("section", SECTIONS)
def test_t1_1_section_without_finding_fails(repo, section):
    """T1.1: a listed section with no finding and no `none_found: true` fails."""
    data = valid_review()
    data["findings"] = [f for f in data["findings"] if f["section"] != section]
    assert_fails(run(repo, data))


def test_t1_1_unknown_section_fails(repo):
    """T1.1 / Data & state: a finding's section is one of the five."""
    data = valid_review()
    get(data, "F04")["section"] = "novelty"
    data["findings"].append(finding("F09", "references"))
    assert_fails(run(repo, data))


def test_t1_1_no_findings_at_all_fails(repo):
    """T1.1: an empty report (no findings, no none_found) fails."""
    data = valid_review()
    data["findings"] = []
    assert_fails(run(repo, data))


# ------------------------------------------------------------------ T1.2: finding fields
@pytest.mark.parametrize("severity", ["critical", "Blocking", "", "high"])
def test_t1_2_bad_severity_fails(repo, severity):
    """T1.2: severity is one of blocking | major | minor."""
    data = valid_review()
    get(data, "F02")["severity"] = severity
    assert_fails(run(repo, data))


@pytest.mark.parametrize("field", ["location", "severity", "proposed_fix"])
def test_t1_2_missing_field_fails(repo, field):
    """T1.2: each finding has a location, a severity and a proposed_fix."""
    data = valid_review()
    del get(data, "F02")[field]
    assert_fails(run(repo, data))


@pytest.mark.parametrize("field", ["location", "proposed_fix"])
def test_t1_2_empty_field_fails(repo, field):
    """T1.2 / Data & state: location is non-empty; an empty proposed_fix is no fix."""
    data = valid_review()
    get(data, "F03")[field] = ""
    assert_fails(run(repo, data))


@pytest.mark.parametrize("bad_id", ["F1", "G01", "01", "F0a"])
def test_schema_bad_finding_id_fails(repo, bad_id):
    """Data & state: a finding id is F followed by two or more digits."""
    data = valid_review()
    get(data, "F04")["id"] = bad_id
    assert_fails(run(repo, data))


def test_schema_duplicate_finding_id_fails(repo):
    """Data & state: finding ids are unique."""
    data = valid_review()
    get(data, "F04")["id"] = "F03"
    assert_fails(run(repo, data))


@pytest.mark.parametrize("status", ["closed", "done", ""])
def test_schema_bad_status_fails(repo, status):
    """Data & state: status is open | fixed | not_changed | out_of_scope."""
    data = valid_review()
    get(data, "F02")["status"] = status
    assert_fails(run(repo, data))


def test_schema_fixed_without_change_ids_fails(repo):
    """Data & state: `change_ids` is required and non-empty when status = fixed."""
    data = valid_review()
    get(data, "F02").update(status="fixed", change_ids=[])
    assert_fails(run(repo, data))


def test_schema_not_changed_without_reason_fails(repo):
    """Data & state: `reason` is required when status = not_changed."""
    data = valid_review()
    get(data, "F03")["status"] = "not_changed"
    assert_fails(run(repo, data))


def test_schema_not_changed_blocking_without_accepted_row_fails(repo):
    """Data & state: a blocking not_changed finding needs an accepted_row (or a valid stopped)."""
    data = valid_review()
    get(data, "F01").update(status="not_changed", reason="locked generator output")
    assert_fails(run(repo, data))


def test_schema_not_changed_blocking_with_absent_row_fails(repo):
    """Invariant: the accepted_row exists in approvals.md; row 99 does not."""
    data = valid_review()
    get(data, "F01").update(status="not_changed", reason="locked generator output", accepted_row=99)
    assert_fails(run(repo, data))


def test_t0_1_not_changed_blocking_stopped_13_days_fails(repo):
    """T0.1: a `stopped` 13 days after `raised` does not stand in for the accepted_row."""
    data = valid_review()
    get(data, "F01").update(status="not_changed", reason="locked generator output",
                            stopped={"since": Date("2026-11-14"), "card": "K2", "raised": Date("2026-11-01")})
    assert_fails(run(repo, data))


def test_schema_manuscript_block_required(repo):
    """Data & state: the report names its manuscript (version, tag, doi)."""
    data = valid_review()
    del data["manuscript"]
    assert_fails(run(repo, data))


# ------------------------------------------------------------------ T1.3: out_of_scope
def test_t1_3_out_of_scope_without_ticket_fails(repo):
    """T1.3: an out_of_scope finding has a ticket."""
    data = valid_review()
    del get(data, "F05")["ticket"]
    assert_fails(run(repo, data))


def test_t1_3_out_of_scope_empty_ticket_fails(repo):
    """T1.3: an empty ticket is no ticket."""
    data = valid_review()
    get(data, "F05")["ticket"] = ""
    assert_fails(run(repo, data))


def _resolved_review() -> dict:
    """valid_review() with no blocking or major finding left `open` (T2.1 / CR6), so a change list beside it is
    judged on T1.3 alone: F01 not_changed with its accepted_row, F02 fixed by CH01, F05 out_of_scope with a ticket."""
    data = valid_review()
    get(data, "F01").update(status="not_changed", reason="locked generator output", accepted_row=12)
    get(data, "F02").update(status="fixed", change_ids=["CH01"])
    return data


def _change(repo, cid: str, finding_id: str, rel: str) -> dict:
    """A real post-tag commit touching only the manuscript file ``rel``, as change ``cid`` for ``finding_id``.
    ``files`` names the file in its project-relative form (as T2.3 writes the manuscript source) and its
    repo-relative form; AND.md does not fix the base of a `files` path."""
    repo.write_project(rel, f"% revised wording for {cid}\n")
    sha = repo.commit(f"fix: {cid} for {finding_id}")
    return {
        "id": cid,
        "finding": finding_id,
        "location": "sec. 4.2, para 3",
        "files": [rel, f"projects/perturb-seq-eval/{rel}"],
        "commit": sha,
        "before": "old wording",
        "after": "new wording",
    }


def test_t1_3_change_pointing_at_fixed_finding_passes(repo):
    """T1.3 positive control: a change tied to a `fixed` finding (with that change id) passes `all`.

    The commit touches only the manuscript file; the deliverables are written after it, so the case is not
    coupled to T2.3's handling of `paper/peer_review/` (tested in test_changes.py)."""
    changes = [_change(repo, "CH01", "F02", "paper/paper.tex")]
    repo.write_yaml("review_report.yaml", _resolved_review())
    repo.write_yaml("change_list.yaml", {"base": "v0.6.3", "changes": changes})
    assert_passes(repo.check("all"))


def test_t1_3_change_pointing_at_out_of_scope_finding_fails(repo):
    """T1.3: C9 fails if a change points at an out_of_scope finding (the rest of the pair is valid)."""
    changes = [_change(repo, "CH01", "F02", "paper/paper.tex"),
               _change(repo, "CH02", "F05", "paper/references.bib")]
    repo.write_yaml("review_report.yaml", _resolved_review())
    repo.write_yaml("change_list.yaml", {"base": "v0.6.3", "changes": changes})
    assert_fails(repo.check("all"))
