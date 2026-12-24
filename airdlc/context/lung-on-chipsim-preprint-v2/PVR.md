# PVR — lung-on-chipsim pre-print, version 2: rigor revision and extension experiments (HACA-493)

Workstream `lung-on-chipsim-preprint-v2` · branch `lung-on-chipsim-preprint-v2` (cut from
`lung-on-chipsim-preprint` @ `0242840`) · written 2026-12-15 by the CTO. Status: **revised after the principal's change of 2026-12-16, not approved.**
The principal answered the card on 2026-12-16 (`e2b7ee75-52df-4011-b878-3635875abe28` on HACA-493): Q5 yes; Q4 left
unanswered, taken as the suggested choice and listed as assumption A11. The first final approval
(`ebdc3ae1-8090-49de-8057-67e6a0fd7ca4`) was rejected the same day with a change (approvals row 9): the use of AI
tools is described, not formalised, and the paper is the author's professional work. This revision applies it.
The final approval is a person's.

## Human input

- 2026-12-15, HACA-158 comment, verbatim: "before submission to arXiv, try submitting towards intermediate
  non-peer reviewed source such as Zenodo / Figshare ...etc . Criticallly refine or strategize pathways of
  improving the scientific rigor of the findings, extensions or additional experiments worth to be carried out"
- 2026-12-15, HACA-493 description: the candidate work E1 to E5 and the reporting fixes, and the constraints
  that stand: "no coding agent authors a biological value; verdicts are the principal's; one blueprint review
  before any build."
- 2026-12-16, HACA-493 card `e2b7ee75`, Q5 (ratify a parameter file so the simulator sweep can run), verbatim:
  "Yes: agents draft the ranges, I copy the file into place" (approvals row 7). Q4 (second adjudicator) was
  left without an answer.
- 2026-12-16, HACA-493 card `ebdc3ae1`, rejection of the final approval, verbatim: "De-formalize the AI usage.
  it's meant as performative & descriptive only. Keep the assignment professional , optimally suited for my
  candidacy with key decisions & review made by me" (approvals row 9).
- Requested by: matthew-mo
- Engineering owner: matthew-mo

Rulings inherited from version 1 and not reopened (`workstreams/lung-on-chipsim-preprint/approvals.md`):
the literature-only result (3 yes, 0 no, 23 unknown) is kept beside the combined one (4, 2, 20; row 6);
the OCT1 pass is exploratory; the roster stays at 26. The version 1 ruling that unratified material is
labelled in place now holds for drafts only: the deposited version 2 is signed off by the author and carries
no such label (A13).

## Agent assumptions

Each is a claim the principal can reject on the define page or at the final approval.

- **A1. Found by: experiment (other)** — the brief asks "Does the protocol find a 'no' at all?": the answer
  comes from a run, and nothing is trained.
- **A2. Width (Q1).** Version 2 is the reporting fixes plus four experiments: the control run, the source
  sweep, the uncertainty analysis and the simulator sweep. The fifth candidate, the seeded-fault evaluation
  of the paper's checks, left version 2 by the principal's change (Q6, approvals row 9). Reporting fixes
  alone lost: they leave the main doubt (can the search find a negative) open. Waiting for a second
  adjudicator and a lab assay lost: neither is arranged, so there is no date.
- **A3. The analysis plan is fixed before any run (Q2).** One dated commit holds every version 2 analysis, its
  rule and whether it is confirmatory or exploratory. Nothing version 2 adds is called pre-registered: a
  planned confirmatory analysis is labelled "added after version 1", everything else "exploratory" (R9).
- **A4. Agents draft, the principal rules (Q3).** Control compounds and swept values are drafted by agents only
  as verbatim quotes with a named source; controls come only from statements a regulator published. A drafted
  value is labelled drafted until the principal rules it. The one exception is the simulator's assumed ranges
  (Q5): they are not quotes; each carries a stated width and the label "assumed", and is ratified when the
  principal copies the parameter file into place.
- **A5. Version 2 builds on version 1.** The build starts after version 1 has landed (HACA-413, HACA-414) so
  the two do not edit the same files at once. Define and design proceed now.
- **A6. Version 2 lifts two version 1 limits, and only these:** "0 new sources" and "no new adjudication".
  `configs/pgp_adjudication.csv` changes only by a ruling of the principal; the version 1 verdicts are kept as
  a dated snapshot so both can be compared.
- **A7. The lab assay (bidirectional transport in a lung epithelial model) is not in version 2.** The paper
  names it as the experiment that would give an on-tissue verdict.
- **A8. The control set has at least 10 established substrates and 10 established non-substrates**, none on
  the roster. With 10 negatives, finding none would bound the search's detection rate for a negative below
  about 28% (95% Wilson upper bound for 0 of 10). Whether 10 non-substrates with a regulator statement exist is
  not yet known: design counts them, and with fewer the paper reports the count reached and makes no claim
  that the search was calibrated for negatives (R2).
- **A9. The FDA review documents stay readable** through the corpus used on 2026-12-08 (approvals row 6);
  checked at design. A source that cannot be read is reported as unread.
- **A10. Deposit.** Version 2 is a new version in the Zenodo record family of HACA-492. Publishing a record
  and submitting to arXiv stay the principal's acts.

- **A11. No second adjudicator in version 2 (Q4).** The principal answered the card without choosing on Q4, and
  no second person is named anywhere in the project. Version 2 states one adjudicator as a limitation and ships
  the blinded packet (R8) so a second reader can be added in a later version. Naming a second adjudicator
  lost: version 2 would wait, with no date, for a person who is not arranged (approvals row 8).

- **A12. "De-formalize the AI usage" (Q6) is read as three things.** The paper makes no claim and reports no
  result about the AI workflow; the title, abstract and section headings do not name it; one short statement
  says what the tools were used for. The seeded-fault evaluation is therefore not built. The working rule
  that no coding agent writes a biological value stays a rule of the project, not a subject of the paper.
- **A13. "Professional, with key decisions and review made by me" (Q7, approvals row 10).** Version 2 is a
  single-author manuscript in standard form. Each key decision (the analysis-plan thresholds, each control,
  each verdict change, each audit verdict and each OCT1 verdict carried from version 1, the simulator
  parameter file, the title, the final text) is recorded as the author's.
  The deposit bundle is built only after the author's sign-off of the final text, and then carries no draft
  or ratification notice. The candidacy is not named anywhere on record; these requirements do not depend
  on which it is. Asking first lost: it delays the approval for an answer that changes emphasis, not scope.

## Vision

A sceptical referee reads version 2 and can test its main claim instead of trusting it. The claim of version 1
is that a pre-registered P-glycoprotein grouping over 26 inhaled compounds is mostly unknown in the published
record. Version 2 shows how the search was done, whether that search finds a "no" when one exists, how wide
the uncertainty on each proportion is, and whether the grouping would even be detectable on a chip at
inhaled concentrations. Where the answer weakens the claim, the paper says so.

The paper is the author's own professional work: a single-author evidence study in standard form, in which
the author made every key decision and reviewed the final text. AI tools assisted; the paper says so in one
short statement and claims nothing about them.

The claim stays about the literature and the regulatory record. It is not a claim about P-gp in the lung,
and not a claim about a method of working with AI.

## Goals & success metrics

The delivery is reviewed once, against these.

1. The search is reproducible from the paper: 26 of 26 roster rows have a flow record (sources, query, date, hits, screened, read, verdict). (R4)
2. The search is shown able or unable to find a negative: a detection rate with a 95% interval for both control classes, on at least 10 ratified controls each, scored without the class shown to the search and compared with a minimum rate fixed in advance. (R2)
3. Every structured source was checked for every row: a 26-row coverage table with no empty cell (each cell is found, not found, or unread with the reason). (R3)
4. No proportion appears without its interval, and the paper states the smallest departure the 4 versus 2 contrast could detect, with no power figure computed from the observed counts: 100% of proportions in the results carry a 95% interval. (R5)
5. The use of AI tools is described once and not formalised: 1 statement of at most 150 words; 0 results, claims or title words about the AI workflow. (R7)
6. One sweep configuration of the simulator is run, under assumed values the principal ratified, and the result is a detectability map, not a prediction; until the principal has copied the parameter file into place the sweep refuses and the paper keeps "nothing was run". (R6)
7. Every result is labelled by when its rule was fixed: 0 unlabelled results; the plan commit is pushed before any version 2 run and every plan entry predates its result. (R1, R9)
8. Every value is sourced and every verdict is the author's: 100% of new values carry a verbatim quote and source, and every verdict change carries the author's ruling; assumed simulator ranges are labelled "assumed" with their width. (R2, R3, R6, R10)
9. A second reader can be added without rework: a blinded packet for all 26 rows exists, and the limitations state that all verdicts are one person's. (R8)
10. Version 2 is depositable: the bundle builds in CI, 100% of the version 1 checks on numbers, citations and forbidden content still pass, and a change list against version 1 ships with it. (R10)

11. The key decisions and the final review are the author's: 100% of the listed key decisions carry the author's dated ruling, and the deposit bundle is built only after the author's sign-off of the final text. (R11)

## Out of scope

- Any biological value written by an agent; any verdict not ruled by the principal.
- Lab work of any kind; recruiting a second adjudicator.
- Any evaluation, measurement or claim about the AI workflow, including the seeded-fault evaluation (Q6).
- Fitting or evaluating a model; any simulator run beyond the sensitivity sweep; new chip records.
- Extending the roster beyond 26 or repairing the two wrong-source rows (they stay disclosed defects).
- Further OCT1 work.
- Publishing the Zenodo record; submitting to arXiv; choosing a journal.

## Constraints

- No coding agent authors a biological value. A drafted value is a verbatim quote with its source. This is a
  working rule of the project; the paper does not present it as a method or a finding.
- The paper does not name an AI tool or a coding agent outside its one statement of AI assistance.
- No agent creates `configs/theta_priors.yaml` or `configs/assumptions.yaml`; a person copies the file into place.
- No InChIKey, DrugBank accession or DrugBank record content in the paper; no `claude.ai` artifact URL.
- A source that returns 403 or cannot be read is reported as unread, never worked around.
- Hash-covered evidence under `workstreams/lung-on-chipsim/qgr/` and `workstreams/lung-on-chipsim/paper/` is unchanged.
- One blueprint review before any build. The PDF is built in CI (no TeX toolchain on dev machines).
- Version 1's checks on derived numbers, citations in evidence and forbidden content keep passing. Its label checks for the ratification notice and the agent wording are replaced by R7 and R11.

## Inputs held / missing

| Input | Kind | Named in | Status | Where held / gate | Needed by |
|---|---|---|---|---|---|
| Version 1 manuscript, checks and generators | data | HACA-493 description ("the pre-print") | held | branch `lung-on-chipsim-preprint` @ `0242840`, `projects/lung-on-chipsim/paper` (not yet landed) | R1 to R11 |
| The author's sign-off of the final text | account | HACA-493 card `ebdc3ae1` ("review made by me") | owner-only, agreed | gate: interaction `ebdc3ae1-8090-49de-8057-67e6a0fd7ca4` on HACA-493, the principal's own condition (approvals row 9); given at the delivery review | R11 |
| The record of the P-gp search | data | HACA-493 ("the recorded search protocol") | held | `workstreams/lung-on-chipsim/approvals.md` rows 53, 89, 97; the evidence-assembly ledger on `origin/lung-on-chipsim-staging`. Recorded as narrative, not as a protocol: see Open questions | R2, R4 |
| Tracked verdicts and roster | data | HACA-493 ("all 26 rows") | held | `projects/lung-on-chipsim/configs/pgp_adjudication.csv`, `poc_compounds.yaml` | R3, R5, R8 |
| Product labels, EMA and PMDA reviews, public assay databases | api | HACA-493 (E2) | held | public sources, no credential | R2, R3 |
| FDA review documents | data | approvals row 6 of version 1 | held | the corpus used on 2026-12-08 (A9) | R3 |
| Simulator | cli | HACA-493 (E5) | held | `projects/lung-on-chipsim/chipsim` | R6 |
| Ratified parameter file for the simulator | data | HACA-493 (E5, "assumed-class parameters only") | owner-only, agreed, not yet placed | gate: Q5, interaction `e2b7ee75-52df-4011-b878-3635875abe28` on HACA-493, answered yes (approvals row 7). Agents draft the ranges during the build; the principal copies the file into place | R6 |
| A second independent adjudicator | account | HACA-493 ("Needs a person") | waived (assumed, open until the final approval) | gate: Q4, interaction `e2b7ee75-52df-4011-b878-3635875abe28` on HACA-493, answered without a choice; assumed none (A11, approvals row 8) | none (R8 ships the packet without one) |
| Zenodo token and publishing script | credential | HACA-158 comment of 2026-12-15 | held | company secret, used by HACA-492 | none (R10 builds the bundle; publishing is the principal's act) |
| A lung epithelial transport assay | environment | HACA-493 ("Needs a person or a lab") | waived | out of version 2 (A7); named in the paper as future work | none |

## Requirements

Terms used below. The **principal** is the author of record; text that reaches the paper says "author". A **control** is a compound, not on the roster, whose P-gp class (substrate or non-substrate)
a regulator has stated and the principal has ruled. A control is **detected** when the search protocol, run
without its class, returns the verdict that matches its class. The three **result labels** are exclusive:
"pre-registered" is the version 1 literature-only primary result and nothing else; "added after version 1" is
an analysis marked confirmatory in the analysis-plan commit and not amended after its result existed;
"exploratory" is everything else.

### R1: Analysis plan fixed before any run
Story: As a referee, I want every version 2 analysis and its rule written down before its result exists, so that I can tell a confirmatory result from one found afterwards.
Acceptance:
- Given the repository history, when the plan check runs, then it shows the analysis-plan commit is older than every version 2 result file.
- Given a version 2 result file committed before the analysis-plan commit, when the plan check runs, then it fails and names the file.
- Given a result with no entry in the analysis plan, when the plan check runs, then it fails and names the result.
- Given a plan entry introduced by a commit that is not older than its result, when the paper is built, then that result is printed with the label "exploratory".
- Given the analysis plan, when it is read, then it states the control inclusion rule, the minimum detection rate for the control run, the test for the yes versus no contrast, the simulator's detection threshold and range rule, and the AI term list for the paper check (R7).
- Given the remote repository, when the plan check runs, then it fails if the analysis-plan commit was not pushed before the first version 2 result was committed.
- Given a plan entry amended after its result existed, when the paper is built, then that result is printed with the label "exploratory".

### R2: Search calibration on control compounds
Story: As a referee, I want the search protocol run on compounds whose P-gp status is established, so that I know whether an empty "no" group reflects the literature or the search.
Acceptance:
- Given the control set, when it is read, then each control names its class (substrate or non-substrate), a verbatim quote and the regulator source the quote comes from.
- Given the control set, when the control check runs, then it fails if any control is on the 26-row roster or lacks the principal's ruling.
- Given the control run, when its record is read, then each control's search verdict was recorded before the control's class or regulator quote was made available to the run.
- Given the control run, when its record is read, then the regulator document a control's class was taken from is listed as excluded from that control's search.
- Given the control set, when the comparability table is generated, then it shows each control's publication count and approval year beside the same two figures for the 26 roster rows.
- Given a control, when it is scored, then it counts as detected only if its search verdict matches its class, and a verdict of "unknown" counts as not detected.
- Given a control whose search verdict is the opposite of its class, when the report is generated, then it is listed separately as a misclassification.
- Given the ratified controls, when the search protocol is run on them, then the report gives, for each class, one detection rate on the literature-only sources and one on all sources, each with a 95% Wilson interval named as such.
- Given a non-substrate detection rate whose interval's lower limit is below the minimum fixed in the analysis plan, when the paper is built, then the results state that the search is not shown to find a negative.
- Given a non-substrate detection rate whose interval's upper limit is below that minimum, when the paper is built, then the results state that the search is shown unable to find a negative.
- Given the control-run results, when they are read, then they state that a rate measured on well-studied controls is an upper limit for the sparsely studied roster.
- Given fewer than 10 ratified controls in a class, when the paper is built, then the results state the count and the bound it supports, and say the planned 10 were not reached.
- Given the control-run section, when it is read, then it states that well-known controls limit the blinding.
- Given fewer than 20 of the 26 roster searches logged at the time (R4), when the paper is built, then the abstract calls the control run a calibration of a reconstructed protocol and no sentence says the version 1 search was calibrated.

### R3: Structured-source sweep with a coverage table
Story: As a referee, I want every roster row checked against product labels, regulator reviews and public assay databases, so that "unknown" means no source said anything, not that no one looked.
Acceptance:
- Given the sweep, when the coverage table is generated, then it has 26 rows and one column per source class, and every cell is "found", "not found" or "unread" with a reason.
- Given a "found" cell, when it is opened, then it gives a verbatim quote, the source identifier and the assay system the statement was made in.
- Given a "not found" cell, when it is opened, then it gives the lookup or query used and its date.
- Given a drafted value the principal has not ruled, when the paper is built, then no verdict count includes it.
- Given a verdict changed by the principal's ruling, when the results are rendered, then the version 1 count and the version 2 count are both shown and the change is labelled as made after version 1.
- Given a tracked verdict that differs from the version 1 snapshot with no matching ruling of the principal on record, when the provenance check runs, then it fails and names the row.
- Given the repository, when the provenance check runs, then it confirms a dated snapshot of the version 1 verdicts exists and is identical to version 1's verdict file.
- Given one of the two wrong-source rows, when the sweep finds a statement for it, then the cell is shown, the row keeps its "wrong-source defect" label and its verdict is unchanged.

### R4: Search protocol and flow counts
Story: As a reader, I want the databases, query strings, dates and screened counts for each compound, so that I can repeat the search.
Acceptance:
- Given the paper, when the methods are read, then they name each database, the query template, the search dates and the rule for reading a hit.
- Given the flow table, when it is generated, then each of the 26 rows shows the sources searched, the query string, the search date, hits, screened, read in full and the resulting verdict.
- Given a search step that was reconstructed from the record and not logged at the time, when it is printed, then it is labelled "reconstructed".
- Given the flow table, when the methods are built, then they state how many of the 26 rows are reconstructed.
- Given the roster selection, when the flow figure is generated, then it shows the size of the candidate set, each exclusion step with its count, and the 26 selected.
- Given an exclusion count that is not on record, when the flow figure is generated, then that step is labelled "reconstructed".

### R5: Uncertainty, power and approval era
Story: As a referee, I want intervals on every proportion and a statement of what the contrast can detect, so that I do not read a small count as a finding.
Acceptance:
- Given a proportion in the results with no 95% interval beside it, when the paper check runs, then it fails and names the line.
- Given the contrast between the 4 "yes" and the 2 "no" verdicts of the combined result (two cells of one count over the same 26 rows), when the power section is read, then it names the test fixed in the analysis plan, the two-sided 0.05 level and the smallest departure that test can detect at 80% power with this many ruled rows.
- Given that contrast, when the power section is read, then it calls the contrast informative only if the observed departure is at least that smallest detectable departure.
- Given the power section, when the paper check runs, then it fails if a power figure computed from the observed counts is reported.
- Given the roster's approval years (each a cited value), when the era analysis runs, then it reports the unknown rate by approval era with intervals and is labelled "exploratory".

### R6: Simulator sensitivity sweep
Story: As a reader, I want to know whether a P-gp grouping would be detectable on a chip at inhaled concentrations, so that I can judge whether the grouping question is worth a lab experiment.
Acceptance:
- Given no parameter file put in place by the principal, when the sweep command runs, then it exits with an error and writes no result file.
- Given no sweep result, when the paper is built, then it keeps the statement that no simulation was run.
- Given a parameter file in which an assumed range has no stated width, when the sweep command runs, then it refuses and names the parameter.
- Given the ratified parameter file, when the sweep command runs twice, then the two result files are identical.
- Given the sweep result, when the figure is generated, then it shows, across the assumed ranges, where the two groups differ by more than the detection threshold fixed in the analysis plan (R1).
- Given the sweep figure, when it is generated, then its caption or an adjacent table lists every assumed range with its width.
- Given the sweep section, when the label check runs, then it requires the words "assumed values" and "not a prediction" in the section's first paragraph.

### R7: A plain statement of AI assistance
Story: As the author, I want the use of AI tools stated once and plainly, so that the paper is read as my scientific work and not as a claim about a way of working with AI.
Acceptance:
- Given the paper, when the paper check runs, then it finds exactly one section headed "Use of AI tools" and at most 150 words under it.
- Given that statement, when it is read, then it says what the tools were used for.
- Given that statement, when it is read, then it says the author made every scientific decision and verdict, reviewed all content and is responsible for it.
- Given the title, the abstract or a section heading that holds a term from the AI term list fixed in the analysis plan, when the paper check runs, then it fails and names the line.
- Given a sentence outside that statement that holds a term from that list, when the paper check runs, then it fails and names the line.
- Given the name of the project's own software or a command in the methods or the availability section, when the paper check runs, then it passes.
- Given the results, tables and figures, when they are read, then none measures the AI workflow or the paper's automated checks.
- Given the title, abstract, introduction and results, when they are read, then no sentence presents the way of working, its validators or the build checks as a contribution or a finding.
- Given the methods, when they are read, then they describe each value's provenance in neutral terms: cited with a quote and source, derived by stated code, or assumed with a stated width.
- Given the version 2 title, when it is read, then it names the evidence finding only.

### R8: Blinded packet for a second adjudicator
Story: As the principal, I want a packet a second reader can rule from without seeing my verdicts, so that agreement can be measured when a second reader exists.
Acceptance:
- Given the evidence, when the packet command runs, then it writes one entry per roster row with the evidence quotes and sources.
- Given the packet, when the blinding check runs, then it fails if any entry holds a verdict, a ruling note or a verdict count.
- Given a test packet completed with known verdicts, when the agreement command runs, then it reports the raw agreement and Cohen's kappa with a 95% interval, and lists the rows that disagree.
- Given no second adjudicator, when the paper is built, then the limitations state that all verdicts are one person's.

### R9: Primary and post-hoc labels
Story: As a reader, I want each result marked by when its rule was fixed, so that I never take a later analysis for the pre-registered one.
Acceptance:
- Given the results, when the label check runs, then every result carries exactly one of "pre-registered", "added after version 1" or "exploratory".
- Given the abstract and the results, when they are read, then the literature-only result is named as the pre-registered primary result.
- Given the abstract and the results, when they are read, then the regulatory source is named as added afterwards.
- Given the verdict table, when it is generated, then each verdict row names the assay system and tissue its evidence was produced in.
- Given material the author has not yet reviewed, when a draft is built, then every place it appears is marked "draft" at that place.

### R10: Version 2 deposit bundle
Story: As the author of record, I want version 2 as a bundle with a change list against version 1, so that depositing it is one reviewed step.
Acceptance:
- Given the branch, when the packaging job runs in CI, then it produces the compiled PDF and the source bundle.
- Given version 2, when the version 1 checks for derived numbers, citations in evidence and forbidden content run, then all pass.
- Given a version 1 check that requires the ratification notice or the agent wording, when version 2 is built, then that check is replaced by the R7 and R11 checks and the change list names it.
- Given the bundle, when it is opened, then its change list names every number in the version 1 results that differs in version 2, with the reason.
- Given a new biological value with no quote, no source or no ruling, when the provenance check runs, then it fails and names the value.
- Given an assumed simulator range in the parameter file the principal put in place, when the provenance check runs, then it passes only if the range is labelled "assumed" and has a stated width.

### R11: The author's decisions and sign-off
Story: As the author of record, I want every key decision and the final review recorded as mine, so that the deposited paper is my own professional work.
Acceptance:
- Given the decision record, when it is generated, then it lists each key decision (each analysis-plan threshold, each control, each verdict change, each audit verdict and each OCT1 verdict carried from version 1, the simulator parameter file, the title, the final text) with the author's ruling and its date.
- Given a key decision with no ruling by the author, when the decision check runs, then it fails and names the decision.
- Given no recorded sign-off of the final text by the author, when the packaging job runs, then it produces a PDF marked "draft" on every page and no deposit bundle (R9's in-place marks are for working drafts; this mark is for any packaged PDF).
- Given a sign-off recorded against an earlier text than the one being packaged, when the packaging job runs, then it refuses and names the files that changed since the sign-off.
- Given the author's sign-off of the final text, when the packaging job runs, then the PDF carries no draft mark and no ratification notice.

## Open questions

- Reviewed on 2026-12-16 by two independent agent reviewers (scientific method; requirement quality). Their
  blocking findings are folded into R1 to R10: the control run is blinded, excludes each control's defining
  document and is compared with a minimum fixed in advance; the power statement names its test; each plan
  entry is dated against its own result. The seeded-fault findings no longer apply: that evaluation left
  version 2 (Q6). R7 and R11 as rewritten on 2026-12-16 were reviewed by one further agent reviewer the same day; its two
  blocking findings are folded in: no sentence may present the way of working as a contribution (R7), and
  the audit and OCT1 verdicts carried from version 1 are key decisions the author rules (R11).
- Numbers the analysis plan must fix before any run, and which this document does not set: the minimum
  detection rate for the control run, the simulator's detection threshold and the AI term list for the paper
  check (R7). Design proposes them; the
  author decides them at the blueprint review (R11).
- The version 2 title. Design proposes two or three without the method clause; the author chooses (R11).
- The candidacy the paper supports is not named on record (A13). If it calls for a particular emphasis, the
  principal says so at this approval or at the blueprint review.

- Q5 is decided by the principal: yes (approvals row 7). Q4 was left unanswered and stands as assumption A11:
  no second adjudicator in version 2. Rejecting A11 at the final approval makes version 2 wait for that
  person's 26 rulings.
- The search was recorded as rulings and ledger text, not as a protocol. How many of the 26 searches have
  their exact query strings and hit counts on record is not yet counted; design counts it, and R4 labels
  the rest "reconstructed". If most are reconstructed, the control run (R2) tests the reconstructed protocol
  and the paper says so.
- A1 to A13 above, each open until the final approval.
- Research: none commissioned. The open facts (query coverage, source access) are counted at design from
  the project's own record.
