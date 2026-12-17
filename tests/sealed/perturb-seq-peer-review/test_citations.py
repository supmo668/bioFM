"""R8 citation log: `check.py citations` against T8.1-T8.3 (and T0.1 for K5), `citations.py collect` against T8.4.

Spec: AND.md C8, Data & state (`citations.yaml`), Per-requirement spec R8 (T8.1-T8.4), the K5 card and the
No-answer rule ("not K5: an unanswered K5 leaves the google_scholar source `not read`"), Failure handling
("a citation source fails or rate-limits: that source is `not read`"); PLAN 1.4 Test first.

Clock: the delivery month is read as the month the check runs in, so the passing fixture holds one entry per
month from 2026-12 through the current month, the last one `partial: true`.

T8.4 is driven black-box: every HTTP(S) request is pointed at a dead proxy (127.0.0.1:9), so each source
fails the way a network or rate-limit failure does. The run happens in a copy of scripts/peer_review/ inside
the fixture root, so it can never write the real PR/citations.yaml.
"""

from __future__ import annotations

import datetime as dt
import subprocess
import sys

import pytest
import yaml

from prs_helpers import (
    CITATIONS,
    CONCEPT_DOI,
    PAPER_KEY,
    SCRIPTS_REL,
    V063_DOI,
    ZENODO_VERSION_DOIS,
    Date,
    Time,
    assert_fails,
    assert_passes,
    clean_env,
    copy_scripts_into,
    last_day,
    months_through_now,
    tracked_paper,
    valid_citations,
    violations,
)

pytestmark = pytest.mark.v2r_category("peer-review-citations")


def run(repo, data):
    repo.write_yaml("citations.yaml", data)
    return repo.check("citations")


def current(data):
    return data["entries"][-1]


def scholar(entry):
    return next(s for s in entry["sources"] if s["source"] == "google_scholar")


# ------------------------------------------------------------------ positive control
def test_t8_valid_log_passes(repo):
    """T8.1-T8.3: the full DOI list; one entry per month 2026-12..now; the delivery month partial."""
    assert_passes(run(repo, valid_citations()))


def test_t8_3_scholar_count_with_capture_passes(repo):
    """T8.3: a google_scholar count with a capture_file (K5's dated capture) passes."""
    data = valid_citations()
    rel = "evidence/google_scholar/profile_capture.txt"
    repo.capture(rel, "Google Scholar profile capture, cited by 2\n")
    scholar(current(data)).update(count=2, capture_file=rel)
    assert_passes(run(repo, data))


def test_t8_2_zero_count_is_a_count(repo):
    """T8.2: each source has a count or `not read`; 0 is a count."""
    data = valid_citations()
    current(data)["sources"][0]["count"] = 0
    assert_passes(run(repo, data))


# ------------------------------------------------------------------ T8.1: tracked DOIs
@pytest.mark.parametrize("doi", [CONCEPT_DOI, V063_DOI, ZENODO_VERSION_DOIS[0], "10.6084/m9.figshare.32086920"])
def test_t8_1_missing_doi_fails(repo, doi):
    """T8.1: `tracked` lists the concept DOI, every Zenodo version DOI and the Figshare DOIs; one missing fails."""
    data = valid_citations()
    data["tracked"][0]["dois"] = [d for d in data["tracked"][0]["dois"] if d != doi]
    assert_fails(run(repo, data))


def test_t8_1_no_figshare_doi_fails(repo):
    """T8.1: the Figshare DOIs are tracked."""
    data = valid_citations()
    data["tracked"][0]["dois"] = [CONCEPT_DOI] + ZENODO_VERSION_DOIS
    assert_fails(run(repo, data))


def test_t8_1_empty_tracked_fails(repo):
    """T8.1: the Perturb-seq paper is tracked."""
    data = valid_citations()
    data["tracked"] = []
    assert_fails(run(repo, data))


# ------------------------------------------------------------------ T8.2: months and made_at
def test_t8_2_missing_month_fails(repo):
    """T8.2: one entry per tracked paper for each month from 2026-12; a missing month fails."""
    data = valid_citations()
    if len(data["entries"]) == 1:
        data["entries"] = []          # the only month in range (2026-12) is missing
    else:
        data["entries"] = data["entries"][1:]   # 2026-12 missing
    assert_fails(run(repo, data))


def test_t8_2_gap_in_months_fails(repo):
    """T8.2: a gap between months fails (2026-12 present, 2027-01 missing, 2027-02 present)."""
    data = valid_citations()
    entries = [e for e in data["entries"] if e["month"] != "2027-01"]
    if not any(e["month"] == "2027-02" for e in entries):
        later = dict(entries[0], month="2027-02", made_at=entries[0]["made_at"])
        entries.append(later)
    data["entries"] = entries
    assert_fails(run(repo, data))


def test_t8_2_duplicate_month_fails(repo):
    """T8.2: one entry per tracked paper per month; two for the same month fail."""
    data = valid_citations()
    data["entries"].append(dict(current(data)))
    assert_fails(run(repo, data))


def test_t8_2_entry_made_before_month_end_without_partial_fails(repo):
    """T8.2: `made_at` before the month's last day fails unless the entry is the delivery month's `partial: true`."""
    data = valid_citations()
    e = current(data)
    e.pop("partial", None)
    y, m = (int(x) for x in e["month"].split("-"))
    e["made_at"] = Time(f"{y:04d}-{m:02d}-01T00:00:00Z")
    assert_fails(run(repo, data))


def test_t8_2_partial_outside_delivery_month_fails(repo):
    """T8.2: `partial: true` excuses an early made_at only in the delivery month."""
    months = months_through_now()
    if len(months) < 2:
        pytest.skip("only one month in range (2026-12) on the day this runs: no non-delivery month exists")
    data = valid_citations()
    first = data["entries"][0]
    first["made_at"] = Time(f"{first['month']}-01T00:00:00Z")
    first["partial"] = True
    assert_fails(run(repo, data))


def test_t8_2_bad_month_format_fails(repo):
    """Data & state: month is YYYY-MM."""
    data = valid_citations()
    current(data)["month"] = current(data)["month"].replace("-", "/")
    assert_fails(run(repo, data))


def test_t8_2_entry_without_sources_fails(repo):
    """T8.2: each source has a count or `not read`: an entry with no sources records nothing."""
    data = valid_citations()
    current(data)["sources"] = []
    assert_fails(run(repo, data))


@pytest.mark.parametrize("value", ["", "unknown", -1, None])
def test_t8_2_bad_count_fails(repo, value):
    """T8.2: each source has a count (a non-negative integer) or `not read`."""
    data = valid_citations()
    current(data)["sources"][0]["count"] = value
    assert_fails(run(repo, data))


def test_t8_2_missing_count_fails(repo):
    """T8.2: a source with neither a count nor `not read` fails."""
    data = valid_citations()
    del current(data)["sources"][0]["count"]
    assert_fails(run(repo, data))


@pytest.mark.parametrize("value", [None, "", "api.openalex.org/works", "http://api.openalex.org/works"])
def test_t8_2_missing_or_bad_verify_url_fails(repo, value):
    """T8.2: each source has a verify_url (an https URL)."""
    data = valid_citations()
    src = current(data)["sources"][0]
    if value is None:
        del src["verify_url"]
    else:
        src["verify_url"] = value
    assert_fails(run(repo, data))


def test_t8_2_not_read_source_still_needs_verify_url(repo):
    """T8.2: a `not read` source still carries its verify_url."""
    data = valid_citations()
    del current(data)["sources"][1]["verify_url"]      # crossref, not read
    assert_fails(run(repo, data))


def test_t8_2_entry_for_untracked_key_fails(repo):
    """T8.2: entries are for tracked papers; an entry whose paper key is not tracked fails."""
    data = valid_citations()
    current(data)["paper"] = "not-a-tracked-key"
    assert_fails(run(repo, data))


# ------------------------------------------------------------------ T8.3: Google Scholar capture
def test_t8_3_scholar_count_without_capture_fails(repo):
    """T8.3: a google_scholar count requires a capture_file."""
    data = valid_citations()
    scholar(current(data))["count"] = 2
    assert_fails(run(repo, data))


def test_t8_3_scholar_capture_file_missing_on_disk_fails(repo):
    """T8.3: the capture_file names a file that exists."""
    data = valid_citations()
    scholar(current(data)).update(count=2, capture_file="evidence/google_scholar/absent.txt")
    assert_fails(run(repo, data))


def test_t8_3_scholar_not_read_needs_no_capture(repo):
    """K5: an unanswered K5 leaves google_scholar `not read`, with no capture: passes (the positive fixture)."""
    data = valid_citations()
    assert scholar(current(data))["count"] == "not read" and "capture_file" not in scholar(current(data))
    assert_passes(run(repo, data))


def test_t0_1_stopped_on_k5_field_fails(repo):
    """T0.1: `stopped` is accepted only on a K1, K1b, K2, K3 or K4 field; on K5's google_scholar source it fails."""
    data = valid_citations()
    src = scholar(current(data))
    del src["count"]
    src["stopped"] = {"since": Date("2026-11-15"), "card": "K5", "raised": Date("2026-11-01")}
    assert_fails(run(repo, data))


# ------------------------------------------------------------------ T8.4: citations.py collect
DEAD_PROXY = "http://127.0.0.1:9"


def collect_env():
    env = clean_env()
    for k in list(env):
        if k.lower() in ("no_proxy", "http_proxy", "https_proxy", "all_proxy"):
            del env[k]
    for k in ("HTTP_PROXY", "HTTPS_PROXY", "ALL_PROXY", "http_proxy", "https_proxy", "all_proxy"):
        env[k] = DEAD_PROXY
    return env


def collect(repo, *args):
    script = repo.root / SCRIPTS_REL / "citations.py"
    assert script.is_file(), f"citations.py not found at {CITATIONS}"
    return subprocess.run([sys.executable, str(script), "collect", *args], cwd=repo.root,
                          capture_output=True, text=True, timeout=600, env=collect_env())


@pytest.fixture
def collect_repo(repo):
    # A missing collector is a test failure (in collect()), not a setup error.
    if CITATIONS.is_file():
        copy_scripts_into(repo)
    repo.write_yaml("citations.yaml", {"tracked": [tracked_paper()], "entries": []})
    return repo


def load(repo):
    return yaml.safe_load((repo.pr / "citations.yaml").read_text(encoding="utf-8"))


def test_t8_4_failing_sources_written_not_read_exit_0(collect_repo):
    """T8.4: with every source failing, collect writes `not read` for each and exits 0."""
    proc = collect(collect_repo, "--month", "2026-12")
    assert proc.returncode == 0, proc.stdout + proc.stderr
    entries = [e for e in (load(collect_repo).get("entries") or []) if str(e.get("month")) == "2026-12"]
    assert len(entries) == 1, entries
    entry = entries[0]
    assert entry.get("paper") == PAPER_KEY
    assert entry.get("sources"), "the entry records its sources"
    for src in entry["sources"]:
        assert src.get("count") == "not read", src


def test_t8_4_tracked_list_kept(collect_repo):
    """C8: collect appends an entry; the tracked list is left as it was."""
    before = load(collect_repo)["tracked"]
    proc = collect(collect_repo, "--month", "2026-12")
    assert proc.returncode == 0, proc.stdout + proc.stderr
    assert load(collect_repo)["tracked"] == before


def test_t8_4_sources_option_limits_sources(collect_repo):
    """Interface / CR9: --sources a,b limits the open sources read to the named ones; google_scholar is
    written in every entry (`not read` with no K5 capture). Both failing: three sources, all `not read`, exit 0."""
    proc = collect(collect_repo, "--month", "2026-12", "--sources", "openalex,crossref")
    assert proc.returncode == 0, proc.stdout + proc.stderr
    entries = [e for e in (load(collect_repo).get("entries") or []) if str(e.get("month")) == "2026-12"]
    assert len(entries) == 1, entries
    names = sorted(str(s.get("source")).lower() for s in entries[0]["sources"])
    assert names == ["crossref", "google_scholar", "openalex"], names
    for src in entries[0]["sources"]:
        assert src.get("count") == "not read", src


def test_t8_4_dry_run_writes_nothing(collect_repo):
    """PLAN 1.4 Verify / interface: --dry-run prints without writing; the file is byte-identical, exit 0."""
    path = collect_repo.pr / "citations.yaml"
    before = path.read_bytes()
    proc = collect(collect_repo, "--month", "2026-12", "--dry-run")
    assert proc.returncode == 0, proc.stdout + proc.stderr
    assert path.read_bytes() == before


def test_t8_4_bad_month_is_not_a_success(collect_repo):
    """Interface: --month is YYYY-MM; a malformed month is refused (non-zero) and writes nothing."""
    path = collect_repo.pr / "citations.yaml"
    before = path.read_bytes()
    proc = collect(collect_repo, "--month", "December")
    assert proc.returncode != 0
    assert path.read_bytes() == before



# ------------------------------------------------------------------ CR13 (T8.2): a month after the delivery month
# CTO ruling on CONA-183 (2026-12-17), AND.md CR13 from phase 3: an entry for a month after the delivery
# month fails `check.py citations`. It does not extend the range of months that need an entry.
def month_after_delivery(n: int = 1) -> tuple[int, int]:
    y, m = months_through_now()[-1]
    for _ in range(n):
        y, m = (y + 1, 1) if m == 12 else (y, m + 1)
    return y, m


def later_entry(n: int = 1, *, partial: bool = False) -> dict:
    """A well-formed entry for the n-th month after the delivery month, made after that month's last day."""
    y, m = month_after_delivery(n)
    e = {"month": f"{y:04d}-{m:02d}", "paper": PAPER_KEY,
         "made_at": Time(f"{last_day(y, m).isoformat()}T12:00:00Z")}
    if partial:
        e["partial"] = True
    e["sources"] = valid_citations()["entries"][-1]["sources"]
    return e


@pytest.mark.parametrize("n", [1, 2, 13])
def test_cr13_entry_for_a_month_after_delivery_month_fails(repo, n):
    """CR13 (T8.2): an otherwise valid log plus an entry for a month after the delivery month fails."""
    data = valid_citations()
    data["entries"].append(later_entry(n))
    assert_fails(run(repo, data))


def test_cr13_partial_entry_for_next_month_fails(repo):
    """CR13 (T8.2): `partial: true` does not make a later month's entry acceptable."""
    data = valid_citations()
    data["entries"].append(later_entry(1, partial=True))
    assert_fails(run(repo, data))


def test_cr13_later_entry_in_place_of_delivery_month_fails(repo):
    """CR13 (T8.2): the delivery month's entry moved to the next month fails: the delivery month is missing
    and the later month may not be logged."""
    data = valid_citations()
    data["entries"][-1] = later_entry(1, partial=True)
    assert_fails(run(repo, data))


def test_cr13_later_entry_does_not_extend_the_range(repo):
    """CR13 (T8.2): a later entry does not extend the range. An entry two months after the delivery month gives
    no more violation lines than one a month after it: the month between them is not owed an entry."""
    data_next = valid_citations()
    data_next["entries"].append(later_entry(1))
    proc_next = run(repo, data_next)
    assert_fails(proc_next)
    data_skip = valid_citations()
    data_skip["entries"].append(later_entry(2))
    proc_skip = run(repo, data_skip)
    assert_fails(proc_skip)
    assert len(violations(proc_skip)) == len(violations(proc_next)), (
        f"one month after:\n{proc_next.stdout}\ntwo months after:\n{proc_skip.stdout}")


def test_cr13_delivery_month_entry_stays_partial_with_a_later_entry(repo):
    """CR13 (T8.2): a later entry does not move the delivery month. With a later entry in both logs, the
    delivery month's entry made on its first day gives more violation lines without `partial: true` than with
    it: `partial` still excuses the early `made_at` in the delivery month, and only there."""
    def log(partial: bool) -> dict:
        data = valid_citations()
        delivery = data["entries"][-1]
        delivery["made_at"] = Time(f"{delivery['month']}-01T00:00:00Z")
        if not partial:
            delivery.pop("partial")
        data["entries"].append(later_entry(1))
        return data

    proc_partial = run(repo, log(partial=True))
    assert_fails(proc_partial)
    proc_unmarked = run(repo, log(partial=False))
    assert_fails(proc_unmarked)
    assert len(violations(proc_unmarked)) > len(violations(proc_partial)), (
        "the delivery month without `partial: true` is a violation of its own\n"
        f"with partial:\n{proc_partial.stdout}\nwithout:\n{proc_unmarked.stdout}")


# ------------------------------------------------------------------ CR14 (CR2): a bare date as a UTC time
# CTO ruling on CONA-183 (2026-12-17), AND.md CR14 from phase 3: where a UTC time is expected, a date with no
# time is read as midnight UTC, quoted or unquoted alike. An entry's `made_at` is a UTC time.
def today_utc() -> dt.date:
    return dt.datetime.now(dt.timezone.utc).date()


def bare(day: dt.date, form: str):
    return Date(day.isoformat()) if form == "unquoted" else day.isoformat()


@pytest.mark.parametrize("form", ["unquoted", "quoted"])
def test_cr14_delivery_month_made_at_bare_date_passes(repo, form):
    """CR14: the delivery month's partial entry with `made_at` today as a bare date (midnight UTC) passes."""
    data = valid_citations()
    current(data)["made_at"] = bare(today_utc(), form)
    assert_passes(run(repo, data))


@pytest.mark.parametrize("form", ["unquoted", "quoted"])
def test_cr14_closed_month_made_at_last_day_bare_date_passes(repo, form):
    """CR14 (T8.2): a closed month's `made_at` as a bare date on the month's last day is midnight UTC of that
    day: on or after the last day, so it passes."""
    data = valid_citations()
    if len(data["entries"]) < 2:
        pytest.skip("only the delivery month (2026-12) is in range on the day this runs: no closed month exists")
    first = data["entries"][0]
    y, m = (int(x) for x in str(first["month"]).split("-"))
    first["made_at"] = bare(last_day(y, m), form)
    assert_passes(run(repo, data))


@pytest.mark.parametrize("form", ["unquoted", "quoted"])
def test_cr14_closed_month_made_at_day_before_last_bare_date_fails(repo, form):
    """CR14 (T8.2): a closed month's `made_at` as a bare date on the day before its last day is midnight UTC of
    that day: before the last day, and the entry is not the delivery month's, so it fails."""
    data = valid_citations()
    if len(data["entries"]) < 2:
        pytest.skip("only the delivery month (2026-12) is in range on the day this runs: no closed month exists")
    first = data["entries"][0]
    y, m = (int(x) for x in str(first["month"]).split("-"))
    first["made_at"] = bare(last_day(y, m) - dt.timedelta(days=1), form)
    assert_fails(run(repo, data))


@pytest.mark.parametrize("value", ["yesterday", "31 December 2026", ""])
def test_cr14_made_at_not_a_date_or_time_fails(repo, value):
    """CR14 / Data & state (times are UTC ISO 8601): a `made_at` that is neither a date nor a time fails."""
    data = valid_citations()
    current(data)["made_at"] = value
    assert_fails(run(repo, data))
