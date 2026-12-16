# Plan — lung-on-chipsim pre-print, version 2

Ordered from [`A-and-D.md`](A-and-D.md). Each step is one register unit
(`.aiadlc/v2r/register.json`, U-201..U-211), closed only when its sealed test passes under the
referee. Status: **drafted for the blueprint review**; nothing below has started, and nothing
starts before the blueprint review and before version 1 lands (A5).

The analysis plan (step 1) is committed and pushed in one dated commit **before any version 2
result is committed** (R1); the author fixes the five plan numbers/rules at the blueprint review
(A&D §9). Every step keeps the module loop green (`ruff format`, `ruff check`, `ty check chipsim`,
`pytest -q`) and runs `python -m chipsim.paper check` once its check is wired in.

| # | unit | satisfies | depends on | done when |
|---|---|---|---|---|
| 1 | U-201 analysis plan + plan check | R1 | — | the plan commit predates and was pushed before every result; a result with no entry, or an entry not older than / amended after its result, fails or forces "exploratory"; the plan states all five numbers/rules |
| 2 | U-202 result labels + draft mark | R9 | U-201 | every result carries exactly one label; the literature-only result is named the pre-registered primary, the regulatory source added afterwards; each verdict row names its assay system and tissue; unreviewed material is marked draft in place |
| 3 | U-203 search protocol + 26-row flow table + selection flow | R4 | U-201 | methods name databases/query template/dates/read rule; every row has a full flow record; each reconstructed step is labelled and the reconstructed count (15 of 26) is stated; the selection figure shows candidates, exclusions and the 26 |
| 4 | U-204 structured-source sweep + coverage table + provenance | R3 | U-201, U-203 | 26 rows by source class, no empty cell; drafted-unruled values excluded from counts; ruled changes show both counts labelled after v1; the dated v1 snapshot matches v1's file; wrong-source rows keep their defect label |
| 5 | U-205 control set + blinded control run + Wilson rates | R2 | U-201, U-204 | controls off-roster, sourced and ruled; run blinded with the defining doc excluded; per-class literature-only and all-sources rates with Wilson intervals vs the plan minimum; comparability table; reconstructed-protocol wording |
| 6 | U-206 intervals + power + approval era | R5 | U-201, U-205 | every proportion carries a 95% interval; the power section names the plan test and the smallest detectable departure; an observed-count power figure fails; the era unknown rate is labelled exploratory |
| 7 | U-207 simulator sensitivity sweep | R6 | U-201 | no parameter file ⇒ error, no result, "nothing run" kept; a width-less range refused; two runs byte-identical; detectability map vs the plan threshold; every range + width listed; "assumed values"/"not a prediction" present |
| 8 | U-208 Use of AI tools statement + paper check | R7 | U-201 | exactly one ≤150-word section; states the tools' use and the author's responsibility; an AI term in the title/abstract/heading or outside the statement fails; project software/command names pass; nothing measures the AI workflow |
| 9 | U-209 blinded packet + agreement | R8 | U-204 | one entry per row with quotes and sources, no verdict/note/count; the blinding check fails on any; a completed test packet yields raw agreement and Cohen's kappa with its interval; limitations state one adjudicator |
| 10 | U-211 decisions record + sign-off gate | R11 | 1–9 | the record lists each key decision with the author's ruling and date; a decision with no ruling fails; no sign-off ⇒ draft-marked PDF and no bundle; a stale sign-off refuses naming changed files; a valid sign-off ⇒ no draft mark, no ratification notice |
| 11 | U-210 version 2 deposit bundle + change list | R10 | 1–10 | the CI packaging job emits the PDF and source bundle; the v1 checks for numbers, citations and forbidden content pass; replaced v1 checks named in the change list; every differing v1 number listed with its reason; new-value provenance enforced |

Order rationale: the analysis plan (1) is the spine every result is labelled against, so it is
first and its commit is the gate. Labels (2) and the flow table (3) follow it directly. The
coverage sweep (4) precedes the control run (5) and the packet (9) because both read the assembled
per-row evidence. Uncertainty (6) consumes the control run's counts. The simulator sweep (7) and
the AI-use statement (8) are independent of the evidence chain and can run as soon as the plan is
fixed; (7) blocks on the author's parameter file. The decisions record (10) comes after every
decision it lists exists, and the bundle (11) is last because the change list and provenance check
read the finished results and the decisions record. Steps 7, 10 and 11 block on the two owner
gates (the parameter file and the sign-off, A&D §10); the build labels and proceeds on everything
else so a late gate does not idle the run.

After step 11: `/phase-complete`, then hand the branch to the CTO. The HACP delivery review (one
review page, deck, figures) through scribe-writer and the author's delivery sign-off (R11), then
the deposit — all after the build, each a separate ask. Publishing the Zenodo record and
submitting to arXiv stay the author's acts (A10, out of scope).
