# PVR draft: lung-on-chipsim-preprint-v2

<!-- review-pdf: define.pdf -->
> **PDF:** define.pdf (attached) · **Markdown source:** [define.md](https://github.com/supmo668/bioFM/blob/lung-on-chipsim-preprint-v2/workstreams/lung-on-chipsim-preprint-v2/review/define.md)

The /define page for `lung-on-chipsim-preprint-v2`: 5 questions, 3 decided, 2 not decided. The ledger is [questions.jsonl](https://github.com/supmo668/bioFM/blob/main/workstreams/lung-on-chipsim-preprint-v2/define/questions.jsonl).

## Readback

- Vision: Version 2 of the lung-on-chipsim pre-print makes its main claim testable: a reader can see how the search was done, whether it can find a "no" at all, how uncertain each proportion is, and how well the paper's own checks catch a planted error.
- For: The principal (author of record) and a sceptical referee reading the deposit before arXiv.
- In: A written search protocol with flow counts; a control-compound run of that protocol; a sweep of product labels, EMA and PMDA reviews and public assay databases over all 26 rows; intervals and power; seeded-fault detection rates; a simulator sensitivity sweep; primary versus post-hoc labels; assay system per verdict; roster selection flow.
- Out: Any biological value written by an agent; any verdict not ruled by the principal; lab work; recruiting a second adjudicator; submitting to arXiv; publishing the Zenodo record.
- Found by: experiment (other) — "Run the recorded search protocol on control compounds ... Does the protocol find a "no" at all?"
- Could not read: none

## Decision flow: overview

```mermaid
flowchart TD
  s1["Stage A: framing: 1<br/>questions, 0 not decided"]
  s2["Stage A: method: 2<br/>questions, 0 not decided"]
  s3["Stage A2: inputs: 2<br/>questions, 2 not decided"]
  s1 -->|then| s2
  s2 -->|then| s3
```
Arrows mean "then": the order of the steps.
<!-- diagram-inspected: yes -->

### Stage A: framing

```mermaid
flowchart TD
  classDef df-decided fill:#dcfce7,stroke:#16a34a,color:#14532d
  q1["decided: Q1 How wide is<br/>version 2? — answer:<br/>Reporting fixes plus the<br/>five agent-run …"]:::df-decided
  r_R1["R1"]
  r_R2["R2"]
  r_R3["R3"]
  r_R4["R4"]
  r_R5["R5"]
  r_R6["R6"]
  r_R7["R7"]
  r_R8["R8"]
  r_R9["R9"]
  q1 -->|blocks| r_R1
  q1 -->|blocks| r_R2
  q1 -->|blocks| r_R3
  q1 -->|blocks| r_R4
  q1 -->|blocks| r_R5
  q1 -->|blocks| r_R6
  q1 -->|blocks| r_R7
  q1 -->|blocks| r_R8
  q1 -->|blocks| r_R9
```
*Legend:* green **decided** · plain box: a requirement id of the PVR. Arrows mean "recommends", "blocks" or "follows", as each is labelled.
<!-- diagram-inspected: yes -->

### Stage A: method

```mermaid
flowchart TD
  classDef df-decided fill:#dcfce7,stroke:#16a34a,color:#14532d
  q2["decided: Q2 When is the<br/>version 2 analysis plan<br/>fixed? — answer: Fixed in a<br/>dated commit …"]:::df-decided
  q3["decided: Q3 Who supplies the<br/>control set and the swept<br/>values? — answer: Agents<br/>draft …"]:::df-decided
  r_R1["R1"]
  r_R3["R3"]
  r_R5["R5"]
  r_R2["R2"]
  q2 -->|blocks| r_R1
  q2 -->|blocks| r_R3
  q2 -->|blocks| r_R5
  q3 -->|blocks| r_R2
  q3 -->|blocks| r_R3
```
*Legend:* green **decided** · plain box: a requirement id of the PVR. Arrows mean "recommends", "blocks" or "follows", as each is labelled.
<!-- diagram-inspected: yes -->

### Stage A2: inputs

```mermaid
flowchart TD
  classDef df-open fill:#fef3c7,stroke:#d97706,color:#78350f
  classDef df-recommended fill:#dbeafe,stroke:#2563eb,stroke-width:3px,color:#1e3a8a
  q4["open: Q4 Is there a second<br/>adjudicator for version 2?"]:::df-open
  q5["open: Q5 Will you ratify a<br/>parameter file so the<br/>simulator sweep can run in<br/>version 2?"]:::df-open
  q4s["recommended: No second<br/>adjudicator in version 2"]:::df-recommended
  q5s["recommended: Yes: agents<br/>draft the ranges, I copy the<br/>file into place"]:::df-recommended
  r_R8["R8"]
  r_R6["R6"]
  q4 -->|recommends| q4s
  q4 -->|blocks| r_R8
  q5 -->|recommends| q5s
  q5 -->|blocks| r_R6
```
*Legend:* amber **open** · blue, 3 px border **recommended** · plain box: a requirement id of the PVR. Arrows mean "recommends", "blocks" or "follows", as each is labelled.
<!-- diagram-inspected: yes -->

## Questions

### Q1. How wide is version 2?

- What happened: The board asked on 2026-12-15 for a critical rigor revision of the pre-print and for the experiments worth running, before arXiv.
- Step: Stage A: framing
- Background: The critique on HACA-158 lists nine weak points and seven candidate experiments. Five can be run by agents, one needs a second person, one needs a lab.
- Why asked: The width sets what the delivery is reviewed against, and later scope opens a new ticket.
- Choices:
  - a) Reporting fixes only: Fast, but the central doubt stays: nothing shows the search can find a negative.
  - b) Reporting fixes plus the five agent-run experiments: Answers the critique points agents can answer; the second adjudicator and the lab assay are named as work for a person.
  - c) Wait for a second adjudicator and a lab assay: Strongest paper, but no date: neither is arranged.
- Suggested: Reporting fixes plus the five agent-run experiments
- Risk: Five experiments in one version is a larger build; each is a separate requirement so one can fail without sinking the others.
- Status: decided, Reporting fixes plus the five agent-run experiments (By: Agent · delegated)

Source: [questions.jsonl#Q1](https://github.com/supmo668/bioFM/blob/main/workstreams/lung-on-chipsim-preprint-v2/define/questions.jsonl#Q1)

### Q2. When is the version 2 analysis plan fixed?

- What happened: Version 1 added the FDA source after the literature result was known, which the critique calls post hoc.
- Step: Stage A: method
- Background: Version 2 adds more sources and more analyses after the results of version 1 are known. Without a plan fixed in advance, every version 2 result has the same weakness.
- Why asked: A result is only confirmatory if its rule was written before the result was seen.
- Choices:
  - a) Fixed in a dated commit before any version 2 run: Each analysis is confirmatory or exploratory by a rule a reader can check against the commit history.
  - b) Written alongside the runs: Less work, but every version 2 finding must be labelled post hoc.
- Suggested: Fixed in a dated commit before any version 2 run
- Risk: A plan fixed early may need an amendment; amendments are recorded beside the result they affect.
- Status: decided, Fixed in a dated commit before any version 2 run (By: Agent · delegated)

Source: [questions.jsonl#Q2](https://github.com/supmo668/bioFM/blob/main/workstreams/lung-on-chipsim-preprint-v2/define/questions.jsonl#Q2)

### Q3. Who supplies the control set and the swept values?

- What happened: The control run and the structured-source sweep both need biological statements: which control compounds are established substrates or non-substrates, and what each label or review says.
- Step: Stage A: method
- Background: The standing rule is that no coding agent authors a biological value and that verdicts are the principal's.
- Why asked: The control run is worthless if the controls were picked by the same agents whose search it tests.
- Choices:
  - a) Agents draft cited values with verbatim quotes; the principal rules: Controls come only from lists a regulator or consortium published; each swept value is a quote with its source; the principal rules each verdict in one batch.
  - b) The principal writes them unaided: Cleanest provenance, but weeks of manual reading for 26 rows and the controls.
- Suggested: Agents draft cited values with verbatim quotes; the principal rules
- Risk: The principal must rule one batch during the build; until then the drafted values are labelled drafted.
- Status: decided, Agents draft cited values with verbatim quotes; the principal rules (By: Agent · delegated)

Source: [questions.jsonl#Q3](https://github.com/supmo668/bioFM/blob/main/workstreams/lung-on-chipsim-preprint-v2/define/questions.jsonl#Q3)

### Q4. Is there a second adjudicator for version 2?

- What happened: The critique lists a second independent adjudicator as needed for an agreement statistic. No second person is named in the project.
- Step: Stage A2: inputs
- Background: All 26 verdicts were given by one person. A second reader is a person, not agent work. A lab assay is out of version 2 either way.
- Why asked: Only you can name a second person; without one the paper cannot report agreement between readers.
- Choices:
  - a) No second adjudicator in version 2: The paper states one adjudicator as a limitation. Version 2 ships a blinded adjudication packet (evidence per row, verdicts hidden) so a second reader can be added in a later version.
  - b) I will name a second adjudicator: Version 2 waits for that person to rule all 26 rows from the blinded packet, then reports agreement (Cohen kappa with its interval).
- Suggested: No second adjudicator in version 2
- Risk: A referee can still say the verdicts are one person's reading.
- Status: open, owed by matthew-mo

Source: [questions.jsonl#Q4](https://github.com/supmo668/bioFM/blob/main/workstreams/lung-on-chipsim-preprint-v2/define/questions.jsonl#Q4)

### Q5. Will you ratify a parameter file so the simulator sweep can run in version 2?

- What happened: The simulator sweep needs a parameter file. The code refuses to let an agent create configs/theta_priors.yaml: a person copies it into place, and that copy is the ratification.
- Step: Stage A2: inputs
- Background: A proposed priors file exists, agent-drafted from cited full texts on 2026-10-14, not ratified. The sweep also needs assumed ranges for the efflux terms, each with a stated width and no claim of being measured.
- Why asked: Only a person may put the parameter file in place; without it the simulator stays unrun.
- Choices:
  - a) Yes: agents draft the ranges, I copy the file into place: The sweep runs. The paper gains its first simulator result, labelled as a sensitivity result under assumed values, not a prediction.
  - b) No: leave the simulator unrun in version 2: The limitation that nothing was run stays. The sweep moves to a later version.
- Suggested: Yes: agents draft the ranges, I copy the file into place
- Risk: You must read the drafted ranges and copy one file during the build; an assumed range that is too narrow can make grouping look detectable when it is not, so the paper reports the ranges beside the result.
- Status: open, owed by matthew-mo

Source: [questions.jsonl#Q5](https://github.com/supmo668/bioFM/blob/main/workstreams/lung-on-chipsim-preprint-v2/define/questions.jsonl#Q5)

## Open questions

- Q4. Is there a second adjudicator for version 2? · Owner: matthew-mo · Blocks: R8
- Q5. Will you ratify a parameter file so the simulator sweep can run in version 2? · Owner: matthew-mo · Blocks: R6
