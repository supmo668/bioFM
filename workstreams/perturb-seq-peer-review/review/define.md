# PVR draft: perturb-seq-peer-review

The /define page for `perturb-seq-peer-review`: 1 questions, 0 decided, 1 not decided. The ledger is [questions.jsonl](https://github.com/supmo668/bioFM/blob/main/workstreams/perturb-seq-peer-review/define/questions.jsonl).

## Readback

- Vision: The Perturb-seq paper ("Does Multi-Agent Confidence Predict Task Difficulty, or Only React to It?", earlier titled "Does Agent Confidence Entropy Predict Task Difficulty?"; latest archive Zenodo 10.5281/zenodo.24519260, version 0.6.3) is reviewed once more for findings, rigor and wording, then submitted to a legitimate peer-reviewed journal or conference, with proof of the venue's peer review and editorial board kept on file.
- For: the author (Mang-yin Mo), who needs a peer-reviewed record of this work and a running record of its citations.
- In: an independent scientific and language review of version 0.6.3 and the fixes it finds; a ranked shortlist of legitimate peer-reviewed venues with evidence of their review process and editorial board; a submission package for the chosen venue; one preprint posting; a dated log of Google Scholar citation counts.
- Out: new experiments or a changed pre-registered outcome; paying a venue fee without the author's go; any venue with no verifiable peer review; pressing Submit for the author (a licence grant is the author's act); the "Caltech paper" until the author says which paper it is.
- Found by: specification — "review or refine the quality of the findings, & scientific rigor, language & wording on the latest Zenodo publication and publish it"
- Could not read: the "Caltech paper" (no file, link or title in the task, the repository or any company task); the outlets the author offered to recommend (not yet given).

## Decision flow

```mermaid
flowchart TD
  classDef df-open fill:#fef3c7,stroke:#d97706,color:#78350f
  classDef df-recommended fill:#dbeafe,stroke:#2563eb,stroke-width:3px,color:#1e3a8a
  q1["open: Q1 Which paper is the<br/>'Caltech paper', and should<br/>it be worked now?"]:::df-open
  q1s["recommended: Attach it"]:::df-recommended
  r_R6["R6"]
  q1 -->|recommends| q1s
  q1 -->|blocks| r_R6
```
*Legend:* amber **open** · blue, 3 px border **recommended** · plain box: a requirement id of the PVR. Arrows mean "recommends", "blocks" or "follows", as each is labelled.
<!-- diagram-inspected: yes -->

## Questions

### Q1. Which paper is the 'Caltech paper', and should it be worked now?

- What happened: The task names a 'Caltech paper' to keep pushing toward a peer-reviewed venue. No file, link or title for it is in the task, the repository or any company task.
- Step: Inputs and dependencies
- Background: The task also names the Perturb-seq paper (Zenodo 10.5281/zenodo.24519260), which is held in the repository and is the same work as the 'Agent Confidence Entropy paper' under its earlier title. Each paper gets its own ticket and its own requirements.
- Why asked: Without the manuscript nothing can be reviewed or matched to a venue, and the scope of this ticket has to be fixed before its requirements are approved.
- Choices:
  - a) Attach it: You attach the manuscript (or its link) and title to CONA-146. A separate ticket is opened for it with its own requirements; this ticket continues with the Perturb-seq paper in parallel.
  - b) Leave it out for now: This ticket covers only the Perturb-seq paper. The Caltech paper is not reviewed or submitted until you open a ticket for it.
  - c) It is the same paper: The 'Caltech paper' is the Perturb-seq paper; nothing else is needed and the affiliation on the manuscript is checked in the review.
- Suggested: Attach it
- Risk: If the manuscript is long or its data is not available, its ticket starts with a review of the text only.
- Status: open, owed by Mang-yin Mo (author)

Source: [questions.jsonl#Q1](https://github.com/supmo668/bioFM/blob/main/workstreams/perturb-seq-peer-review/define/questions.jsonl#Q1)

## Open questions

- Q1. Which paper is the 'Caltech paper', and should it be worked now? · Owner: Mang-yin Mo (author) · Blocks: R6
