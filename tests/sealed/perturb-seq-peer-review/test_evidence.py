"""R5 evidence: `check.py all` against T5.1 and T5.2 (CONA-207).

Spec only: AND.md C5 (`PR/evidence/<venue-slug>/index.yaml` + captured files), Data & state (`items: [{kind:
policy|board|receipt|editor|review|decision|other, source_url, captured_at, file, sha256, wayback_url?}]`; "`file`
exists and its sha256 matches"; every URL is `https://`), CR1 (a capture's `file` is relative to `PR/` and stays
inside it), CR2 and CR14 (dates and times quoted or not; a bare date is midnight UTC), Per-requirement spec R5
(T5.1, T5.2) and PLAN.md task 4.3 ("a capture whose sha256 does not match fails; a missing `board` item fails").

Fixture conventions (readings, stated so a failure can be traced to one of them):

- `venues.yaml` (the suite's valid one) chooses `tmlr`; its index is `evidence/tmlr/index.yaml`. No package is
  written, so `check.py all` has only the venues and the evidence to check. A breach is asserted on `check.py all`
  only: C9 fixes that `all` runs every deliverable present, and the contract does not name the subcommand.
- T5.1's "one `policy` and one `board` item" is read as at least one of each: a venue publishes several policy
  pages, and the rule's failing case (PLAN 4.3) is a missing item. A second policy item is not tested.
- T5.2's "date" of an item is its `captured_at`; a message item also carries a `date` of the same day, so either
  key reads the same order. Equal dates are in order.
"""

from __future__ import annotations

import pytest

from prs_helpers import Date, Time, assert_fails, assert_passes, sha256_bytes, valid_venues

pytestmark = pytest.mark.v2r_category("peer-review-evidence")

SLUG = "tmlr"
INDEX = f"evidence/{SLUG}/index.yaml"


def base_items(repo) -> list[dict]:
    """Writes venues.yaml (tmlr chosen) and returns tmlr's policy and board items, from its proof captures."""
    venues = valid_venues(repo)
    repo.write_yaml("venues.yaml", venues)
    tmlr = next(v for v in venues["shortlist"] if v["slug"] == SLUG)
    pr, eb = tmlr["proof"]["peer_review"], tmlr["proof"]["editorial_board"]
    return [
        {"kind": "policy", "source_url": pr["url"], "captured_at": pr["captured_at"], "file": pr["file"],
         "sha256": pr["sha256"]},
        {"kind": "board", "source_url": eb["url"], "captured_at": eb["captured_at"], "file": eb["file"],
         "sha256": eb["sha256"]},
    ]


def message(repo, kind: str, day: str, *, name: str | None = None) -> dict:
    """A venue message after submission, captured on ``day`` (YYYY-MM-DD)."""
    rel = f"evidence/{SLUG}/{name or kind}-{day}.txt"
    sha = repo.capture(rel, f"TMLR {kind} message of {day}, captured for the fixture.\n")
    return {"kind": kind, "source_url": "https://openreview.net/forum?id=FIXTURE",
            "captured_at": Time(f"{day}T09:00:00Z"), "date": Date(day), "file": rel, "sha256": sha}


def messages(repo) -> list[dict]:
    return [
        message(repo, "receipt", "2027-01-10"),
        message(repo, "editor", "2027-01-12"),
        message(repo, "review", "2027-02-20"),
        message(repo, "decision", "2027-03-01"),
    ]


def write_index(repo, items: list[dict]) -> None:
    repo.write_yaml(INDEX, {"items": items})


# ------------------------------------------------------------------ positive controls
def test_t5_1_policy_and_board_pass(repo):
    """T5.1: the chosen venue's index with one policy and one board item, each with URL, time and matching file."""
    write_index(repo, base_items(repo))
    assert_passes(repo.check("all"))


def test_t5_2_messages_in_date_order_pass(repo):
    """T5.2: venue messages after submission, each an item with its kind and date, in date order, pass."""
    write_index(repo, base_items(repo) + messages(repo))
    assert_passes(repo.check("all"))


def test_t5_2_equal_dates_and_other_kind_pass(repo):
    """T5.2: two messages on the same day are in date order; `other` is one of the kinds (Data & state)."""
    items = base_items(repo) + [message(repo, "receipt", "2027-01-10"),
                                message(repo, "other", "2027-01-10", name="fee-invoice")]
    write_index(repo, items)
    assert_passes(repo.check("all"))


def test_t5_2_quoted_and_bare_dates_order_together(repo):
    """T5.2 with CR2/CR14: a quoted time and an unquoted bare date (midnight UTC) are compared as times."""
    items = base_items(repo) + messages(repo)
    items[2]["captured_at"] = "2027-01-10T09:00:00Z"          # quoted
    items[3]["captured_at"] = Date("2027-01-12")              # bare date, unquoted
    write_index(repo, items)
    assert_passes(repo.check("all"))


# ------------------------------------------------------------------ T5.1
@pytest.mark.parametrize("kind", ["policy", "board"])
def test_t5_1_missing_policy_or_board_item_fails(repo, kind):
    """T5.1: the chosen venue's index holds a policy and a board item (PLAN 4.3: a missing board item fails)."""
    items = [it for it in base_items(repo) if it["kind"] != kind] + messages(repo)
    write_index(repo, items)
    assert_fails(repo.check("all"))


@pytest.mark.parametrize("kind", ["policy", "board"])
def test_t5_1_sha256_mismatch_fails(repo, kind):
    """T5.1: each item's file has a sha256 that matches (PLAN 4.3)."""
    items = base_items(repo)
    item = next(it for it in items if it["kind"] == kind)
    item["sha256"] = sha256_bytes(b"some other page")
    write_index(repo, items)
    assert_fails(repo.check("all"))


def test_t5_1_capture_changed_after_hashing_fails(repo):
    """T5.1: the file on disk must match the recorded sha256; a capture edited after it was hashed fails."""
    items = base_items(repo)
    board = next(it for it in items if it["kind"] == "board")
    for base in (repo.pr, repo.root):
        (base / board["file"]).write_text("edited after capture\n", encoding="utf-8")
    write_index(repo, items)
    assert_fails(repo.check("all"))


@pytest.mark.parametrize("kind", ["policy", "board"])
def test_t5_1_missing_file_fails(repo, kind):
    """T5.1 with Data & state: an item's `file` exists."""
    items = base_items(repo)
    item = next(it for it in items if it["kind"] == kind)
    item["file"] = f"evidence/{SLUG}/not-captured.txt"
    write_index(repo, items)
    assert_fails(repo.check("all"))


@pytest.mark.parametrize("field", ["source_url", "captured_at", "file", "sha256"])
def test_t5_1_item_missing_field_fails(repo, field):
    """T5.1: each policy and board item has its URL, capture time and a file with its sha256."""
    items = base_items(repo)
    del next(it for it in items if it["kind"] == "board")[field]
    write_index(repo, items)
    assert_fails(repo.check("all"))


def test_t5_1_http_source_url_fails(repo):
    """T5.1 with Data & state: every URL is https://."""
    items = base_items(repo)
    items[0]["source_url"] = items[0]["source_url"].replace("https://", "http://", 1)
    write_index(repo, items)
    assert_fails(repo.check("all"))


def test_cr1_evidence_file_outside_pr_dir_fails(repo):
    """CR1: an item's `file` is relative to PR/ and the resolved path stays inside PR/."""
    items = base_items(repo)
    outside = "../../../../outside-board.txt"
    target = (repo.pr / outside).resolve()
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text("board page outside PR/\n", encoding="utf-8")
    board = next(it for it in items if it["kind"] == "board")
    board.update(file=outside, sha256=sha256_bytes(target.read_bytes()))
    write_index(repo, items)
    assert_fails(repo.check("all"))


# ------------------------------------------------------------------ T5.2
@pytest.mark.parametrize("pair", [(0, 1), (2, 3)])
def test_t5_2_items_out_of_date_order_fail(repo, pair):
    """T5.2: items are in date order; two messages swapped (first pair or last pair) fail."""
    msgs = messages(repo)
    i, j = pair
    msgs[i], msgs[j] = msgs[j], msgs[i]
    write_index(repo, base_items(repo) + msgs)
    assert_fails(repo.check("all"))


def test_t5_2_earlier_message_listed_last_fails(repo):
    """T5.2: a message listed after a later-dated message fails even when both follow the policy and board."""
    msgs = messages(repo)
    msgs.append(message(repo, "editor", "2027-01-11", name="late-listed-editor"))
    write_index(repo, base_items(repo) + msgs)
    assert_fails(repo.check("all"))


def test_t5_2_message_without_kind_fails(repo):
    """T5.2: each venue message is an item with its kind."""
    msgs = messages(repo)
    del msgs[1]["kind"]
    write_index(repo, base_items(repo) + msgs)
    assert_fails(repo.check("all"))


@pytest.mark.parametrize("kind", ["email", "Receipt", ""])
def test_t5_2_unknown_kind_fails(repo, kind):
    """T5.2 with Data & state: `kind` is one of policy, board, receipt, editor, review, decision, other."""
    msgs = messages(repo)
    msgs[1]["kind"] = kind
    write_index(repo, base_items(repo) + msgs)
    assert_fails(repo.check("all"))


def test_t5_2_message_without_date_fails(repo):
    """T5.2: each venue message is an item with its date (no `captured_at` and no `date`)."""
    msgs = messages(repo)
    msgs[1].pop("captured_at")
    msgs[1].pop("date")
    write_index(repo, base_items(repo) + msgs)
    assert_fails(repo.check("all"))


def test_t5_2_message_sha256_mismatch_fails(repo):
    """T5.2 with Data & state: a message item is a capture like any other; its file's sha256 matches."""
    msgs = messages(repo)
    msgs[2]["sha256"] = sha256_bytes(b"a different review")
    write_index(repo, base_items(repo) + msgs)
    assert_fails(repo.check("all"))
