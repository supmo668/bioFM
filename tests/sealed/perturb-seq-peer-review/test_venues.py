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
