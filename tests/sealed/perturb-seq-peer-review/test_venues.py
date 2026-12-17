"""R3 venue shortlist: `check.py venues` against T3.1-T3.6, T3.4b and the No-answer rule T0.1.

Spec: AND.md Data & state (`venues.yaml`), Per-requirement spec R3 (T3.1-T3.6, T3.4b), All cards (T0.1),
Failure handling ("a venue with an unread proof link cannot be chosen"); PLAN 1.2 Test first.
Every negative test starts from the passing fixture (`valid_venues`) and changes one thing.
"""

from __future__ import annotations

import copy

import pytest

from prs_helpers import Date, assert_fails, assert_passes, sixth_venue, valid_venues

pytestmark = pytest.mark.v2r_category("peer-review-venues")

REQUIRED_FIELDS = [
    "slug", "name", "domains", "type", "fit", "fee", "prior_publication", "prior_publication_source",
    "preprint_policy", "anonymised_copy_with_public_version", "first_decision_time", "next_deadline",
    "indexing", "blind", "proof",
]


def run(repo, data):
    repo.write_yaml("venues.yaml", data)
    return repo.check("venues")


def by_slug(data, slug):
    return next(v for v in data["shortlist"] if v["slug"] == slug)


# ------------------------------------------------------------------ positive control
def test_t3_valid_shortlist_passes(repo):
    """T3.1-T3.6: five counting venues, a predatory venue and a forbidding venue excluded, tmlr chosen on row 12."""
    assert_passes(run(repo, valid_venues(repo)))


def test_t3_1_subdomain_of_a_listed_domain_counts(repo):
    """T3.1: a proof URL on a subdomain of one of the venue's domains counts (www.jmlr.org for jmlr.org)."""
    data = valid_venues(repo)
    assert by_slug(data, "tmlr")["proof"]["editorial_board"]["url"].startswith("https://www.jmlr.org/")
    assert_passes(run(repo, data))


def test_t3_1_second_domain_of_the_venue_counts(repo):
    """T3.1: TMLR lists jmlr.org and openreview.net; a proof page on openreview.net counts."""
    data = valid_venues(repo)
    by_slug(data, "tmlr")["proof"]["peer_review"]["url"] = "https://openreview.net/group?id=TMLR"
    assert_passes(run(repo, data))


# ------------------------------------------------------------------ T3.1: five counting venues
def test_t3_1_four_venues_fails(repo):
    """T3.1: four counting venues fail (at least five must count)."""
    data = valid_venues(repo)
    data["shortlist"] = [v for v in data["shortlist"] if v["slug"] != "sci-rep"]
    assert_fails(run(repo, data))


@pytest.mark.parametrize("proof", ["peer_review", "editorial_board"])
def test_t3_1_wrong_sha256_fails(repo, proof):
    """T3.1: a proof capture whose sha256 does not match its file does not count (5 -> 4 fails)."""
    data = valid_venues(repo)
    by_slug(data, "plos-one")["proof"][proof]["sha256"] = "0" * 64
    assert_fails(run(repo, data))


def test_t3_1_capture_file_changed_after_hashing_fails(repo):
    """T3.1: a capture file edited after its sha256 was recorded no longer matches."""
    data = valid_venues(repo)
    rel = by_slug(data, "sci-rep")["proof"]["editorial_board"]["file"]
    repo.capture(rel, "edited after capture\n")
    assert_fails(run(repo, data))


def test_t3_1_missing_capture_file_fails(repo):
    """T3.1: both proof captures must exist; a capture pointing at no file fails."""
    data = valid_venues(repo)
    by_slug(data, "ismb-eccb-2027")["proof"]["peer_review"]["file"] = "evidence/ismb-eccb-2027/missing.txt"
    assert_fails(run(repo, data))


def test_t3_1_missing_proof_capture_fails(repo):
    """T3.1: a venue with only one of its two proof captures does not count."""
    data = valid_venues(repo)
    del by_slug(data, "icml-2027")["proof"]["editorial_board"]
    assert_fails(run(repo, data))


@pytest.mark.parametrize("url", [
    "https://www.scimagojr.com/journalsearch.php?q=tmlr",     # an aggregator, not the venue
    "https://jmlr.org.example.com/tmlr/editorial-board.html",  # the domain as a prefix of a foreign host
    "https://notjmlr.org/tmlr/editorial-board.html",           # the domain as a suffix without a dot
])
def test_t3_1_foreign_host_fails(repo, url):
    """T3.1: each proof URL's host is one of the venue's domains or a subdomain of one; a foreign host fails."""
    data = valid_venues(repo)
    by_slug(data, "tmlr")["proof"]["editorial_board"]["url"] = url
    assert_fails(run(repo, data))


def test_t3_1_host_of_another_shortlisted_venue_fails(repo):
    """T3.1: a proof URL on another venue's host does not count for this one."""
    data = valid_venues(repo)
    by_slug(data, "plos-one")["proof"]["peer_review"]["url"] = "https://www.nature.com/srep/about/editors"
    assert_fails(run(repo, data))


def test_t3_1_non_https_url_fails(repo):
    """Data & state: every URL is https://; an http proof URL fails."""
    data = valid_venues(repo)
    by_slug(data, "sci-rep")["proof"]["peer_review"]["url"] = (
        "http://www.nature.com/srep/journal-policies/editorial-policies")
    assert_fails(run(repo, data))


@pytest.mark.parametrize("field", [f for f in REQUIRED_FIELDS if f not in ("slug", "name")])
def test_t3_1_missing_field_fails(repo, field):
    """T3.1: a venue counts only when every field is filled: a missing field leaves four (fails)."""
    data = valid_venues(repo)
    del by_slug(data, "plos-one")[field]
    assert_fails(run(repo, data))


@pytest.mark.parametrize("field", ["fit", "fee", "type", "preprint_policy", "indexing", "first_decision_time"])
def test_t3_1_empty_field_fails(repo, field):
    """T3.1: an empty string is not a filled field."""
    data = valid_venues(repo)
    by_slug(data, "plos-one")[field] = ""
    assert_fails(run(repo, data))


def test_t3_1_empty_domains_fails(repo):
    """T3.1: a venue with no domains cannot place its proof URLs on its own host."""
    data = valid_venues(repo)
    by_slug(data, "sci-rep")["domains"] = []
    assert_fails(run(repo, data))


def test_t3_1_bad_blind_value_fails(repo):
    """Data & state: blind is single | double | none."""
    data = valid_venues(repo)
    by_slug(data, "sci-rep")["blind"] = "triple"
    assert_fails(run(repo, data))


def test_t3_1_duplicate_venue_does_not_count_twice(repo):
    """T3.1: five counting venues means five venues; a duplicated slug with four distinct ones fails."""
    data = valid_venues(repo)
    data["shortlist"] = [v for v in data["shortlist"] if v["slug"] != "sci-rep"]
    data["shortlist"].append(copy.deepcopy(by_slug(data, "plos-one")))
    assert_fails(run(repo, data))


# ------------------------------------------------------------------ T3.2: predatory
def test_t3_2_excluded_predatory_venue_in_shortlist_fails(repo):
    """T3.2: a venue with a predatory signal is in `excluded` with its reason, never in `shortlist`."""
    data = valid_venues(repo)
    predatory = copy.deepcopy(sixth_venue(repo))
    predatory["name"] = "Journal of Computational Results"   # excluded with a predatory signal
    predatory["slug"] = "jcr"
    data["shortlist"].append(predatory)
    assert_fails(run(repo, data))


def test_t3_2_excluded_entry_without_reason_fails(repo):
    """T3.2: an exclusion carries its reason."""
    data = valid_venues(repo)
    data["excluded"][0]["reason"] = ""
    assert_fails(run(repo, data))


# ------------------------------------------------------------------ T3.3: recommended outlets
def test_t3_3_recommended_in_shortlist_passes(repo):
    """T3.3: a recommended outlet placed in the shortlist passes."""
    data = valid_venues(repo)
    data["recommended_by_author"] = ["PLOS ONE"]
    assert_passes(run(repo, data))


def test_t3_3_recommended_in_excluded_passes(repo):
    """T3.3: a recommended outlet placed in `excluded` passes."""
    data = valid_venues(repo)
    data["recommended_by_author"] = ["Bioinformatics Letters"]
    assert_passes(run(repo, data))


def test_t3_3_unplaced_recommended_outlet_fails(repo):
    """T3.3: a recommended outlet in neither the shortlist nor `excluded` fails."""
    data = valid_venues(repo)
    data["recommended_by_author"] = ["PLOS ONE", "Nature Methods"]
    assert_fails(run(repo, data))


# ------------------------------------------------------------------ T3.4 / T3.4b: chosen
def test_t3_4_chosen_absent_passes(repo):
    """Data & state: `chosen` may be absent (before K1 is answered)."""
    data = valid_venues(repo)
    del data["chosen"]
    assert_passes(run(repo, data))


def test_t3_4_chosen_unknown_slug_fails(repo):
    """T3.4: `chosen` names a shortlist slug."""
    data = valid_venues(repo)
    data["chosen"]["slug"] = "nature-methods"
    assert_fails(run(repo, data))


def test_t3_4_chosen_excluded_venue_fails(repo):
    """T3.4: an excluded venue cannot be chosen (its name is not a shortlist slug)."""
    data = valid_venues(repo)
    data["chosen"]["slug"] = "bioinformatics-letters"
    assert_fails(run(repo, data))


def test_t3_4_chosen_missing_approvals_row_fails(repo):
    """T3.4: `chosen` names an approvals row that exists; row 99 does not."""
    data = valid_venues(repo)
    data["chosen"]["approvals_row"] = 99
    assert_fails(run(repo, data))


def test_t3_4_chosen_without_approvals_row_fails(repo):
    """T3.4: `chosen` without an approvals row (and not stopped) fails."""
    data = valid_venues(repo)
    del data["chosen"]["approvals_row"]
    assert_fails(run(repo, data))


def test_t3_4_chosen_row_checked_against_approvals_log(repo):
    """T3.4: the row is read from the approvals log: the same venues file fails once row 12 is gone."""
    data = valid_venues(repo)
    assert_passes(run(repo, data))
    text = repo.approvals.read_text(encoding="utf-8")
    repo.approvals.write_text("\n".join(ln for ln in text.splitlines() if not ln.startswith("| 12 |")) + "\n",
                              encoding="utf-8")
    assert_fails(repo.check("venues"))


@pytest.mark.parametrize("field", ["next_deadline", "fee", "first_decision_time", "indexing"])
def test_t3_4b_chosen_with_not_read_field_fails(repo, field):
    """T3.4b: `chosen` fails if any field of that venue is `not read` (six venues, so five still count)."""
    data = valid_venues(repo)
    data["shortlist"].append(sixth_venue(repo))
    by_slug(data, "tmlr")[field] = "not read"
    assert_fails(run(repo, data))


def test_t3_4b_chosen_with_not_read_proof_fails(repo):
    """Failure handling: a venue with an unread proof link cannot be chosen."""
    data = valid_venues(repo)
    data["shortlist"].append(sixth_venue(repo))
    by_slug(data, "tmlr")["proof"]["editorial_board"] = "not read"
    assert_fails(run(repo, data))


# ------------------------------------------------------------------ T0.1: No-answer `stopped`
def stopped(raised: str, since: str, card: str = "K1") -> dict:
    return {"stopped": {"since": Date(since), "card": card, "raised": Date(raised)}}


def test_t0_1_chosen_stopped_14_days_passes(repo):
    """T0.1: `chosen: {stopped}` with `since` 14 days after `raised` passes in place of the answer."""
    data = valid_venues(repo)
    data["chosen"] = stopped("2026-11-01", "2026-11-15")
    assert_passes(run(repo, data))


def test_t0_1_chosen_stopped_more_than_14_days_passes(repo):
    """T0.1: `since` at least 14 days after `raised`: 20 days passes."""
    data = valid_venues(repo)
    data["chosen"] = stopped("2026-11-01", "2026-11-21")
    assert_passes(run(repo, data))


def test_t0_1_chosen_stopped_13_days_fails(repo):
    """T0.1: `since` 13 days after `raised` fails."""
    data = valid_venues(repo)
    data["chosen"] = stopped("2026-11-01", "2026-11-14")
    assert_fails(run(repo, data))


def test_t0_1_chosen_stopped_since_before_raised_fails(repo):
    """T0.1: `since` before `raised` fails."""
    data = valid_venues(repo)
    data["chosen"] = stopped("2026-11-15", "2026-11-01")
    assert_fails(run(repo, data))


@pytest.mark.parametrize("missing", ["card", "raised", "since"])
def test_t0_1_chosen_stopped_missing_key_fails(repo, missing):
    """T0.1: a `stopped` item passes only with `card`, `raised` and `since`."""
    data = valid_venues(repo)
    data["chosen"] = stopped("2026-11-01", "2026-11-15")
    del data["chosen"]["stopped"][missing]
    assert_fails(run(repo, data))


def test_t0_1_all_accepts_stopped_in_place_of_answer(repo):
    """T0.1: `check.py all` accepts a valid `stopped` in place of the answer."""
    data = valid_venues(repo)
    data["chosen"] = stopped("2026-11-01", "2026-11-15")
    repo.write_yaml("venues.yaml", data)
    assert_passes(repo.check("all"))


# ------------------------------------------------------------------ T3.5: double-blind
@pytest.mark.parametrize("value", ["forbids", "not read", "n/a"])
def test_t3_5_double_blind_without_allows_in_shortlist_fails(repo, value):
    """T3.5: a double-blind venue is in the shortlist only with `anonymised_copy_with_public_version: allows`."""
    data = valid_venues(repo)
    data["shortlist"].append(sixth_venue(repo))       # five others still count
    by_slug(data, "icml-2027")["anonymised_copy_with_public_version"] = value
    assert_fails(run(repo, data))


def test_t3_5_double_blind_excluded_with_reason_passes(repo):
    """T3.5: the forbidding double-blind venue moved to `excluded` with that reason passes."""
    data = valid_venues(repo)
    data["shortlist"] = [v for v in data["shortlist"] if v["slug"] != "icml-2027"]
    data["shortlist"].append(sixth_venue(repo))
    data["excluded"].append({"name": "ICML 2027",
                             "reason": "anonymised_copy_with_public_version: forbids"})
    assert_passes(run(repo, data))


# ------------------------------------------------------------------ T3.6: prior publication
@pytest.mark.parametrize("value", ["forbids", "not read"])
def test_t3_6_prior_publication_not_allows_in_shortlist_fails(repo, value):
    """T3.6: a venue is in the shortlist only with `prior_publication: allows`; forbids / not read fail there."""
    data = valid_venues(repo)
    data["shortlist"].append(sixth_venue(repo))       # five others still count
    by_slug(data, "sci-rep")["prior_publication"] = value
    assert_fails(run(repo, data))


def test_t3_6_prior_publication_without_source_fails(repo):
    """T3.6: `prior_publication: allows` needs a `prior_publication_source` URL."""
    data = valid_venues(repo)
    data["shortlist"].append(sixth_venue(repo))
    by_slug(data, "sci-rep")["prior_publication_source"] = ""
    assert_fails(run(repo, data))


def test_t3_6_prior_publication_source_not_a_url_fails(repo):
    """T3.6: the `prior_publication_source` is a URL (https)."""
    data = valid_venues(repo)
    data["shortlist"].append(sixth_venue(repo))
    by_slug(data, "sci-rep")["prior_publication_source"] = "the journal's policy page"
    assert_fails(run(repo, data))


# ------------------------------------------------------------------ CR12: a venue that does not count
# CTO ruling on CONA-183 (2026-12-17), AND.md CR12 from phase 3: a shortlist venue that does not count
# under T3.1 fails `check.py venues` only when fewer than five venues count, or when it is the `chosen`
# venue. A venue that may not be shortlisted at all (T3.2, T3.5, T3.6) always fails.
# The fixture is the passing five plus a sixth counting venue (jmlr); one venue is then broken.
def _no_count_empty_field(venue):
    venue["fit"] = ""


def _no_count_missing_field(venue):
    del venue["indexing"]


def _no_count_missing_proof(venue):
    del venue["proof"]["editorial_board"]


def _no_count_missing_capture_file(venue):
    venue["proof"]["peer_review"]["file"] = f"evidence/{venue['slug']}/missing.txt"


def _no_count_sha_mismatch(venue):
    venue["proof"]["peer_review"]["sha256"] = "0" * 64


def _no_count_foreign_host(venue):
    venue["proof"]["editorial_board"]["url"] = "https://www.scimagojr.com/journalsearch.php?q=" + venue["slug"]


NO_COUNT = {
    "empty-field": _no_count_empty_field,
    "missing-field": _no_count_missing_field,
    "missing-proof-capture": _no_count_missing_proof,
    "missing-capture-file": _no_count_missing_capture_file,
    "mismatched-sha256": _no_count_sha_mismatch,
    "host-outside-domains": _no_count_foreign_host,
}


def six_venues(repo):
    data = valid_venues(repo)
    data["shortlist"].append(sixth_venue(repo))
    return data


@pytest.mark.parametrize("defect", list(NO_COUNT))
def test_cr12_non_counting_venue_with_five_counting_passes(repo, defect):
    """CR12 (T3.1): a shortlisted venue that does not count, not chosen, with five others counting, passes."""
    data = six_venues(repo)
    NO_COUNT[defect](by_slug(data, "jmlr"))
    assert_passes(run(repo, data))


def test_cr12_two_non_counting_venues_with_five_counting_passes(repo):
    """CR12 (T3.1): seven venues, two of them not counting (neither chosen): five count, passes."""
    data = six_venues(repo)
    seventh = sixth_venue(repo)
    seventh.update(slug="jmlr-2", name="JMLR (second entry)")
    data["shortlist"].append(seventh)
    _no_count_empty_field(by_slug(data, "jmlr"))
    _no_count_sha_mismatch(by_slug(data, "jmlr-2"))
    assert_passes(run(repo, data))


@pytest.mark.parametrize("defect", list(NO_COUNT))
def test_cr12_non_counting_venue_with_four_counting_fails(repo, defect):
    """CR12 (T3.1): the same non-counting venue with only four others counting fails (fewer than five count)."""
    data = valid_venues(repo)
    NO_COUNT[defect](by_slug(data, "plos-one"))
    assert_fails(run(repo, data))


@pytest.mark.parametrize("defect", list(NO_COUNT))
def test_cr12_chosen_venue_that_does_not_count_fails(repo, defect):
    """CR12 (T3.1, T3.4): the `chosen` venue fails when it does not count, even with five others counting."""
    data = six_venues(repo)
    NO_COUNT[defect](by_slug(data, "tmlr"))          # tmlr is chosen (approvals row 12)
    assert_fails(run(repo, data))


def test_cr12_chosen_stopped_with_non_counting_venue_passes(repo):
    """CR12 with T0.1: `chosen` is a valid `stopped`, so no venue is chosen; a non-counting venue with five
    others counting passes."""
    data = six_venues(repo)
    data["chosen"] = stopped("2026-11-01", "2026-11-15")
    _no_count_sha_mismatch(by_slug(data, "tmlr"))
    assert_passes(run(repo, data))


# A venue that may not be shortlisted at all always fails, with five other venues counting.
def _forbidden_predatory(venue):
    venue["name"] = "Journal of Computational Results"   # in `excluded` with a predatory signal


def _forbidden_double_blind(venue):
    venue["blind"] = "double"
    venue["anonymised_copy_with_public_version"] = "forbids"


def _forbidden_double_blind_not_read(venue):
    venue["blind"] = "double"
    venue["anonymised_copy_with_public_version"] = "not read"


def _forbidden_prior_forbids(venue):
    venue["prior_publication"] = "forbids"


def _forbidden_prior_not_read(venue):
    venue["prior_publication"] = "not read"


def _forbidden_source_http(venue):
    venue["prior_publication_source"] = "http://www.jmlr.org/author-info.html"


def _forbidden_source_not_url(venue):
    venue["prior_publication_source"] = "the journal's author-information page"


FORBIDDEN = {
    "T3.2-predatory": _forbidden_predatory,
    "T3.5-double-blind-forbids": _forbidden_double_blind,
    "T3.5-double-blind-not-read": _forbidden_double_blind_not_read,
    "T3.6-prior-publication-forbids": _forbidden_prior_forbids,
    "T3.6-prior-publication-not-read": _forbidden_prior_not_read,
    "T3.6-source-http": _forbidden_source_http,
    "T3.6-source-not-a-url": _forbidden_source_not_url,
}


@pytest.mark.parametrize("rule", list(FORBIDDEN))
def test_cr12_forbidden_venue_with_five_counting_fails(repo, rule):
    """CR12: a venue that may not be shortlisted (T3.2, T3.5, T3.6) fails though five others count and it
    is not chosen."""
    data = six_venues(repo)
    FORBIDDEN[rule](by_slug(data, "jmlr"))
    assert_fails(run(repo, data))


@pytest.mark.parametrize("rule", list(FORBIDDEN))
def test_cr12_forbidden_venue_that_also_does_not_count_fails(repo, rule):
    """CR12: a venue that may not be shortlisted still fails when it also does not count under T3.1
    (here an empty `fit`): not counting does not excuse it."""
    data = six_venues(repo)
    venue = by_slug(data, "jmlr")
    FORBIDDEN[rule](venue)
    _no_count_empty_field(venue)
    assert_fails(run(repo, data))


# ------------------------------------------------------------------ CR14 (CR2): a bare date as a UTC time
# CTO ruling on CONA-183 (2026-12-17), AND.md CR14 from phase 3: where a UTC time is expected, a date with
# no time is read as midnight UTC, quoted or unquoted alike. A proof capture's `captured_at` is a UTC time.
@pytest.mark.parametrize("proof", ["peer_review", "editorial_board"])
@pytest.mark.parametrize("form", ["unquoted", "quoted"])
def test_cr14_captured_at_bare_date_on_chosen_venue_passes(repo, proof, form):
    """CR14: the chosen venue's `captured_at` written as a bare date (unquoted: a YAML date; quoted: a string)
    is a UTC time; with exactly five venues, it still counts and may be chosen."""
    data = valid_venues(repo)
    by_slug(data, "tmlr")["proof"][proof]["captured_at"] = Date("2026-12-17") if form == "unquoted" else "2026-12-17"
    assert_passes(run(repo, data))


@pytest.mark.parametrize("form", ["unquoted", "quoted"])
def test_cr14_every_captured_at_a_bare_date_passes(repo, form):
    """CR14: every proof capture of all five venues dated with no time passes."""
    data = valid_venues(repo)
    for venue in data["shortlist"]:
        for cap in venue["proof"].values():
            cap["captured_at"] = Date("2026-12-17") if form == "unquoted" else "2026-12-17"
    assert_passes(run(repo, data))


@pytest.mark.parametrize("value", ["17 December 2026", "not a time", ""])
def test_cr14_captured_at_not_a_date_or_time_fails(repo, value):
    """CR14 / Data & state (times are UTC ISO 8601): a `captured_at` that is neither a date nor a time is not
    read as one. On the chosen venue of a five-venue shortlist this fails under either T3.1 or T3.4."""
    data = valid_venues(repo)
    by_slug(data, "tmlr")["proof"]["peer_review"]["captured_at"] = value
    assert_fails(run(repo, data))
