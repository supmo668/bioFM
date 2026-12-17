#!/usr/bin/env python3
"""Citation collector (C8 of workstreams/perturb-seq-peer-review/AND.md, R8).

    citations.py collect --month YYYY-MM [--file PR/citations.yaml] [--dry-run] [--partial]
                         [--sources openalex,datacite,...] [--scholar-count N --scholar-capture FILE]

Reads open citation sources for every DOI of each tracked paper and appends one entry per tracked
paper for the month. A source that fails, rate-limits after three tries, or knows none of the DOIs
is recorded `not read` (T8.4); the run still exits 0. Google Scholar is never fetched: its count
comes only from the author's dated profile capture (K5), otherwise it is `not read`.
A count is the sum over the paper's DOIs of the source's citation count for each DOI.
"""

from __future__ import annotations

import argparse
import datetime as dt
import re
import sys
import time
from collections.abc import Callable
from pathlib import Path
from urllib.parse import quote

import requests
import yaml

PR_DEFAULT = Path(__file__).resolve().parents[2] / "paper" / "peer_review"
NOT_READ = "not read"
TRIES = 3
TIMEOUT = 20
USER_AGENT = "perturb-seq-eval-citations/1.0 (open citation log; contact via repository issues)"


class Retryable(Exception):
    """A rate limit or server error: worth another try."""


def _get(session: requests.Session, url: str) -> dict | list | None:
    r = session.get(url, timeout=TIMEOUT)
    if r.status_code == 404:
        return None
    if r.status_code == 429 or r.status_code >= 500:
        raise Retryable(f"HTTP {r.status_code} from {url}")
    r.raise_for_status()
    return r.json()


# Each source: (doi, session) -> (count, verify_url) or (count, verify_url, citing_dois), or None when
# the source does not know the DOI. With citing_dois, the count is recomputed without the paper's own
# records (DataCite lists the paper's Figshare versions as citations of its Zenodo concept DOI).
def openalex(doi: str, session) -> tuple[int, str] | None:
    url = f"https://api.openalex.org/works/doi:{quote(doi)}"
    j = _get(session, url)
    return None if j is None else (int(j["cited_by_count"]), url)


def datacite(doi: str, session) -> tuple[int, str, list[str]] | None:
    url = f"https://api.datacite.org/dois/{quote(doi)}"
    j = _get(session, url)
    if j is None:
        return None
    rel = (j["data"].get("relationships") or {}).get("citations") or {}
    citing = [str(c.get("id")) for c in rel.get("data") or []]
    return int(j["data"]["attributes"].get("citationCount") or 0), url, citing


def opencitations(doi: str, session) -> tuple[int, str] | None:
    url = f"https://api.opencitations.net/index/v2/citation-count/doi:{quote(doi)}"
    j = _get(session, url)
    return None if not j else (int(j[0]["count"]), url)


def crossref(doi: str, session) -> tuple[int, str] | None:
    url = f"https://api.crossref.org/works/{quote(doi)}"
    j = _get(session, url)
    return None if j is None else (int(j["message"].get("is-referenced-by-count") or 0), url)


def semantic_scholar(doi: str, session) -> tuple[int, str] | None:
    url = f"https://api.semanticscholar.org/graph/v1/paper/DOI:{quote(doi)}?fields=citationCount"
    j = _get(session, url)
    return None if j is None else (int(j.get("citationCount") or 0), url)


SOURCES: dict[str, Callable] = {
    "openalex": openalex,
    "datacite": datacite,
    "opencitations": opencitations,
    "crossref": crossref,
    "semantic_scholar": semantic_scholar,
}
VERIFY_URL = {  # where a person checks the figure, by the paper's first DOI
    "openalex": "https://api.openalex.org/works/doi:{doi}",
    "datacite": "https://api.datacite.org/dois/{doi}",
    "opencitations": "https://api.opencitations.net/index/v2/citation-count/doi:{doi}",
    "crossref": "https://api.crossref.org/works/{doi}",
    "semantic_scholar": "https://api.semanticscholar.org/graph/v1/paper/DOI:{doi}?fields=citationCount",
    "google_scholar": "https://scholar.google.com/scholar?q={doi}",
}


def _call(fn: Callable, doi: str, session) -> tuple[int, str] | None:
    for attempt in range(TRIES):
        try:
            return fn(doi, session)
        except Retryable:
            if attempt == TRIES - 1:
                raise
            time.sleep(2**attempt)
    return None


def own_record(doi: str, dois: list[str]) -> bool:
    d = re.sub(r"\.v\d+$", "", doi.strip().lower())
    return d in {re.sub(r"\.v\d+$", "", x.lower()) for x in dois}


def read_source(name: str, fn: Callable, dois: list[str], session) -> dict:
    """Sum one source's counts over the DOIs; any failure makes the whole source `not read`."""
    verify = VERIFY_URL.get(name, "https://doi.org/{doi}").format(doi=quote(dois[0]))
    total, known, self_cites = 0, 0, 0
    try:
        for doi in dois:
            got = _call(fn, doi, session)
            if got is None:
                continue
            known += 1
            if len(got) > 2:
                own = sum(own_record(c, dois) for c in got[2])
                self_cites += own
                total += len(got[2]) - own
            else:
                total += got[0]
    except Exception as exc:  # noqa: BLE001 - every failure is recorded, never raised (T8.4)
        return {
            "source": name,
            "count": NOT_READ,
            "verify_url": verify,
            "note": f"{exc.__class__.__name__}: {str(exc)[:160]}",
        }
    if known == 0:
        return {
            "source": name,
            "count": NOT_READ,
            "verify_url": verify,
            "note": "no tracked DOI known to the source",
        }
    result = {"source": name, "count": total, "verify_url": verify, "dois_known": known}
    if self_cites:
        result["own_records_dropped"] = self_cites
    return result


def collect(args, out: Callable[[str], None]) -> int:
    path: Path = args.file
    doc = yaml.safe_load(path.read_text()) or {}
    entries = doc.setdefault("entries", []) or []
    doc["entries"] = entries
    names = args.sources.split(",") if args.sources else list(SOURCES)
    made_at = args.now or dt.datetime.now(dt.timezone.utc).replace(
        microsecond=0
    ).isoformat().replace("+00:00", "Z")
    session = requests.Session()
    session.headers["User-Agent"] = USER_AGENT
    new = []
    for paper in doc.get("tracked") or []:
        if any(e.get("month") == args.month and e.get("paper") == paper["key"] for e in entries):
            out(f"{paper['key']} {args.month}: an entry exists; not collected again")
            return 1
        dois = [str(d) for d in paper["dois"]]
        sources = [read_source(n, SOURCES[n], dois, session) for n in names if n in SOURCES]
        gs = {
            "source": "google_scholar",
            "count": NOT_READ,
            "verify_url": VERIFY_URL["google_scholar"].format(doi=quote(dois[0])),
        }
        if args.scholar_count is not None and args.scholar_capture:
            gs.update(count=args.scholar_count, capture_file=args.scholar_capture)
        sources.append(gs)
        entry = {"month": args.month, "paper": paper["key"], "made_at": made_at}
        if args.partial:
            entry["partial"] = True
        entry["sources"] = sources
        new.append(entry)
        for s in sources:
            out(
                f"{paper['key']} {args.month} {s['source']}: {s['count']}"
                + (f" ({s['note']})" if s.get("note") else "")
            )
    if args.dry_run:
        out("dry run: nothing written")
        return 0
    entries.extend(new)
    path.write_text(yaml.safe_dump(doc, sort_keys=False, allow_unicode=True, width=110))
    out(f"wrote {len(new)} entr{'y' if len(new) == 1 else 'ies'} to {path}")
    return 0


def main(argv: list[str] | None = None, out: Callable[[str], None] = print) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("collect")
    c.add_argument("--month", required=True, help="YYYY-MM")
    c.add_argument("--file", type=Path, default=PR_DEFAULT / "citations.yaml")
    c.add_argument("--dry-run", action="store_true")
    c.add_argument("--partial", action="store_true", help="the delivery month's entry (T8.2)")
    c.add_argument("--sources", help="comma-separated subset of " + ",".join(SOURCES))
    c.add_argument("--now", help="made_at to record (UTC ISO 8601); default now")
    c.add_argument("--scholar-count", type=int)
    c.add_argument(
        "--scholar-capture", help="PR-relative path of the author's dated Scholar capture (K5)"
    )
    args = ap.parse_args(argv)
    return collect(args, out)


if __name__ == "__main__":
    sys.exit(main())
