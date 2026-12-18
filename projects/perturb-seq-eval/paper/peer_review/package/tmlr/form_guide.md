# TMLR submission form guide

For the author's Submit on OpenReview (PLAN task 4.2, rule T4.1; CONA-200). Read from TMLR's pages on 2026-12-18.
The submission is the author's act: the agent created no account and uploaded nothing.

## The OpenReview form fields: not read

The fields of TMLR's OpenReview submission form could not be read on 2026-12-18, so no field is listed here by name.

| What was tried | Result |
|---|---|
| `https://openreview.net/group?id=TMLR` | page drawn by JavaScript; the fetch returned the menu only: **not read** |
| `https://openreview.net/invitation?id=TMLR/-/Submission` | "The Invitation TMLR/-/Submission was not found" for a reader who is not logged in: **not read** |
| `https://api2.openreview.net/invitations?id=TMLR/-/Submission` | HTTP 404 NotFoundError: **not read** |
| `https://api2.openreview.net/notes?invitation=TMLR/-/Submission` (the field names of public submissions) | HTTP 403 ChallengeRequiredError; reported, not retried: **not read** |

The group record `https://api2.openreview.net/groups?id=TMLR` does name the submission invitation,
`TMLR/-/Submission`. Every field name, whether it is required, and its allowed values: **not read**.

## What TMLR's pages say the submission must give, and the value to use

Each row cites the page it was read from (captures in `paper/peer_review/evidence/tmlr/`). Where the form asks for
it, enter the value given. A value marked *confirmed* was given or confirmed by the author on the card named; a value
marked *awaits the author* is a draft in `statements.yaml` that the author confirms on the submission card first.

| What TMLR asks for | Source | Value |
|---|---|---|
| Submission PDF made with the TMLR stylefile and template | author guide | `manuscript.pdf` in this folder, built with the TMLR stylefile by the CI job; `manuscript.provenance.yaml` records the build and its sha256. The main body is 22 pages in TMLR's count (21.76 pages; over 12, so the 4-week review timescale). |
| Anonymised submission | author guide | the same `manuscript.pdf`; `check.py anon` (T4.3) passed on it in the CI job. |
| Title | — (form field not read) | Does Multi-Agent Confidence Predict Task Difficulty, or Only React to It? A Pre-registered Test on Perturb-seq |
| Abstract | — (form field not read) | the `abstract` environment of `paper/paper.tex`, as built |
| Supplementary material (PDF or ZIP, up to 100 MB, anonymised) | author guide | `supplementary.zip` (9.1 MB): code, run files and pre-registration, built by `scripts/paper/build_supplement.py` and checked by `check.py supplement`. Download it from the CI job's `peer-review-anon-tmlr` artifact, or rebuild it; its sha256 must match `supplementary.yaml`. |
| Authors, each with a complete and active OpenReview profile | author guide; editorial policies (authorship) | the author's own profile; the set of authors cannot change after submission. *Awaits the author.* |
| Competing interests | author guide | "The author declares no competing interests." (`statements.yaml` `competing_interests`). *Confirmed: card cf7ef6a7, 2026-12-18.* |
| Funding | author guide | "This work received no external funding." (`statements.yaml` `funding`). *Confirmed: card cf7ef6a7, 2026-12-18.* |
| Human-subjects reporting (IRB) | author guide | no human subjects: public Perturb-seq data of a cell line (`statements.yaml` `human_subjects`, a draft). *Awaits the author.* |
| Action editor recommendations | submissions page ("You will receive an email once your submission has been made, asking you to recommend potential Action Editors") | after Submit, by e-mail. *The author's choice.* |
| Broader Impact Statement (required only for work with a significant risk of harm) | author guide; editorial policies | none: not needed, the author's judgement (`statements.yaml` `broader_impact`, a record of the decision, not a text to enter). *Confirmed: card cf7ef6a7, 2026-12-18.* |
| Original contribution, not submitted in parallel to another archival peer-reviewed venue | editorial policies (dual submissions and originality) | `statements.yaml` `no_parallel_submission`, decided by the CTO on the author's delegation (card cf7ef6a7). It names Zenodo and Figshare: enter it only in a field the reviewers do not see (the author guide says funding, IRB and competing-interest information is not disclosed to reviewers until the decision); in a field reviewers see, leave out its last sentence. *Awaits the author.* |
| Language-model use, as a footnote on the first page | FAQ | in the manuscript (F43 footnote); `statements.yaml` `language_model_assistance`. *Confirmed: card a956ccd6, 2026-12-18.* |
| Licence (CC BY 4.0 for all submissions; copyright stays with the authors) | author guide | `statements.yaml` `licence`. *Awaits the author.* |

## Before Submit

`uv run python scripts/peer_review/check.py package` and `uv run python scripts/peer_review/check.py anon` both exit 0 (from
`projects/perturb-seq-eval`). Today `package` fails on the items above that are not met.
