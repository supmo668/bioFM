"""U-001 (R1): claims manifest derived from tracked files; number check over the results sections.

Spec: A&D §3 (manifest, key set, derivation honesty), §4.1 (number check), §1 (CLI `claims`);
PLAN step 1. Expected values are read from the tracked files by ``conftest.facts``.
"""

from __future__ import annotations

import hashlib
import json

import pytest
from conftest import MODULE, PAPER, SNAPSHOT_SIDECAR, bare_macro, write

from chipsim.paper import cli
from chipsim.paper.checks import RESULTS_SECTIONS, check_numbers
from chipsim.paper.claims import CLAIM_KEYS, Claim, ClaimsManifest, build_manifest
from chipsim.paper.render import macro_name

pytestmark = pytest.mark.v2r_category("paper/numbers")


@pytest.fixture(scope="module")
def manifest() -> ClaimsManifest:
    return build_manifest(MODULE)


def _snapshot_parquet_matches() -> bool:
    parquet = SNAPSHOT_SIDECAR.parent / "drugbank_compounds.parquet"
    if not parquet.exists():
        return False
    want = SNAPSHOT_SIDECAR.read_text().split()[0]
    return hashlib.sha256(parquet.read_bytes()).hexdigest() == want


# --- R1 manifest: key set ---------------------------------------------------------------------


def test_r1_manifest_holds_exactly_the_closed_key_set_in_order(manifest):
    assert tuple(c.key for c in manifest.claims) == CLAIM_KEYS


def test_r1_every_claim_has_a_subject_and_a_source(manifest):
    for c in manifest.claims:
        assert isinstance(c.value, int), c.key
        assert c.subject.strip(), c.key
        assert c.source.strip(), c.key


def test_r1_get_unknown_key_raises_keyerror_naming_it(manifest):
    with pytest.raises(KeyError, match="no_such_claim"):
        manifest.get("no_such_claim")


# --- R1 manifest: values derived from the tracked files --------------------------------------


def test_r1_roster_compounds_equals_roster_config_entries(manifest, facts):
    assert manifest.get("roster_compounds").value == len(facts.roster_names)


def test_r1_roster_searched_equals_adjudication_rows_with_a_verdict(manifest, facts):
    with_verdict = [r for r in facts.adjudication_rows if r["adjudicated_label"].strip()]
    assert manifest.get("roster_searched").value == len(with_verdict)


@pytest.mark.parametrize("label", ["yes", "no", "unknown"])
def test_r1_pgp_counts_equal_adjudication_csv_labels(manifest, facts, label):
    assert manifest.get(f"pgp_{label}").value == facts.combined[label]


def test_r1_pgp_counts_partition_the_searched_roster(manifest):
    total = sum(manifest.get(k).value for k in ("pgp_yes", "pgp_no", "pgp_unknown"))
    assert total == manifest.get("roster_searched").value


@pytest.mark.parametrize("key", ["roster_compounds", "pgp_yes", "pgp_no", "pgp_unknown"])
def test_r1_config_derived_claims_are_ratified(manifest, key):
    assert manifest.get(key).ratified is True


def test_r1_measured_target_site_equals_the_ruled_count(manifest, facts):
    assert manifest.get("roster_measured_target_site").value == facts.ruled_measured_count


def test_r1_wrong_source_defects_equal_the_ruled_disposition(manifest, facts):
    assert manifest.get("roster_wrong_source_defects").value == len(facts.wrong_source_compounds)


@pytest.mark.parametrize("key", ["simulation_runs", "fit_runs", "evaluation_runs"])
def test_r1_run_counts_are_zero_at_build_time(manifest, key):
    # A&D §4.5: all three zero at build time.
    assert manifest.get(key).value == 0


def test_r1_snapshot_values_equal_the_pinned_published_values(manifest, facts):
    assert manifest.get("snapshot_rows").value == facts.pinned_rows
    assert manifest.get("snapshot_distinct_identities").value == facts.pinned_distinct


def test_r1_snapshot_derivation_is_honest_about_the_untracked_parquet(manifest):
    expected = "derived" if _snapshot_parquet_matches() else "pinned"
    for key in ("snapshot_rows", "snapshot_distinct_identities"):
        claim = manifest.get(key)
        assert claim.derivation == expected, key
        if expected == "pinned":
            # A pinned claim names both the pinning test and the sidecar digest.
            assert "drugbank_compounds.sha256" in claim.source, key
            assert "test_published_snapshot_claims" in claim.source, key


def test_r1_non_snapshot_claims_are_derived(manifest):
    for c in manifest.claims:
        if not c.key.startswith("snapshot_"):
            assert c.derivation == "derived", c.key


# --- R1 manifest: JSON ------------------------------------------------------------------------


def test_r1_json_round_trips(manifest):
    assert ClaimsManifest.from_json(manifest.to_json()) == manifest


def test_r1_json_is_deterministic_with_trailing_newline(manifest):
    a, b = manifest.to_json(), build_manifest(MODULE).to_json()
    assert a == b
    assert a.endswith("\n")
    json.loads(a)


def test_r1_from_json_refuses_an_unknown_key(manifest):
    data = json.loads(manifest.to_json())
    text = json.dumps(data)
    tampered = text.replace('"roster_compounds"', '"roster_invented"', 1)
    assert tampered != text
    with pytest.raises((ValueError, KeyError)):
        ClaimsManifest.from_json(tampered)


def test_r1_from_json_refuses_a_missing_field(manifest):
    text = manifest.to_json()
    tampered = text.replace('"subject"', '"subjekt"')
    assert tampered != text
    with pytest.raises((ValueError, KeyError, TypeError)):
        ClaimsManifest.from_json(tampered)


# --- R1 number check --------------------------------------------------------------------------


def _paper(tmp_path, results: str, audit: str = "\\section{Audit}\n"):
    assert set(RESULTS_SECTIONS) == {"sections/results.tex", "sections/audit.tex"}
    write(tmp_path / "sections" / "results.tex", results)
    write(tmp_path / "sections" / "audit.tex", audit)
    return tmp_path


def _m(manifest, key):
    return bare_macro(macro_name(key))


def test_r1_results_using_only_claim_macros_pass(tmp_path, manifest):
    text = (
        "\\section{Results}\n"
        f"Of {_m(manifest, 'roster_searched')}, {_m(manifest, 'pgp_yes')} and "
        f"{_m(manifest, 'pgp_no')}; the rest, {_m(manifest, 'pgp_unknown')}.\n"
    )
    assert check_numbers(_paper(tmp_path, text), manifest) == []


def test_r1_unmanifested_numeral_fails_naming_file_and_line(tmp_path, manifest):
    text = "\\section{Results}\nA first line.\nWe found 9137 compounds here.\n"
    findings = check_numbers(_paper(tmp_path, text), manifest)
    assert findings, "a bare numeral in a results section must be a finding"
    hit = [f for f in findings if f.path.endswith("sections/results.tex")]
    assert hit and any(f.line == 3 for f in hit)


def test_r1_unmanifested_numeral_in_audit_section_fails(tmp_path, manifest):
    text = "\\section{Audit}\nThe audit kept 8231 rows.\n"
    findings = check_numbers(_paper(tmp_path, "\\section{Results}\n", text), manifest)
    assert any(f.path.endswith("sections/audit.tex") and f.line == 2 for f in findings)


def test_r1_exempt_numerals_are_not_findings(tmp_path, manifest):
    # Exempt by rule: numbering references, citation keys, a year inside \cite, TeX lengths.
    text = (
        "\\section{Results}\n"
        "See Table~\\ref{tab:outcome2} and \\cite{doe2019}.\n"
        "\\vspace{4pt}\n"
        f"{_m(manifest, 'pgp_yes')}.\n"
    )
    assert check_numbers(_paper(tmp_path, text), manifest) == []


def test_r1_findings_name_the_number_check(tmp_path, manifest):
    findings = check_numbers(_paper(tmp_path, "\\section{Results}\nWe saw 7717.\n"), manifest)
    assert findings
    assert all(f.check and f.message for f in findings)


def test_r1_real_results_sections_pass_the_number_check(manifest):
    for rel in RESULTS_SECTIONS:
        assert (PAPER / rel).is_file(), rel
    assert check_numbers(PAPER, manifest) == []


# --- R1 CLI -----------------------------------------------------------------------------------


def test_r1_cli_claims_writes_the_manifest(tmp_path, manifest):
    code = cli.main(["claims", "--paper-dir", str(tmp_path)])
    assert code == 0
    out = tmp_path / "data" / "claims.json"
    assert out.is_file()
    assert ClaimsManifest.from_json(out.read_text()) == manifest


def test_r1_committed_manifest_matches_a_fresh_build(manifest):
    if _snapshot_parquet_matches():
        pytest.skip("local parquet present: the committed (pinned) manifest legitimately differs")
    committed = PAPER / "data" / "claims.json"
    assert committed.is_file()
    assert committed.read_text() == manifest.to_json()


def test_r1_cli_usage_error_exits_2():
    try:
        code = cli.main(["no-such-subcommand"])
    except SystemExit as exc:  # argparse's own exit is acceptable
        code = exc.code
    assert code == 2


def test_r1_claim_type_is_the_public_record():
    c = Claim(key="pgp_yes", value=1, subject="s", source="x", ratified=True)
    assert c.derivation == "derived"
