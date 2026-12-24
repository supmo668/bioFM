"""U-002 (R5): subject-named TeX macros.

Spec: A&D §5 Render (R5): each claim -> ``\\claim<Key>`` expanding to "value subject" with a
thousands separator, and ``\\claim<Key>Value`` for table cells only; prose using ``...Value``
outside a table is a number-check finding. Snapshot counts read as distinct canonical identities
and as rows, never bare. "A count of one takes its subject's singular ("1 compound ...", never
"1 compounds ...")." PLAN step 2.
"""

from __future__ import annotations

import re

import pytest
from conftest import MODULE, PAPER, bare_macro, integers_in, write

from chipsim.paper.checks import check_numbers
from chipsim.paper.claims import CLAIM_KEYS, Claim, ClaimsManifest, build_manifest
from chipsim.paper.render import format_count, macro_name, render_macros, write_macros

pytestmark = pytest.mark.v2r_category("paper/subjects")


@pytest.fixture(scope="module")
def manifest() -> ClaimsManifest:
    return build_manifest(MODULE)


def _digits(text: str) -> str:
    return re.sub(r"\D", "", text)


# The counted nouns of the A&D §3 manifest table, plural -> singular.
COUNTED_NOUNS = {"compounds": "compound", "rows": "row", "identities": "identity", "runs": "run"}

# Every key of the A&D §3 manifest table, written out so a key dropped from the code is not skipped.
TABLE_KEYS = (
    "roster_compounds",
    "roster_searched",
    "pgp_yes",
    "pgp_no",
    "pgp_unknown",
    "roster_measured_target_site",
    "roster_wrong_source_defects",
    "snapshot_distinct_identities",
    "snapshot_rows",
    "simulation_runs",
    "fit_runs",
    "evaluation_runs",
)


def _singular_subjects(subject: str) -> set[str]:
    """The subject with its counted noun (the first one in it) in the singular (A&D §5).

    A&D §5 fixes the counted noun only. "rows retained as ... defects" may also bring its
    complement into agreement ("row retained as a ... defect"); either wording is accepted.
    """
    m = re.search(r"\b(?:" + "|".join(COUNTED_NOUNS) + r")\b", subject)
    assert m, f"no counted noun of the A&D §3 table in {subject!r}"
    one = subject[: m.start()] + COUNTED_NOUNS[m.group()] + subject[m.end() :]
    return {one, re.sub(r"\bas (?:a )?(.*)\bdefects\b", r"as a \1defect", one)}


def _names_its_subject(claim: Claim, text: str) -> bool:
    """R5 / A&D §5: ``text`` reads "value subject"; a count of one takes the singular only."""
    number, _, subject = text.partition(" ")
    allowed = _singular_subjects(claim.subject) if claim.value == 1 else {claim.subject}
    return _digits(number) == str(claim.value) and subject in allowed


def _with_value(claim: Claim, value: int) -> Claim:
    return Claim(
        key=claim.key,
        value=value,
        subject=claim.subject,
        source=claim.source,
        ratified=claim.ratified,
    )


# --- macro names ------------------------------------------------------------------------------


def test_r5_macro_names_are_claim_prefixed_letters_only():
    for key in CLAIM_KEYS:
        name = macro_name(key).lstrip("\\")
        assert name.startswith("claim"), key
        assert re.fullmatch(r"[A-Za-z]+", name), key


def test_r5_macro_names_are_distinct_and_value_forms_do_not_collide():
    names = [macro_name(k).lstrip("\\") for k in CLAIM_KEYS]
    assert len(set(names)) == len(names)
    assert not set(names) & {n + "Value" for n in names}


# --- format_count -----------------------------------------------------------------------------


def test_r5_every_count_renders_value_then_subject(manifest):
    for c in manifest.claims:
        assert _names_its_subject(c, format_count(c)), c.key


@pytest.mark.parametrize("key", TABLE_KEYS)
def test_r5_a_count_of_one_takes_its_subjects_singular(manifest, key):
    """Every subject, not only the ones whose tracked count happens to be one today."""
    one = _with_value(manifest.get(key), 1)
    assert _names_its_subject(one, format_count(one)), key


@pytest.mark.parametrize("value", [0, 2, 11, 21, 1001])
def test_r5_a_count_other_than_one_keeps_its_subject_verbatim(manifest, value):
    for key in TABLE_KEYS:
        c = _with_value(manifest.get(key), value)
        assert _names_its_subject(c, format_count(c)), key


def test_r5_the_suite_refuses_the_plural_for_a_count_of_one():
    """The check itself, on fixed text: "1 compounds ..." fails, "1 compound ..." passes."""
    one = Claim(key="pgp_no", value=1, subject="compounds searched", source="s", ratified=True)
    assert _names_its_subject(one, "1 compound searched")
    assert not _names_its_subject(one, "1 compounds searched")
    assert not _names_its_subject(one, "1 row searched")
    assert not _names_its_subject(one, "2 compound searched")
    assert not _names_its_subject(one, "1")


@pytest.mark.parametrize("value", [0, 2, 11])
def test_r5_the_suite_refuses_the_singular_for_any_other_count(value):
    c = Claim(key="pgp_no", value=value, subject="compounds searched", source="s", ratified=True)
    assert _names_its_subject(c, f"{value} compounds searched")
    assert not _names_its_subject(c, f"{value} compound searched")


def test_r5_thousands_separator_is_used_for_large_counts(manifest):
    big = [c for c in manifest.claims if c.value >= 1000]
    assert big, "the snapshot counts are above one thousand"
    for c in big:
        number = format_count(c)[: -len(c.subject) - 1]
        assert number != str(c.value), f"{c.key}: no thousands separator"
        assert integers_in(number) == [c.value], c.key


def test_r5_snapshot_identities_render_as_distinct_canonical_identities(manifest):
    c = manifest.get("snapshot_distinct_identities")
    assert "distinct canonical identities" in c.subject
    assert "distinct canonical identities" in format_count(c)


def test_r5_snapshot_rows_render_as_rows_not_compounds(manifest):
    c = manifest.get("snapshot_rows")
    assert re.search(r"\brows\b", c.subject)
    assert "compound" not in c.subject
    assert "identit" not in c.subject


def test_r5_snapshot_subjects_differ(manifest):
    assert (
        manifest.get("snapshot_rows").subject
        != manifest.get("snapshot_distinct_identities").subject
    )


@pytest.mark.parametrize(
    ("key", "noun"),
    [
        ("simulation_runs", "simulation runs"),
        ("fit_runs", "fit runs"),
        ("evaluation_runs", "evaluation runs"),
        ("roster_compounds", "compounds"),
        ("roster_searched", "compounds"),
    ],
)
def test_r5_subject_nouns_follow_the_manifest_table(manifest, key, noun):
    assert noun in manifest.get(key).subject


@pytest.mark.parametrize("key", ["pgp_yes", "pgp_no", "pgp_unknown"])
def test_r5_pgp_subjects_name_the_verdict(manifest, key):
    subject = manifest.get(key).subject
    assert "P-gp" in subject or "P-glycoprotein" in subject
    assert "compound" in subject


def test_r5_pgp_subjects_are_pairwise_distinct(manifest):
    subjects = {manifest.get(k).subject for k in ("pgp_yes", "pgp_no", "pgp_unknown")}
    assert len(subjects) == 3


def test_r5_format_count_uses_the_claims_subject_not_a_lookup():
    c = Claim(key="fit_runs", value=12345, subject="sealed probe things", source="s", ratified=True)
    out = format_count(c)
    assert out.endswith(" sealed probe things")
    assert integers_in(out) == [12345]


# --- render_macros / write_macros -------------------------------------------------------------


def test_r5_render_defines_subject_and_value_forms_for_every_claim(manifest):
    tex = render_macros(manifest)
    for c in manifest.claims:
        m = bare_macro(macro_name(c.key))
        assert re.search(
            r"\\(?:new|provide)command\*?\{?" + re.escape(m) + r"\}?(?![A-Za-z])", tex
        ), c.key
        assert re.search(
            r"\\(?:new|provide)command\*?\{?" + re.escape(m + "Value") + r"\}?", tex
        ), c.key


def test_r5_subject_form_expands_to_the_formatted_count(manifest):
    tex = render_macros(manifest)
    for c in manifest.claims:
        m = bare_macro(macro_name(c.key))
        line = next(ln for ln in tex.splitlines() if re.search(re.escape(m) + r"(?![A-Za-z])", ln))
        assert format_count(c) in line, c.key


def test_r5_value_form_carries_no_subject(manifest):
    tex = render_macros(manifest)
    for c in manifest.claims:
        m = bare_macro(macro_name(c.key)) + "Value"
        line = next(ln for ln in tex.splitlines() if m in ln)
        assert not [s for s in {c.subject} | _singular_subjects(c.subject) if s in line], c.key
        assert c.value in integers_in(line), c.key


def test_r5_render_is_deterministic_with_unix_line_ends(manifest):
    a = render_macros(manifest)
    assert a == render_macros(build_manifest(MODULE))
    assert "\r" not in a


def test_r5_write_macros_writes_render_output(tmp_path, manifest):
    path = tmp_path / "sections" / "generated_claims.tex"
    path.parent.mkdir(parents=True)
    out = write_macros(manifest, path)
    assert out == path
    assert path.read_text() == render_macros(manifest)


def test_r5_committed_generated_claims_match_render(manifest):
    committed = PAPER / "sections" / "generated_claims.tex"
    assert committed.is_file()
    assert committed.read_text() == render_macros(manifest)


# --- the same-sentence rule, enforced by the number check -------------------------------------


def test_r5_value_macro_in_prose_is_a_number_finding(tmp_path, manifest):
    m = bare_macro(macro_name("snapshot_rows")) + "Value"
    write(tmp_path / "sections" / "results.tex", f"\\section{{Results}}\nThe snapshot has {m}.\n")
    write(tmp_path / "sections" / "audit.tex", "\\section{Audit}\n")
    findings = check_numbers(tmp_path, manifest)
    assert any(f.path.endswith("sections/results.tex") and f.line == 2 for f in findings)


def test_r5_value_macro_inside_a_table_is_allowed(tmp_path, manifest):
    m = bare_macro(macro_name("pgp_yes")) + "Value"
    body = f"\\section{{Results}}\n\\begin{{tabular}}{{lr}}\nyes & {m} \\\\\n\\end{{tabular}}\n"
    write(tmp_path / "sections" / "results.tex", body)
    write(tmp_path / "sections" / "audit.tex", "\\section{Audit}\n")
    assert check_numbers(tmp_path, manifest) == []
