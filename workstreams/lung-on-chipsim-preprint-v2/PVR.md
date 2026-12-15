# PVR — lung-on-chipsim pre-print, version 2: rigor revision and extension experiments (HACA-493)

Workstream `lung-on-chipsim-preprint-v2` · branch `lung-on-chipsim-preprint-v2` (cut from
`lung-on-chipsim-preprint` @ `0242840`) · written 2026-12-15 by the CTO. Status: **drafted, not approved.**
Two questions are with the principal (Q4, Q5; card `e2b7ee75-52df-4011-b878-3635875abe28` on HACA-493); the final approval is a person's.

## Human input

- 2026-12-15, HACA-158 comment, verbatim: "before submission to arXiv, try submitting towards intermediate
  non-peer reviewed source such as Zenodo / Figshare ...etc . Criticallly refine or strategize pathways of
  improving the scientific rigor of the findings, extensions or additional experiments worth to be carried out"
- 2026-12-15, HACA-493 description: the candidate work E1 to E5 and the reporting fixes, and the constraints
  that stand: "no coding agent authors a biological value; verdicts are the principal's; one blueprint review
  before any build."
- Requested by: matthew-mo
- Engineering owner: matthew-mo

Rulings inherited from version 1 and not reopened (`workstreams/lung-on-chipsim-preprint/approvals.md`):
the literature-only result (3 yes, 0 no, 23 unknown) is kept beside the combined one (4, 2, 20; row 6);
unratified material is labelled in place; the OCT1 pass is exploratory; the roster stays at 26.

## Agent assumptions

Each is a claim the principal can reject on the define page or at the final approval.

- **A1. Found by: experiment (other)** — the brief asks "Does the protocol find a 'no' at all?": the answer
  comes from a run, and nothing is trained.
- **A2. Width (Q1).** Version 2 is the reporting fixes plus the five agent-run experiments. Reporting fixes
  alone lost: they leave the main doubt (can the search find a negative) open. Waiting for a second
  adjudicator and a lab assay lost: neither is arranged, so there is no date.
- **A3. The analysis plan is fixed before any run (Q2).** One dated commit holds every version 2 analysis, its
  rule and whether it is confirmatory or exploratory. Everything version 2 adds is reported as added after
  version 1's results were known.
- **A4. Agents draft, the principal rules (Q3).** Control compounds and swept values are drafted by agents only
  as verbatim quotes with a named source; controls come only from statements a regulator published. A drafted
  value is labelled drafted until the principal rules it.
- **A5. Version 2 builds on version 1.** The build starts after version 1 has landed (HACA-413, HACA-414) so
  the two do not edit the same files at once. Define and design proceed now.
- **A6. Version 2 lifts two version 1 limits, and only these:** "0 new sources" and "no new adjudication".
  `configs/pgp_adjudication.csv` changes only by a ruling of the principal; the version 1 verdicts are kept as
  a dated snapshot so both can be compared.
- **A7. The lab assay (bidirectional transport in a lung epithelial model) is not in version 2.** The paper
  names it as the experiment that would give an on-tissue verdict.
- **A8. The control set has at least 10 established substrates and 10 established non-substrates**, none on
  the roster. With 10 negatives, finding none would bound the search's detection rate for a negative below
  about 28% (95% Wilson upper bound for 0 of 10). The plan states the final counts and what they can exclude.
- **A9. The FDA review documents stay readable** through the corpus used on 2026-12-08 (approvals row 6);
  checked at design. A source that cannot be read is reported as unread.
- **A10. Deposit.** Version 2 is a new version in the Zenodo record family of HACA-492. Publishing a record
  and submitting to arXiv stay the principal's acts.

## Vision

A sceptical referee reads version 2 and can test its main claim instead of trusting it. The claim of version 1
is that a pre-registered P-glycoprotein grouping over 26 inhaled compounds is mostly unknown in the published
record. Version 2 shows how the search was done, whether that search finds a "no" when one exists, how wide
the uncertainty on each proportion is, how often the paper's own checks catch a planted error, and whether
the grouping would even be detectable on a chip at inhaled concentrations. Where the answer weakens the
claim, the paper says so.

The claim stays about the literature, the regulatory record and the method. It is not a claim about P-gp in
the lung.

## Goals & success metrics

The delivery is reviewed once, against these.

1. The search is reproducible from the paper: 26 of 26 roster rows have a flow record (sources, query, date, hits, screened, read, verdict). (R4)
2. The search is shown able or unable to find a negative: a detection rate with a 95% interval for both control classes, on at least 10 controls each. (R2)
3. Every structured source was checked for every row: a 26-row coverage table with no empty cell (each cell is found, not found, or unread with the reason). (R3)
4. No proportion appears without its interval, and the paper states the smallest difference the 4 versus 2 contrast could detect: 100% of proportions in the results carry a 95% interval. (R5)
5. The method is measured, not described: a detection rate per fault class from at least 30 seeded faults over three classes. (R7)
6. The simulator is run once, under ratified assumed values only, and the result is a detectability map, not a prediction; or the paper keeps "nothing was run" if the principal declines the parameter file. (R6)
7. Every result is labelled by when its rule was fixed: 0 unlabelled results; the plan commit predates every version 2 run. (R1, R9)
8. No agent-authored biological value: 100% of new values carry a verbatim quote and source, and every verdict change carries the principal's ruling. (R2, R3, R10)
9. A second reader can be added without rework: a blinded packet for all 26 rows exists; agreement is reported if a second adjudicator rules. (R8)
10. Version 2 is depositable: the bundle builds in CI, every version 1 check still passes, and a change list against version 1 ships with it. (R10)

## Out of scope

- Any biological value written by an agent; any verdict not ruled by the principal.
- Lab work of any kind; recruiting a second adjudicator.
- Fitting or evaluating a model; any simulator run beyond the sensitivity sweep; new chip records.
- Extending the roster beyond 26 or repairing the two wrong-source rows (they stay disclosed defects).
- Further OCT1 work.
- Publishing the Zenodo record; submitting to arXiv; choosing a journal.

## Constraints

- No coding agent authors a biological value. A drafted value is a verbatim quote with its source.
- No agent creates `configs/theta_priors.yaml` or `configs/assumptions.yaml`; a person copies the file into place.
- No InChIKey, DrugBank accession or DrugBank record content in the paper; no `claude.ai` artifact URL.
- A source that returns 403 or cannot be read is reported as unread, never worked around.
- Hash-covered evidence under `workstreams/lung-on-chipsim/qgr/` and `workstreams/lung-on-chipsim/paper/` is unchanged.
- One blueprint review before any build. The PDF is built in CI (no TeX toolchain on dev machines).
- Version 1's checks (derived numbers, citations in evidence, forbidden content, labels) keep passing.

## Inputs held / missing

| Input | Kind | Named in | Status | Where held / gate | Needed by |
|---|---|---|---|---|---|
| Version 1 manuscript, checks and generators | data | HACA-493 description ("the pre-print") | held | branch `lung-on-chipsim-preprint` @ `0242840`, `projects/lung-on-chipsim/paper` (not yet landed) | R1 to R10 |
| The record of the P-gp search | data | HACA-493 ("the recorded search protocol") | held | `workstreams/lung-on-chipsim/approvals.md` rows 53, 89, 97; the evidence-assembly ledger on `origin/lung-on-chipsim-staging`. Recorded as narrative, not as a protocol: see Open questions | R2, R4 |
| Tracked verdicts and roster | data | HACA-493 ("all 26 rows") | held | `projects/lung-on-chipsim/configs/pgp_adjudication.csv`, `poc_compounds.yaml` | R3, R5, R8 |
| Product labels, EMA and PMDA reviews, public assay databases | api | HACA-493 (E2) | held | public sources, no credential | R2, R3 |
| FDA review documents | data | approvals row 6 of version 1 | held | the corpus used on 2026-12-08 (A9) | R3 |
| Simulator | cli | HACA-493 (E5) | held | `projects/lung-on-chipsim/chipsim` | R6 |
| Ratified parameter file for the simulator | data | HACA-493 (E5, "assumed-class parameters only") | owner-only | gate: Q5, interaction `e2b7ee75-52df-4011-b878-3635875abe28` on HACA-493 | R6 |
| A second independent adjudicator | account | HACA-493 ("Needs a person") | owner-only | gate: Q4, interaction `e2b7ee75-52df-4011-b878-3635875abe28` on HACA-493 | R8 |
| Zenodo token and publishing script | credential | HACA-158 comment of 2026-12-15 | held | company secret, used by HACA-492 | R10 |
| A lung epithelial transport assay | environment | HACA-493 ("Needs a person or a lab") | waived | out of version 2 (A7); named in the paper as future work | none |

## Requirements

### R1: Analysis plan fixed before any run
Story: As a referee, I want every version 2 analysis and its rule written down before its result exists, so that I can tell a confirmatory result from one found afterwards.
Acceptance:
- Given the repository history, when the plan check runs, then it shows the analysis-plan commit is older than every version 2 result file.
- Given a result with no entry in the analysis plan, when the plan check runs, then it fails and names the result.
- Given a plan entry amended after its result existed, when the paper is built, then that result is printed with the label "exploratory".

### R2: Search calibration on control compounds
Story: As a referee, I want the search protocol run on compounds whose P-gp status is established, so that I know whether an empty "no" group reflects the literature or the search.
Acceptance:
- Given the control set, when it is read, then each control names its class (substrate or non-substrate), a verbatim quote and the regulator source the quote comes from.
- Given the control set, when the control check runs, then it fails if any control is on the 26-row roster or lacks the principal's ruling.
- Given the ratified controls, when the search protocol is run on them, then the report gives the detection rate for each class with a 95% interval.
- Given a detection rate for non-substrates whose interval includes zero, when the paper is built, then the results state that the search cannot be shown to find a negative.

### R3: Structured-source sweep with a coverage table
Story: As a referee, I want every roster row checked against product labels, regulator reviews and public assay databases, so that "unknown" means no source said anything, not that no one looked.
Acceptance:
- Given the sweep, when the coverage table is generated, then it has 26 rows and one column per source class, and every cell is "found", "not found" or "unread" with a reason.
- Given a "found" cell, when it is opened, then it gives a verbatim quote, the source identifier and the assay system the statement was made in.
- Given a drafted value the principal has not ruled, when the paper is built, then no verdict count includes it.
- Given a verdict changed by the principal's ruling, when the results are rendered, then the version 1 count and the version 2 count are both shown and the change is labelled as made after version 1.

### R4: Search protocol and flow counts
Story: As a reader, I want the databases, query strings, dates and screened counts for each compound, so that I can repeat the search.
Acceptance:
- Given the paper, when the methods are read, then they name each database, the query template, the search dates and the rule for reading a hit.
- Given the flow table, when it is generated, then each of the 26 rows shows hits, screened, read in full and the resulting verdict.
- Given a search step that was reconstructed from the record and not logged at the time, when it is printed, then it is labelled "reconstructed".
- Given the roster selection, when the flow figure is generated, then it shows the size of the candidate set, each exclusion step with its count, and the 26 selected.

### R5: Uncertainty, power and approval era
Story: As a referee, I want intervals on every proportion and a statement of what the contrast can detect, so that I do not read a small count as a finding.
Acceptance:
- Given a proportion in the results, when the paper check runs without a 95% interval beside it, then it fails and names the line.
- Given the 4 versus 2 contrast, when the power section is read, then it states the smallest effect detectable at 80% power and says whether the contrast is informative.
- Given the roster's approval years (each a cited value), when the era analysis runs, then it reports the unknown rate by approval era with intervals and is labelled exploratory.

### R6: Simulator sensitivity sweep
Story: As a reader, I want to know whether a P-gp grouping would be detectable on a chip at inhaled concentrations, so that I can judge whether the grouping question is worth a lab experiment.
Acceptance:
- Given no ratified parameter file, when the sweep command runs, then it refuses and the paper keeps the statement that no simulation was run.
- Given the ratified parameter file, when the sweep command runs twice, then the two result files are identical.
- Given the sweep result, when the figure is generated, then it shows, across the assumed ranges, where the two groups differ by more than the stated detection threshold.
- Given the sweep section, when the label check runs, then it requires the words "assumed values" and "not a prediction" in the section's first paragraph.

### R7: Seeded-fault evaluation of the paper's checks
Story: As a referee, I want the detection rate of the paper's own checks measured on planted errors, so that the method is tested and not only described.
Acceptance:
- Given the fault set, when it is read, then it holds at least 30 faults over three classes: a fabricated DOI, a misattributed quote and a hand-typed number.
- Given the fault set, when the evaluation runs, then it reports for each class the number planted, the number caught and the rate with a 95% interval.
- Given a fault class the checks do not catch, when the paper is built, then the results name that class as undetected.
- Given the evaluation, when it finishes, then no planted fault remains in any tracked evidence file.

### R8: Blinded packet for a second adjudicator
Story: As the principal, I want a packet a second reader can rule from without seeing my verdicts, so that agreement can be measured when a second reader exists.
Acceptance:
- Given the evidence, when the packet command runs, then it writes one entry per roster row with the evidence quotes and sources and no verdict.
- Given a second adjudicator's completed packet, when the agreement command runs, then it reports Cohen's kappa with a 95% interval and the rows that disagree.
- Given no second adjudicator, when the paper is built, then the limitations state that all verdicts are one person's.

### R9: Primary and post-hoc labels
Story: As a reader, I want each result marked by when its rule was fixed, so that I never take a later analysis for the pre-registered one.
Acceptance:
- Given the results, when the label check runs, then every result carries one of "pre-registered", "added after version 1" or "exploratory".
- Given the abstract and the results, when they are read, then the literature-only result is named as the pre-registered primary result and the regulatory source as added afterwards.
- Given the verdict table, when it is generated, then each verdict row names the assay system and tissue its evidence was produced in.
- Given unratified material, when the paper is built, then it appears only in a labelled appendix.

### R10: Version 2 deposit bundle
Story: As the author of record, I want version 2 as a bundle with a change list against version 1, so that depositing it is one reviewed step.
Acceptance:
- Given the branch, when the packaging job runs in CI, then it produces the compiled PDF and the source bundle.
- Given version 2, when the version 1 checks run, then all pass.
- Given the bundle, when it is opened, then it contains a change list naming each claim that differs from version 1 and why.
- Given a new biological value with no quote, no source or no ruling, when the provenance check runs, then it fails and names the value.

## Open questions

- **Q4 (principal):** is there a second adjudicator for version 2? Suggested: no; ship the blinded packet.
- **Q5 (principal):** will you ratify a parameter file so the simulator sweep can run? Suggested: yes.
- The search was recorded as rulings and ledger text, not as a protocol. How many of the 26 searches have
  their exact query strings and hit counts on record is not yet counted; design counts it, and R4 labels
  the rest "reconstructed". If most are reconstructed, the control run (R2) tests the reconstructed protocol
  and the paper says so.
- A1 to A10 above, each open until the final approval.
- Research: none commissioned. The open facts (query coverage, source access) are counted at design from
  the project's own record.
