# PVR draft: chipsim-transport-poc

The /define page for `chipsim-transport-poc`: 1 questions, 0 decided, 1 not decided. The ledger is [questions.jsonl](https://github.com/supmo668/bioFM/blob/main/workstreams/chipsim-transport-poc/define/questions.jsonl).

## Readback

- Vision: A rugged proof-of-concept simulation sandbox — drug-in + barrier parameters → transport outcome — with a large biological model supplying occupancy/affinity and a named non-LBM fallback, its transport leg trained on public Caco-2 interaction data; it earns a meaningful publication or states a defensible null finding.
- For: matthew-mo (board), the ChipSim programme (pivot from the landed negative-result pre-print, HACA-158).
- In: a trained/evaluated transport surrogate on citable Caco-2 data; the LBM arm vs its named fallback (the delta); a honest verdict including "null"; publishable PoC evidence.
- Out: wet-lab work; lung chip-record curation (none exists); any agent-written biological number; production-scale dynamics.
- Found by: experiment (learning) — the brief asks to "train the in-silico large biological model based 'transport'", so a learned model is the likely route.
- Could not read: none.

## Decision flow

```mermaid
flowchart TD
  classDef df-open fill:#fef3c7,stroke:#d97706,color:#78350f
  classDef df-recommended fill:#dbeafe,stroke:#2563eb,stroke-width:3px,color:#1e3a8a
  q1["open: Q1 Which framing<br/>should the<br/>chipsim-transport-poc<br/>proof-of-concept take?"]:::df-open
  q1s["recommended: A:<br/>passive-permeability<br/>surrogate (buildable now)"]:::df-recommended
  r_R1["R1"]
  r_R2["R2"]
  r_R3["R3"]
  q1 -->|recommends| q1s
  q1 -->|blocks| r_R1
  q1 -->|blocks| r_R2
  q1 -->|blocks| r_R3
```
*Legend:* amber **open** · blue, 3 px border **recommended** · plain box: a requirement id of the PVR. Arrows mean "recommends", "blocks" or "follows", as each is labelled.
<!-- diagram-inspected: no -->

## Questions

### Q1. Which framing should the chipsim-transport-poc proof-of-concept take?

- What happened: A dataset survey (researcher, 2026-12-18) found the pivot feasible-with-caveats: TDC Caco2_Wang (~906 drugs, single scalar permeability) and TDC Pgp (~1,212, binary efflux flag) are directly ingestible and citable; the paired bidirectional permeability and efflux ratios a literal dynamic model wants live in ChEMBL and supplementary tables and need human curation; and all of it is intestinal Caco-2, not the lung barrier the parent programme targets.
- Step: Stage A — divergent framings
- Background: The clean public data (passive scalar permeability + an efflux flag) underdetermines a literal time-resolved transport model. The richer directional/kinetic data reintroduces the human-curation-of-biological-numbers blocker that deferred this target in the first place. 'Multi-molecular dynamic simulation' is itself ambiguous: it could mean literal molecular-dynamics of multiple molecules, or a dynamic (time-evolving) transport sandbox over a learned surrogate. The parent ChipSim programme points to the latter; we must not assume.
- Why asked: The framing fixes the data corpus, the feasibility, the spend, and whether a null finding counts as the deliverable — everything downstream in the PVR, the experiment record and the build depends on it, and the choice is the board's to make.
- Choices:
  - a) A: passive-permeability surrogate (buildable now): Train/evaluate an LBM-driven surrogate on TDC Caco2_Wang + TDC Pgp; a dynamic transport sandbox runs over the learned surrogate; Boltz-2 is the LBM arm, a physicochemical model the named non-LBM fallback; report the LBM-vs-fallback delta with the intestinal->lung gap stated as a limit. Buildable now, no agent-written biological numbers, publishable whether positive or null. Does NOT deliver literal multi-body molecular dynamics.
  - b) B: bidirectional/kinetic model (curation-heavy): Pursue directional Papp (A->B / B->A) and efflux ratios from ChEMBL + supplementary tables to match the literal 'dynamic simulation'. Needs human curation and a principal to ratify biological numbers, reintroducing the deferral blocker; slower, higher spend, gated on human data work.
  - c) C: null-validation-first: Run A strictly as a method-validation study whose primary deliverable is the verdict 'does an LBM-driven transport surrogate beat its fallback on Caco-2 - yes/no/inconclusive', framed so a null is the contribution. Lowest over-claim risk; the sandbox is a means to the verdict, not the headline.
- Suggested: A: passive-permeability surrogate (buildable now)
- Risk: If by 'multi-molecular dynamic simulation' the board means literal molecular dynamics, option A under-delivers and only B (or a different scope) fits; the board should correct the interpretation on this card if so. A also carries the off-tissue (intestinal->lung) transfer risk, which must be stated as a limitation, not claimed away.
- Status: open, owed by matthew-mo

Source: [questions.jsonl#Q1](https://github.com/supmo668/bioFM/blob/main/workstreams/chipsim-transport-poc/define/questions.jsonl#Q1)

## Open questions

- Q1. Which framing should the chipsim-transport-poc proof-of-concept take? · Owner: matthew-mo · Blocks: R1, R2, R3
