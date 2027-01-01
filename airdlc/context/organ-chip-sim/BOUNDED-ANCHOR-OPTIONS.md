# What it would take to produce an LBM-vs-baseline delta — sizing note (CONA-232)

> **UNRATIFIED.** This is a CTO sizing note written 2027-01-01. It decides nothing, amends no
> A&D, opens no ticket and spends nothing. Every figure below is arithmetic over the **measured**
> P5.1 numbers in [`ledger.md`](ledger.md) (experiment E1) and
> [`evidence/p5_1_boltz_measurement.json`](evidence/p5_1_boltz_measurement.json). No biological
> number is written here.

## Why this note exists

Phase A was accepted on 2026-12-28 (approvals row 20) with delivery criterion 2 —
the LBM-vs-baseline delta on the frozen anchor — recorded **UNAVAILABLE**, not null. The delivery
review named the follow-on explicitly: *"A real bounded delta, if wanted, is a separate motion
(A&D amendment + corpus data), not this delivery."* That motion has not been raised, and the
workstream ticket CONA-232 is blocked. This note puts numbers on the three ways forward so the
motion can be decided rather than re-derived.

## Two things block every remaining GPU workload

Both are recorded in ledger finding **F1** (2026-12-27); neither has moved since.

1. **Finish, not fit.** The full-corpus Boltz-2 pass is ≈ **254.3 GPU-hours** (2077 distinct
   anchor compounds × 440.8 s measured per compound over the 3-member panel) ≈ **21.2 consecutive
   12 h molab sessions**. Fit passes: measured peak **29.9 GiB** against the 32 GiB nominal
   session, ≈ 2.1 GiB (6.7 %) headroom — and that peak was read on a ~96 GiB card, so the fit side
   is an inference against the nominal cap, not a measurement on a 32 GiB card.
2. **The frozen anchor corpus is unreachable.** The TDC sets (`Caco2_Wang`, `pgp_broccatelli`) are
   served from Harvard Dataverse, which F1 recorded as refusing the container and the molab
   sandbox alike. **Re-checked 2027-01-01 from the agent container: `dataverse.harvard.edu` is
   refused at the egress proxy (HTTP 403).** Per CLAUDE.md an egress block is reported, not routed
   around — so no cached copy was fetched and none exists in the repository. Without the `.tab`
   files `TransportEnv.reset`/`score`/`_anchor_delta` cannot load the corpus, so **P5.3 and P5.4
   are blocked on data regardless of which option below is chosen.**

A fresh molab session (URL, notebook id, token, owner-supplied per session — approvals row 19) is
needed the moment a GPU leg runs, but it is not today's blocker: there is nothing for a session to
run until the corpus is in hand.

## What one session buys

Measured per-compound cost, 3-member panel (ABCB1, ABCG2, SLC15A1): **440.8 s**. Split by member:
ABCB1 229.7 s (52 %), SLC15A1 108.2 s (25 %), ABCG2 102.9 s (23 %) — ABCB1 is over half the bill
because it is the longest sequence in the panel.

| Pass | Panel | Compounds reachable in one 12 h session |
|---|---|---|
| Full panel | ABCB1 + ABCG2 + SLC15A1 | **98** (98 × 440.8 s = 12.0 h; ≈ 90 leaves an hour of headroom) |
| ABCB1 only | ABCB1 | **188** (the efflux member the anchor's Pgp set is about) |

Cache-once (S3) is confirmed empirically: a resumed pass re-pays for nothing, so the P5.4 scored
trials are free once features exist. Caching shrinks the *trials*, never the one-shot pass.

## The three options

**Option 1 — report the corpus-scale non-result and stop.** Costs nothing, needs no session and no
corpus. Criterion 2 stays UNAVAILABLE and the program carries an honest measured feasibility
finding (A&D §K-2 anticipated exactly this). Phase B's B1.1 spike (CONA-309) is gated on P5.4 in
the plan, so taking this option means deciding whether B1.1 proceeds on the Phase A engines without
a corpus-scale delta behind it.

**Option 2 — a pre-registered bounded anchor, one session.** Pick ~90 compounds by a seeded,
pre-registered rule from the frozen anchor, hash the subset, run the pass, then score the delta
over ≥5 seeds. **This changes the frozen anchor, so it needs an A&D amendment and a new sealed
invariant before any code is written** — the subset rule and its hash have to be registered before
the run, or the anchor stops being never-trained-on in any meaningful sense. Open question the
amendment has to answer, and which this note does **not**: whether ~90 compounds over a scaffold
split leaves a held-out fold that can separate the arms at all. If it cannot, option 2 buys a
verdict nobody should trust, and option 1 is the honest answer.

**Option 3 — carry the full pass across sessions.** 21.2 × 12 h sessions, checkpoint-resumable,
$0. No A&D amendment, no change to the anchor, and it produces the criterion-2 result the PVR
asked for. It costs the owner ~22 session renewals. Cost and slowness are never an escalation
trigger here (ledger rule, approvals row 3), so this stays on molab; it is not a Vertex motion.

## What the owner supplies, whichever option wins

1. The two TDC `.tab` files (`Caco2_Wang`, `pgp_broccatelli`), or egress to Dataverse for the
   container and the molab sandbox. Nothing runs without this.
2. For options 2 and 3, a fresh molab session per session: `MOLAB_M8_URL` and `MOLAB_M8_TOKEN`
   passed at run time only, never written anywhere (approvals row 19, CLAUDE.md).
3. For option 2, sign-off on the A&D amendment before the subset rule is implemented.

## Runbook once the corpus and a session are in hand

From `projects/chipsim-transport`, with the session in the environment:

```bash
uv sync --all-extras
MOLAB_M8_URL=... MOLAB_M8_TOKEN=... uv run chipsim-transport probe   # READY, or TERMINATED/UNAUTHORISED -> ask for a new session
MOLAB_M8_URL=... MOLAB_M8_TOKEN=... uv run chipsim-transport run     # --limit caps the corpus pass
```

`probe` costs nothing and has no side effects. A 410 or 401/403 is a stale session, never a
finding and never a reason to escalate.

## Sources

- [`ledger.md`](ledger.md) — experiments E1 and E2, finding F1.
- [`evidence/p5_1_boltz_measurement.json`](evidence/p5_1_boltz_measurement.json) — the 16 measured
  co-folds behind 440.8 s and 29.9 GiB.
- [`review/delivery.md`](review/delivery.md) — the Phase A delivery review and its criterion 2.
- [`approvals.md`](approvals.md) rows 3, 19, 20 — molab as a per-session credential; Phase A
  accepted with criterion 2 unavailable.
- [`PLAN.md`](PLAN.md) — Phase 5 (P5.1–P5.4) and the B1.1/C1.1 spike gates.
