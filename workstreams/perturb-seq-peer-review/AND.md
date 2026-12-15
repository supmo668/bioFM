# A&D: perturb-seq-peer-review

Source task: CONA-158 (design), parent CONA-146. Requirements: `PVR.md` (R1 to R8), approved 2026-12-15 (approvals row 7).
Research: `research/research-brief.md` (not repeated here). Status: plan-valid draft, for the author's blueprint review.

The work is a paper, not a service. The "system" is a set of files under version control, a small checker that makes
every deliverable testable, the existing build and deposit pipeline of `projects/perturb-seq-eval`, and the cards the
author answers. Every test below passes or fails on a file in the repository.

## Human input

- 2026-12-15 (CONA-146 description): review and refine the findings, rigor and wording of the latest Zenodo publication, post it as a preprint and get it into a peer-reviewed venue, with proof of the peer review and the editorial board; save Google Scholar citation counts as they come in.
- 2026-12-15 (card eebb5707, approvals row 6): the Caltech paper is left out: "Leave it out for now".
- 2026-12-15 (card 17b22e9c, approvals row 7): PVR approved: "accepted (Approve)".
- 2026-11-21 (perturb-seq-eval approvals row 34, standing): the preprint goes to arXiv `cs.LG` by personal endorsement; Research Square is the fallback 14 days after the first endorsement request; exactly one preprint server.
- 2026-11-25 (perturb-seq-eval approvals rows 42 and 45, standing): a manuscript changed after a public archive version is archived as the next version, on the author's separate go, after a dry run.
- CONA-158 description (CTO, relaying the PVR): order the work so the venue choice (R3) reaches the author early; ICML 2027 paper deadline 2027-01-22 (abstract 2027-01-14), ISMB/ECCB 2027 2027-01-14.

## Agent assumptions

- AS1. Deliverables are YAML data files checked by one script, with a Markdown page rendered from each for people (decision D2). Nobody chose this format.
- AS2. R1's reviewers are fresh agents that did not write the manuscript and do not read the earlier critique (`docs/REVIEWER_CRITIQUE.md`) until their findings are written. "Independent" in R1 is read as that.
- AS3. The revised manuscript, when it differs from 0.6.3, is archive version `0.6.4`, built through the existing deposit pipeline (`scripts/publish/`) with a new state file `publish.state.v064.json`.
- AS4. The R1 review runs at the same time as the venue choice (phase 1), not after it. The venue's own review criteria are added as a short addendum once the venue is chosen.
- AS5. A dated capture for R5 is a copy of the page text in the repository with its URL, the capture time (UTC) and a sha256 of the saved file, plus a Wayback Machine snapshot link when one exists. The design does not trigger a new Wayback save (an outside write) without the author's go.
- AS6. The citation log reads only open APIs (OpenAlex, DataCite, OpenCitations, Semantic Scholar, Crossref). Google Scholar figures come from the author's dated profile capture, or from the single public profile page that Google Scholar's robots rules allow.
- AS7. The cards are raised by the CTO on CONA-146 (the parent), one per decision point below. This design does not raise any of them.

Each one is also an open question below (Q4 to Q6) or is confirmed by the blueprint approval.

## Approaches & decision

| ID | Decision | Chosen | By | Blocks |
|---|---|---|---|---|
| D1 | In what order does the work run? | venue choice (R3) and the review (R1) together in phase 1; revision, package and preprint follow | Agent · assumed | R1, R2, R3, R4 |
| D2 | What form do the deliverables take? | one YAML data file each, checked by one script, rendered to Markdown | Agent · assumed | R1, R2, R3, R4, R5, R7, R8 |
| D3 | Where does the manuscript change? | in place in `projects/perturb-seq-eval/paper/` | Agent · assumed | R2 |
| D4 | How is a double-blind copy made? | one source with an `\ifanon` switch and a check on the built PDF | Agent · assumed | R4 |
| D5 | Which preprint server? | perturb-seq-eval row 34: arXiv by endorsement, Research Square fallback | Human · standing | R7 |

### D1. Order of work (the venue choice first)

| Option | Shape | Trade-off |
|---|---|---|
| a. Review, then revise, then choose the venue (the PVR's numbering) | sequential | the venue card reaches the author about 2027-01-05: too late for an OpenReview account (suggested by 2026-12-31) and close to ICML/ISMB |
| **b. Choose the venue and review in parallel, then revise, then package** | phase 1 runs R3 and R1 together | the venue card can be raised 2026-12-17; the review does not wait on the author. A venue-specific addendum to R1 is a small extra step |
| c. Package for two venues at once | parallel packages | doubles R4; the PVR says one chosen venue |

Decision: **b**. By: Agent · assumed (the CTO's brief asks for early venue choice; the order itself is the agent's).

### D2. Deliverable format

| Option | Trade-off |
|---|---|
| a. Free Markdown pages | easy to read; a test cannot tell a complete page from an incomplete one |
| **b. YAML data file per deliverable, a checker script, a Markdown page rendered from the data** | every PVR acceptance line becomes a check; one extra script |
| c. A database or tracker fields | outside the repository; no version history with the manuscript |

Decision: **b**. By: Agent · assumed (AS1).

### D3. Where the manuscript changes

Decision: in place in `projects/perturb-seq-eval/paper/` (the single source the 0.6.3 archive was built from), on this
branch. No copy of the manuscript. By: Agent · assumed; follows the standing archive lineage (rows 42 and 45).

### D4. The double-blind copy

| Option | Trade-off |
|---|---|
| a. Edit a copy of `paper.tex` by hand for the venue | drifts from the named version |
| **b. One source, a LaTeX switch `\ifanon` that drops the author block, acknowledgements and self-links, and a check on the built PDF's text and metadata** | the two copies cannot drift; the check is testable |

Decision: **b**, built only when the chosen venue is double-blind. By: Agent · assumed.

### D5. The preprint server

Decision: the standing ruling (perturb-seq-eval row 34) holds: arXiv `cs.LG` by personal endorsement, Research
Square after 14 days without an endorser. R7's card states which branch applies on the day it is raised and why
(the PVR's constraints note Research Square is open and CC BY 4.0). The preprint is the archived version the
submission is built from (0.6.4, or 0.6.3 if R2 changes nothing or the archive go is declined). By: standing
(row 34); a change of server is the author's choice on R7's card (Q3).

## Components & interfaces

All new files are under `projects/perturb-seq-eval/` unless noted. `PR/` below means `projects/perturb-seq-eval/paper/peer_review/`.

| # | Component | What it does | Used by | Depends on |
|---|---|---|---|---|
| C1 | `PR/review_report.yaml` + `PR/review_report.md` | R1 findings and their R2 status | R1, R2 | manuscript 0.6.3 (tag `v0.6.3`) |
| C2 | `PR/change_list.yaml` | R2 changes, one per edit, each tied to a finding | R2, R4 | C1 |
| C3 | `PR/venues.yaml` + `PR/venues.md` | R3 shortlist, exclusions, the chosen venue and its card | R3, R4, R5, R7 | research q1 |
| C4 | `PR/package/<venue-slug>/` | R4 package: manuscript in venue format, `cover_letter.md`, `statements.yaml`, `form_guide.md`, `checklist.yaml`, `receipt.yaml` | R4 | C2, C3, C7 |
| C5 | `PR/evidence/<venue-slug>/index.yaml` + captured files | R5 dated proof and venue correspondence | R5 | C3 |
| C6 | `PR/preprint.yaml` | R7 server, reason, link, date, cross-links | R7 | C3, the archived version |
| C7 | `paper.tex` `\ifanon` switch and `scripts/paper/build_anon.py` | builds `build/anon/paper.pdf` for a double-blind venue | R4 | D4 |
| C8 | `PR/citations.yaml` + `scripts/peer_review/citations.py` | R8 log; `citations.py collect --month YYYY-MM` appends one entry per tracked paper from open sources, "not read" on any failure | R8 | open APIs (resource `citation-apis`) |
| C9 | `scripts/peer_review/check.py` | the checker: `check.py <deliverable>` exits 0 when that file meets its contract, 1 with one line per violation; `check.py all` runs every deliverable present | every test | C1 to C8 |
| C10 | `tests/test_peer_review.py` | unit tests of C9 and C8 on fixtures; the sealed suite tests the same contract | quality gate | C9 |
| C11 | `workstreams/perturb-seq-peer-review/approvals.md` (existing) | each card's answer as an approvals row (`tools/approval-log`) | R2 to R7 | cards |
| C12 | `paper/SUBMISSION.md` (existing) | updated to point at C6 and the new archive version; no new runbook | R7 | C6 |

The reproduction check (PVR term) is the existing suite: `tests/test_fill_v060_numbers.py`, plus the build of
`paper.pdf` with tectonic. C9 adds a **lock check**: no change, against tag `v0.6.3`, under `paper/PREREGISTRATION.md`,
`artifacts/v0.6.0/`, `configs/runs/` or `scripts/paper/fill_v060_numbers.py`.

### Cards (raised by the CTO on CONA-146; the author answers)

| Card | When raised | Asks | Answer recorded as |
|---|---|---|---|
| K1 venue | end of phase 1, target 2026-12-17 | choose one venue from C3; recommended outlets, optional; for TMLR or ICML: create the OpenReview account by 2026-12-31 | approvals row; `venues.yaml: chosen` |
| K2 review answers + archive go | end of phase 3 | accept each "not changed" reason for a blocking finding; go or no-go to archive the revision as 0.6.4 (or, for a double-blind venue, archive after submission) | approvals rows; `review_report.yaml` `accepted_row` |
| K3 fee and submit | end of phase 4 | the fee (if any), then "Submitted" with the receipt | approvals row; `receipt.yaml` |
| K4 preprint | after K2's archive (or K3, if K2 put the archive after submission) | "Posted" with link and date, or the reason it is not posted | approvals row; `preprint.yaml` |
| K5 Scholar | with the first R8 entry | a dated capture of the author's Google Scholar profile | `citations.yaml` source `google_scholar` |

The PVR's "No answer" rule applies to every card: unanswered after 14 days, the item is recorded `stopped: awaiting
author` with the date and the delivery is reviewed on what is complete.

## Data & state

Dates are ISO `YYYY-MM-DD`; times are UTC ISO 8601. Every URL is `https://`.

`review_report.yaml`
```yaml
manuscript: {version: "0.6.3", tag: v0.6.3, doi: 10.5281/zenodo.24519260}
sections: [findings_support, statistics, limits, references, language]   # all five required (R1)
findings:
  - id: F01                     # F + two or more digits, unique
    section: statistics         # one of the five
    location: "sec. 4.2, para 3" # non-empty; a section, figure, table or line reference
    severity: blocking          # blocking | major | minor
    finding: "..."
    proposed_fix: "..."
    status: open                # open | fixed | not_changed | out_of_scope
    change_ids: [CH03]          # required, non-empty, when status = fixed
    reason: "..."               # required when status = not_changed
    accepted_row: 12            # required when status = not_changed and severity = blocking (R2, Goal 1)
    ticket: CONA-170            # required when status = out_of_scope
```
Severity: **blocking**: a claim the recorded run does not support, a misreported number or test, or a defect a
venue's desk would reject on; **major**: a change a referee would require before acceptance; **minor**: everything
else.

`change_list.yaml`: `base: v0.6.3`, `changes: [{id: CH01, finding: F01, location, before, after}]`. Every `finding`
exists in the report; every `fixed` finding is referenced by a change.

`venues.yaml`: `shortlist` (≥5), each `{slug, name, type, fit, fee, prior_publication_policy, preprint_policy,
first_decision_time, next_deadline, indexing, blind: single|double|none, proof: {peer_review_url,
editorial_board_url}}`; `excluded` (each `{name, reason}`); `recommended_by_author` (names, may be empty); `chosen:
{slug, approvals_row, date}` or absent; `history` (a venue that desk-rejected or whose fee was declined, with the date
and reason; R3's last line).

`evidence/<slug>/index.yaml`: `items: [{kind: policy|board|receipt|editor|review|decision|other, source_url,
captured_at, file, sha256, wayback_url?}]`. `file` exists and its sha256 matches.

`preprint.yaml`: `{server, reason, standing_row, archive_version, status: proposed|posted|not_posted, url?, date?,
zenodo_links_to_preprint: bool?, preprint_links_to_zenodo: bool?, not_posted_reason?}`.

`citations.yaml`: `tracked: [{key, title, dois: [...]}]` (the Perturb-seq paper with its concept DOI, every version
DOI and the Figshare DOIs); `entries: [{month: YYYY-MM, paper, made_at, sources: [{source, count | "not read",
verify_url, capture_file?}]}]`.

**Invariants** (all in C9): the lock check is clean; no file under `PR/` names the Caltech paper (R6); exactly one
`preprint.yaml`, with one `server` (R7); `chosen` names a `shortlist` slug; every `not_changed` blocking finding has
an `accepted_row` that exists in `approvals.md`; one entry per tracked paper per calendar month from 2026-12 through the
delivery month.

State lives only in these files and the approvals log. The deposit state is the pipeline's own state file.

## Failure handling

| Failure | Handling |
|---|---|
| A finding needs a new experiment or changes a locked item | status `out_of_scope`, a new ticket named; never applied (R1) |
| The reproduction check or the lock check fails after an edit | the edit is not committed; the finding stays `open` |
| The author declines the archive go (K2) | `review_report` keeps the statuses; R4 builds from 0.6.3, with the reason recorded (R2's last line) |
| The chosen venue desk-rejects, or the author declines its fee | a `history` row; the next shortlisted venue goes on one card; R4 repeats (R3's last line) |
| ICML or ISMB chosen but the date cannot be met (OpenReview account not active, K2 late) | recorded on the card thread; the author picks the next venue on K1's follow-up; no deadline is moved |
| A venue page cannot be read | the field says `not read`; a venue with an unread proof link cannot be `chosen` |
| A citation source fails or rate-limits | that source is `not read` for that entry; the run does not retry more than three times |
| The anonymised PDF still names the author or a self-link | C9 fails; the package is not handed to the author |
| A card is unanswered after 14 days | `stopped: awaiting author` with the date (PVR "No answer") |
| No arXiv endorser in 14 days | the standing fallback (D5): Research Square, after the author reads its terms |

## Per-requirement spec

Each check below is a C9 rule or a test in C10, and the sealed suite tests the same contract.

| Req | Components | Decisions | Cards | Phase |
|---|---|---|---|---|
| R1 | C1, C9 | D1, D2, Q4 | none | 1–2 |
| R2 | C1, C2, C9, manuscript | D2, D3, Q2, Q6 | K2 | 3 |
| R3 | C3, C9 | D1, D2, Q7, Q4 | K1 | 1 |
| R4 | C4, C7, C9 | D2, D4, Q7 | K3 | 4 |
| R5 | C5, C9 | D2, Q5 | K3 | 4 |
| R6 | C9 | none | none (row 6) | 1 |
| R7 | C6, C12, C9 | D5, Q2, Q3 | K4 | 5 |
| R8 | C8, C9 | D2 | K5 | 1, 5 |

### R1: review report (C1)
- T1.1 `check.py review` fails unless all five sections are listed and each has at least one finding or an explicit `none_found: true`.
- T1.2 Each finding has `location`, `severity` in the three values, and a `proposed_fix`.
- T1.3 A finding whose fix needs a new experiment or touches a locked item has status `out_of_scope` and a `ticket`; C9 fails if a `change` points at an `out_of_scope` finding.

### R2: revision (C1, C2, the manuscript)
- T2.1 No blocking or major finding is `open` at the end of phase 3; each is `fixed` (with `change_ids`) or `not_changed` (with a `reason`).
- T2.2 `pytest tests/test_fill_v060_numbers.py` passes, and `paper.pdf` builds.
- T2.3 Every change in `change_list.yaml` names a location and a finding; a diff of `paper/` against `v0.6.3` with no change entry fails.
- T2.4 The lock check is clean.
- T2.5 On K2's go: the dry run, then the publish, through `scripts/publish/`; `publish.state.v064.json` holds the new Zenodo and Figshare DOIs, and the archived `paper.pdf` md5 is the same on both. On a no-go: the reason is an approvals row and `venues.yaml`/C4 name 0.6.3.

### R3: shortlist (C3)
- T3.1 At least five `shortlist` venues, each with every field and both proof URLs.
- T3.2 A venue with a predatory signal is in `excluded` with its reason, never in `shortlist`.
- T3.3 Each name in `recommended_by_author` is in `shortlist` or `excluded`.
- T3.4 `chosen` names a shortlist slug and an approvals row that exists.
- T3.5 A double-blind venue is in `shortlist` only if its `preprint_policy` records that it accepts an anonymised copy while a named version is public; otherwise it is excluded with that reason.

### R4: package (C4, C7)
- T4.1 The package directory has the manuscript PDF in the venue's format, `cover_letter.md`, `statements.yaml` (data and code availability, prior versions with their DOIs, pre-registration, language-model assistance, competing interests: all five keys non-empty) and `form_guide.md`.
- T4.2 `checklist.yaml` lists each author-guideline item with its source URL and `met: true`; any `false` fails.
- T4.3 For a double-blind venue, the anonymised PDF's text and metadata contain none of: the author's name, ORCID, affiliation, GitHub handle, repository URL, or any of the paper's Zenodo or Figshare DOIs.
- T4.4 After K3: `receipt.yaml` holds the manuscript number, the date and a capture file in C5.

### R5: evidence (C5)
- T5.1 The chosen venue's index holds one `policy` and one `board` item, each with its URL, capture time and a file whose sha256 matches.
- T5.2 Each venue message after submission is an item with its kind and date; items are in date order.

### R6: Caltech paper left out
- T6.1 Approvals row 6 exists with its date and card id.
- T6.2 No file under `PR/` or in the package mentions "Caltech" (case-insensitive).

### R7: preprint (C6, C12)
- T7.1 `preprint.yaml` names one server, its reason and the standing row.
- T7.2 `status: posted` requires `url`, `date`, and both cross-link flags `true`; `not_posted` requires a `not_posted_reason`.
- T7.3 Only one `preprint.yaml` exists, with one `server`.

### R8: citation log (C8)
- T8.1 `tracked` lists the Perturb-seq paper with its concept DOI and all version DOIs.
- T8.2 One entry per tracked paper for each calendar month from 2026-12 to the delivery month; each source has a count or `not read`, and a `verify_url`.
- T8.3 A `google_scholar` count requires a `capture_file`.
- T8.4 `citations.py collect` with a source that fails (fixture) writes `not read` for it and exits 0.

## Schedule (the dates that bind)

| Phase | Requirements | Target end | Card |
|---|---|---|---|
| 1 Venue choice and review start | R3, R6, R8 (December entry), R1 started | 2026-12-17 | K1, K5 |
| 2 Review report | R1 (with the chosen venue's addendum) | 2026-12-22 | none |
| 3 Revision and archive | R2 | 2027-01-05 | K2 |
| 4 Package and evidence | R4, R5 | 2027-01-09 (ICML abstract 2027-01-14, paper 2027-01-22) | K3 |
| 5 Preprint and close | R7, R8 (January entry), delivery | after K3 | K4 |

For a rolling venue (TMLR, PLOS ONE, Scientific Reports) these dates are targets. For ICML or ISMB they hold; the
ICML abstract can be registered by the author before the package is final.

## Resource requirements

| ID | What | Kind | Check | First phase | Owner | Due |
|---|---|---|---|---|---|---|
| zenodo-token | Zenodo deposit token for the 0.6.4 archive | credential | secret:ZENODO_TOKEN | 3 | matthew-mo | 2027-01-02 |
| figshare-token | Figshare deposit token for the 0.6.4 archive | credential | secret:FIGSHARE_TOKEN | 3 | matthew-mo | 2027-01-02 |
| citation-apis | Open citation APIs reachable (OpenAlex, DataCite, OpenCitations, Semantic Scholar, Crossref) | api | manual | 1 | matthew-mo | 2026-12-17 |
| tectonic | tectonic, to build `paper.pdf` | cli | manual | 3 | matthew-mo | 2027-01-02 |
| pdftotext | pdftotext, for the anonymisation check | cli | manual | 4 | matthew-mo | 2027-01-06 |
| venue-style | The chosen venue's LaTeX style files and author guidelines | data | manual | 4 | matthew-mo | 2027-01-06 |
| venue-account | The author's account at the chosen venue (OpenReview for TMLR or ICML) | account | manual | 4 | matthew-mo | 2026-12-31 |
| preprint-account | The author's account at the preprint server | account | manual | 5 | matthew-mo | 2027-01-12 |

`venue-account` and `preprint-account` are the author's own accounts: no agent uses them.

## Open questions

- Q7. Which venue does the author choose? · Options: TMLR / ICML 2027 / PLOS ONE / ISMB-ECCB 2027 / Scientific Reports · Recommended: TMLR (no fee, rolling, judges whether claims are supported, preprints allowed) · Blocks: R4, R5, R7 · Due: 2026-12-17
- Q2. For a double-blind venue, archive 0.6.4 before or after submission? · Options: before / after · Recommended: before (the preprint and the submission stay identical in content) · Blocks: R2, R7 · Due: 2027-01-05
- Q3. Keep the standing preprint ruling (arXiv by endorsement, then Research Square)? · Options: keep row 34 / Research Square now · Recommended: Research Square now, unless the author already has an endorsement request out: the repository records no request, so row 34's 14-day clock has not started on record, and waiting for an endorser delays R7 by up to 14 days · Blocks: R7 · Due: 2027-01-09
- Q4. Accept the deliverable format (YAML data plus a checker, D2) and the review independence rule (AS2)? · Options: accept / free pages · Recommended: accept · Blocks: R1, R3 · Due: 2026-12-17
- Q5. May the agent trigger a Wayback Machine save of the venue's policy and board pages (an outside write) for R5? · Options: yes / local capture only · Recommended: yes · Blocks: R5 · Due: 2027-01-09
- Q6. Archive version number for the revision · Options: 0.6.4 / 0.7.0 · Recommended: 0.6.4 (no result changes; 0.7.0 would imply a new run) · Blocks: R2 · Due: 2027-01-05
