# A&D — lung-on-chipsim pre-print, version 2 (HACA-540 / HACA-493)

Workstream `lung-on-chipsim-preprint-v2` · branch `lung-on-chipsim-preprint-v2` (cut from
`lung-on-chipsim-preprint` @ `0242840`) · written 2026-12-16 by the worktree agent from
[`PVR.md`](PVR.md) (approved, approvals row 11). Status: **drafted for the blueprint review**.
Design lane only; no feature code, no run of any experiment, no paper prose beyond the outline in
§7. The build waits for the blueprint review and for version 1 to land (A5).

This document states no biological value. Every quantity is named by its source or its manifest
key; a value reaches the build only as a verbatim quote with a named source the author rules, from
a tracked ratified file, or (for the simulator's assumed ranges) from a parameter file a person
copies into place. The one count this document does assert — how many of the 26 search rows are
logged versus reconstructed — is counted from the project's own record (§5), not a biological
value. No threshold below is stated as decided: the numbers the analysis plan must fix are
**proposed** in §9 for the author to decide at the blueprint review (R11).

## 1. What version 2 changes, and what it reuses

Version 1 (`workstreams/lung-on-chipsim-preprint/`, A&D and PLAN there) built the paper pipeline:
`python -m chipsim.paper {claims,generate,check}` deriving a claims manifest from tracked files,
rendering subject-named macros, generating tables and figures, and running fail-closed checks.
Version 2 keeps that whole pipeline and its nine checks, and adds four experiments and the
reporting fixes the critique asked for. The shape is unchanged — one command per stage, every
check fails closed and names what it found — and the version 1 checks for derived numbers,
citations in evidence and forbidden content keep passing (R10). Only the version 1 checks that
required the ratification notice or the agent wording are retired, replaced by the R7 and R11
checks and named in the change list (R10).

The eleven version 2 units (`.aiadlc/v2r/register.json`, U-201..U-211) are each one new module
under `chipsim/paper/v2/`, committed as a skeleton with this A&D: real signatures, unimplemented
bodies, one stub per unit. Nothing in `v2/` is wired into `python -m chipsim.paper` until its unit
closes under its sealed test, so the module loop is green on the skeleton alone (verified at
design: ruff clean, `ty check chipsim` unchanged at its 25 preexisting diagnostics with none in
`chipsim/paper`, the suite unchanged but for the one preexisting environment failure noted in §11).

## 2. Shape of the solution

```text
analysis plan (dated, pushed commit) ──► chipsim.paper.v2.plan ──► plan check (R1) ──┐
   workstreams/.../v2/analysis-plan.md     (commit older than every result; labels)  │
                                                                                     ▼
tracked, ratified files ─┐                                              result labels (R9)
   configs/pgp_adjudication.csv  (ruled changes only, dated v1 snapshot)      │
   configs/poc_compounds.yaml                                                 │
   the published search record ──► v2.flow ──► 26-row flow table + selection (R4)
   structured sources (labels, EMA/PMDA reviews, assay DBs) ──► v2.coverage ──► coverage table (R3)
   ruled control set (cited quotes) ──► v2.control ──► blinded run + Wilson rates (R2)
   ruled verdicts + approval years ──► v2.uncertainty ──► intervals + power + era (R5)
   parameter file (person-placed) ──► v2.sweep ──► detectability map, or "nothing run" (R6)
   evidence quotes per row ──► v2.packet ──► blinded packet + kappa (R8)
AI-use statement ──► v2.ai_statement ──► paper check (R7)
decisions record + sign-off ──► v2.decisions ──► decision check + packaging gate (R11)
   all of the above ──► v2.bundle_v2 ──► change list + provenance + v1 checks ──► CI bundle (R10)
```

Each `v2.*` module exposes its generators and one `check_*` returning `list[Finding]` (the version
1 `Finding` type). The build adds every `check_*` to a `run_all_v2` wired into `python -m
chipsim.paper check` as each unit closes.

## 3. The analysis plan is the spine (R1, R9)

The ordering guarantee is the whole point of version 2, so it is a file and a check, not a
convention. `workstreams/lung-on-chipsim-preprint-v2/analysis-plan.md` is committed in **one dated
commit, pushed before the first version 2 result is committed**. `v2.plan.check_plan` reads the
git history (`git log --format=%H %ct -- <path>` for the plan commit and each result file) and
fails closed when: the plan commit is not strictly older than a result file; the plan commit was
not pushed (absent from `origin/<branch>`) before the first result commit; a result has no plan
entry; or a plan entry was introduced by a commit not older than its result, or amended after its
result existed. The last two do not fail the build — they force that result's label to
"exploratory" at render time (`v2.plan.label_for`). The three labels are exclusive and defined in
the PVR preamble; `v2.labels` enforces that every result carries exactly one, that the abstract
names the literature-only result as the pre-registered primary and the regulatory source as added
afterwards, and that unreviewed material is marked "draft" in place (R9).

The plan file also **states the five numbers and rules the build may not invent**: the control
inclusion rule, the minimum detection rate for the control run, the yes-versus-no contrast test,
the simulator's detection threshold and range rule, and the AI term list for the paper check (R7).
These are proposed in §9; the author fixes them at the blueprint review, and that fixing is the
plan commit. No version 2 run happens before it.

## 4. The four experiments

**Control run (R2, U-205, `v2.control`).** The search protocol is run on compounds — none on the
roster — whose P-gp class a regulator has stated and the author has ruled. The run is **blinded**:
each control's search verdict is recorded before its class or regulator quote is available to the
run, and the regulator document the class was taken from is excluded from that control's search
(both recorded per control, checked by `check_controls`). Scoring: a verdict matching the class is
detected; "unknown" is not detected; the opposite verdict is a misclassification listed
separately. The report gives, per class, a literature-only and an all-sources detection rate, each
with a 95% Wilson interval named as such (`v2.uncertainty.wilson_interval`), compared with the
plan minimum. A comparability table shows each control's publication count and approval year beside
the roster's. The section states that a rate on well-studied controls is an upper limit for the
sparsely studied roster, that well-known controls limit the blinding, and — because fewer than 20
of the 26 roster searches were logged at the time (§5) — the abstract calls this a calibration of
a **reconstructed** protocol. The control compounds and their quotes are drafted in the build and
ruled by the author; until ruled they are labelled drafted and enter no rate.

**Structured-source sweep (R3, U-204, `v2.coverage`).** Every roster row is checked against each
structured source class (product labels, EMA and PMDA reviews, public assay databases). The
coverage table is 26 rows by source class with no empty cell: found (verbatim quote, source id,
assay system), not found (lookup/query and date) or unread (reason). A source that returns 403 or
cannot be read is reported unread, never routed around (CLAUDE.md). A drafted value the author has
not ruled enters no verdict count; a ruled verdict change shows the version 1 and version 2 counts
side by side, labelled after version 1. `check_provenance` confirms a dated snapshot of the
version 1 verdicts exists and is byte-identical to version 1's verdict file, and fails naming any
tracked verdict that differs from it with no matching ruling. The two wrong-source rows keep their
"wrong-source defect" label and their verdict even if the sweep finds a statement (A6, out of
scope: repairing them).

**Uncertainty, power and era (R5, U-206, `v2.uncertainty`).** Every proportion in the results
carries a 95% interval or `check_intervals` fails naming the line. The power section names the
plan-fixed contrast test, the two-sided 0.05 level and the smallest departure detectable at 80%
power for the ruled-row count, and calls the 4-versus-2 contrast informative only if the observed
departure reaches it; a power figure computed from the observed counts is a finding. The
approval-era unknown rate is reported with intervals, labelled exploratory.

**Simulator sweep (R6, U-207, `v2.sweep`).** The sweep runs only under a parameter file a person
copies into place; no agent creates `configs/theta_priors.yaml` or `configs/assumptions.yaml` (the
S6 absence guard, re-asserted here). With no file the command errors and writes no result and the
paper keeps "no simulation was run"; a range with no stated width is refused, naming the parameter;
two runs under the ratified file are byte-identical. The result is a detectability map across the
assumed ranges against the plan's detection threshold; the caption or an adjacent table lists every
range with its width; the section's first paragraph carries "assumed values" and "not a
prediction". The result is a sensitivity map, not a prediction, and the paper says so.

## 5. The search-record count (R4), counted at design

Counted from the project's own record (`projects/lung-on-chipsim/configs/pgp_adjudication.csv`,
`workstreams/lung-on-chipsim/approvals.md` rows 49/89/97, the published per-row table
`docs/hacp/lung-on-chipsim/pgp-verdicts-2026-10-24.md`, and the findings-staging ledgers): the
search was recorded as rulings, one published per-row table and narrative prose, not as a protocol
with a logged query and count for every row. Of the 26 roster rows, **11 carry an exact verbatim
query string and a hit count** (Aclidinium, Amlexanox, Clenbuterol, Epinephrine, Ibudilast,
Ipratropium, Montelukast, Nedocromil, Roflumilast, Theophylline, Tiotropium); the other **15 do
not** (8 covered only by a grouped aggregate query with a shared count; 7 with neither a verbatim
query nor an individual count). Those **15 are reconstructed**. Because fewer than 20 rows were
logged at the time, R2's control run tests a reconstructed protocol and R4's methods state the
reconstructed count; `v2.flow` labels each reconstructed row in place. The original queries-and-
counts ledger was an off-repo session scratchpad (approvals row 49) and is on no branch; the
in-repo record is the published table above. `v2.flow.roster_selection_flow` reconstructs the
candidate-set size and each exclusion step from the roster-selection record, labelling any count
not on record "reconstructed".

## 6. Paper-side additions (R7, R8, R10, R11)

**AI-use statement (R7, U-208, `v2.ai_statement`).** One section headed "Use of AI tools", at most
150 words, saying what the tools were used for and that the author made every scientific decision
and verdict, reviewed all content and is responsible. A term from the plan's AI term list in the
title, abstract, a heading or any sentence outside the statement is a finding; the project's own
software and command names in the methods or availability section pass. No result, table or figure
measures the AI workflow or the build checks. This replaces version 1's title method-clause, the
method section of that name and the ratification box.

**Blinded packet (R8, U-209, `v2.packet`).** One entry per roster row with evidence quotes and
sources and no verdict, ruling note or count; the blinding check fails on any of those. A test
packet completed with known verdicts yields the raw agreement and Cohen's kappa with a 95%
interval and the disagreeing rows. Version 2 ships the packet with no second adjudicator (A11); the
limitations state all verdicts are one person's.

**Deposit bundle and change list (R10, U-210, `v2.bundle_v2`).** The CI packaging job (version 1's
`arxiv.toml`/workflow, unchanged) emits the PDF and source bundle. The change list names every
version 1 results number that differs in version 2 with the reason, and each version 1 check
replaced by R7/R11. `check_new_value_provenance` fails naming any new value with no quote, source
or ruling, and passes an assumed simulator range only if labelled "assumed" with a stated width.

**Decisions and sign-off (R11, U-211, `v2.decisions`).** A record lists each key decision with the
author's ruling and date: each analysis-plan threshold, each control, each verdict change, each
audit verdict and each OCT1 verdict carried from version 1, the simulator parameter file, the
title and the final text. The decision check fails naming any with no ruling. The packaging gate:
no sign-off ⇒ a PDF marked "draft" on every page and no bundle; a sign-off against an earlier text
⇒ refused, naming the files changed since; a sign-off of the packaged text ⇒ no draft mark, no
ratification notice.

## 7. Manuscript outline (version 2)

Outline only; prose is a build draft until the author signs off (R11). The version 1 outline
(theory, application, results, audit, OCT1, limitations, availability) is kept, with these version
2 changes: the title drops the method clause (§9 proposes titles); the method section loses the
agent-workflow framing and gains the search protocol and flow table (R4) and the pre-registration
of the version 2 analyses (R1); results gain the control-run calibration (R2), the coverage table
(R3), intervals and the power statement (R5) and the simulator detectability map or its absence
(R6), each with its R9 label; a short "Use of AI tools" section (R7) replaces the version 1
method-name section and ratification box; limitations state one adjudicator and the blinded packet
(R8); the change list (R10) and the decisions record (R11) ship with the bundle.

## 8. The v2 skeleton and the sealed suite

`chipsim/paper/v2/` holds eleven stub modules, one per unit (§1). Each sealed test is named in the
register under `projects/lung-on-chipsim/tests/sealed/` with its unit's `category`
(`v2r_category`); the test author writes them, the implementer never sees them, and this agent
writes none. The referee runner and the `norecursedirs` discipline are unchanged from version 1's
A&D §8. The build wires each `check_*` into `run_all_v2` as its unit closes.

## 9. Proposals for the blueprint review (the author decides; none decided here)

Proposed, not decided (R11). Each is for the author to fix at the blueprint review; the plan commit
(R1) records the decision.

1. **Minimum detection rate for the control run (R2).** Proposed: the non-substrate detection rate
   whose interval the paper compares against, set at the start. A value in the region of a simple
   majority is a defensible floor for "the search can find a negative"; the author sets the number.
2. **Simulator detection threshold (R6).** Proposed: the minimum between-group separation, in the
   simulator's own output units, that counts as "detectable"; the author sets it with the assumed
   ranges, since the two are read together.
3. **AI term list for the paper check (R7).** Proposed starting list: "agent", "coding agent", "AI",
   "LLM", "large language model", "Claude", "prompt", and the version 1 method-clause wording. The
   author adds or removes terms; the project's own software and command names are exempt by rule.
4. **Version 2 title, without the method clause (R7).** Three proposed, each naming the evidence
   finding only: (a) "A mostly-unknown P-glycoprotein grouping across 26 inhaled compounds: a
   literature and regulatory evidence study"; (b) "How often is P-glycoprotein handling known for
   inhaled drugs? An evidence and calibration study over 26 compounds"; (c) "Evidence coverage and
   search calibration for a P-glycoprotein grouping of 26 inhaled compounds". The author chooses or
   supplies one.
5. **Non-substrate controls a regulator statement supports (R2).** 10 planned per class (A8). The
   build drafts candidate controls as cited regulator quotes and reports the count reached; with
   fewer than 10 the paper states the count and the bound it supports. The author decides the
   required minimum and rules each control.

## 10. Resource requirements (PVR inputs not `held`)

Carried from the PVR's `Inputs held / missing`; every row not `held` is a gate the build depends
on. The `held` rows (version 1 pipeline, tracked verdicts/roster, the structured sources, the FDA
corpus, the simulator, the Zenodo credential) are in hand and not repeated.

| Input | PVR status | Gate | Needed by | If absent |
|---|---|---|---|---|
| The author's sign-off of the final text | owner-only, agreed | interaction `ebdc3ae1-8090-49de-8057-67e6a0fd7ca4` on HACA-493 (approvals row 9); given at the delivery review | R11 | packaging emits a draft-marked PDF, no bundle |
| Ratified simulator parameter file | owner-only, agreed, not yet placed | Q5 (approvals row 7); agents draft the ranges, the author copies the file into place | R6 | the sweep refuses; the paper keeps "no simulation was run" |
| A second independent adjudicator | waived (A11, open until the final approval) | Q4 (approvals row 8), answered without a choice | none | R8 ships the blinded packet; limitations state one adjudicator |
| A lung epithelial transport assay | waived (A7) | out of version 2 | none | named in the paper as future work |

The parameter file and the sign-off are the two gates that pace the build: the sweep (U-207) and
packaging (U-210/U-211) block on them, and the build labels and proceeds on everything else so a
late gate does not idle the run.

## 11. Open questions / notes for the CTO

- **Q1 — referee identity (carried from version 1 A&D Q1).** `tools/referee` resolves
  `tests.referee_command_<agent>`; in this worktree the identity is `worktree-agent`, and the
  register's `module: lung-on-chipsim` (AIR-2212) is what points the referee at the module's
  command. Confirm the drain runs under a resolvable command before the build.
- **Q2 — preexisting module-loop state, not introduced here.** `ty check chipsim` reports 25
  diagnostics on the base, none in `chipsim/paper`; the skeleton adds none.
  `tests/test_snapshot_fetch.py::test_t4_dvc_pointer_tracks_the_snapshot` fails in a fresh worktree
  because the machine-local `.dvc/config.local` (gitignored by design) is absent; every other test
  passes (measured 2026-12-16: 936 passed, 24 skipped, 1 failed). The skeleton changes neither.
- **Q3 — the search record is the published table, not a protocol (§5).** If the build may not cite
  `docs/hacp/lung-on-chipsim/pgp-verdicts-2026-10-24.md` as the flow source, say so; R4 then labels
  all 26 reconstructed.
- **Q4 — ceilings.** Proposed in the register (max_drains 2, max_attempts 3, max_spend_usd 40,
  max_wall_clock_s 28800), raised from version 1 for eleven units including four experiments. The
  author ratifies at the blueprint review.
- **Q5 — the blueprint review is the CTO's to send.** When this A&D, the plan, the worklist and the
  skeleton are committed and pushed, the branch is handed back to the CTO with the tip sha; the CTO
  sends the one blueprint review. The build does not start before it.
