# Using the peer-review tools (`perturb-seq-peer-review`)

What you can **do** with the peer-review tools of `projects/perturb-seq-eval` today: the three scripts, what
each needs from you, and what each produces. It does not explain the review's findings and reports no
scientific result. The design is `airdlc/context/perturb-seq-peer-review/AND.md`; the plan is `PLAN.md` beside it.

**Verified at commit `c86c2e1c`** by running each script's `--help` and `check.py all` at that commit.

## Running it

Each module under `projects/` owns its dependencies. Run everything from the module directory:

```bash
cd projects/perturb-seq-eval
pip install -r requirements.txt && pip install -e .
pip install pyyaml        # the scripts read YAML; pyproject.toml does not declare PyYAML yet
```

`PR/` below is `projects/perturb-seq-eval/paper/peer_review/`, where every deliverable lives.

## The deliverables

Each deliverable is one YAML data file (the source of truth) and, for two of them, a Markdown page rendered
from it. Edit the YAML, never the page.

| File | What it holds | Page |
|---|---|---|
| `PR/venues.yaml` | the venue shortlist, exclusions, the chosen venue (`chosen`) and `archive_timing` | `PR/venues.md` |
| `PR/review_report.yaml` | the review findings, their status, and the chosen venue's addendum (`venue_addendum`) | `PR/review_report.md` |
| `PR/citations.yaml` | the tracked paper and one citation entry per month | none |
| `PR/evidence/<venue>/` | dated captures of venue pages, each named in a YAML file with its sha256 | none |

## `check.py`: does a deliverable meet its contract?

```bash
python scripts/peer_review/check.py all            # every deliverable present
python scripts/peer_review/check.py venues         # or one: lock, venues, review, citations, caltech
```

| Command | Checks | Exit |
|---|---|---|
| `lock` | no change against tag `v0.6.3` under the eight locked paths, and no reproduction test lost an `assert` | 0 clean, 1 one line per violation |
| `venues` | at least five shortlist venues count, captures match their files, `chosen` and `archive_timing` | same |
| `review` | five sections, each finding complete, out-of-scope findings carry a ticket | same |
| `citations` | the tracked paper's DOIs, one entry per month from 2026-12 to this month | same |
| `caltech` | approvals row 6 exists, and every file names only the Perturb-seq paper | same |

Options: `--root` (the repository root; default the git top level), `--pr-dir`, `--approvals`, and `--today
YYYY-MM-DD`. `--today` is for tests. Without it, the month the check runs in (UTC) is the delivery month, so
`citations` fails from the first day of a month until that month's entry is written.

## `render.py`: write the Markdown pages

```bash
python scripts/peer_review/render.py venues   # PR/venues.yaml        -> PR/venues.md
python scripts/peer_review/render.py review   # PR/review_report.yaml -> PR/review_report.md
```

Run it after every YAML edit and commit both files: a unit test fails when a committed page differs from
what its data renders.

## `citations.py collect`: the monthly citation entry

```bash
python scripts/peer_review/citations.py collect --month 2026-12 --dry-run   # prints, writes nothing
python scripts/peer_review/citations.py collect --month 2026-12             # appends the entry
```

| Option | Meaning |
|---|---|
| `--month YYYY-MM` | the month the entry is for (required) |
| `--dry-run` | read the sources and print the counts; write nothing |
| `--partial` | the delivery month's entry, made before the month ends |
| `--sources a,b` | read only these open sources (openalex, datacite, opencitations, crossref, semantic_scholar) |
| `--now TIME` | the `made_at` to record (UTC ISO 8601); default now |
| `--scholar-count N --scholar-capture FILE` | the Google Scholar figure from the author's dated profile capture (`FILE` relative to `PR/`) |

A source that fails or rate-limits after three tries is written `not read`, and the command still exits 0.
Google Scholar is never fetched: without the capture it is `not read`. Make a month's full entry on or after
its last day; a second entry for the same month is refused unless it replaces that month's partial one.
`check.py citations` checks the result.

## Recording a venue page

A value in `venues.yaml` or a criterion in the review's `venue_addendum` quotes the venue's own page. Save the
page under `PR/evidence/<venue>/<name>-<date>.html`, record its `url`, `captured_at` (UTC) and `sha256`, and
write what the page says and no more: a field the page does not state is `not read`. A `chosen` venue may not
have a `not read` field (T3.4b).
