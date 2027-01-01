# Carrying the full Boltz-2 corpus pass across sessions — runbook (CONA-232)

> **UNRATIFIED.** Written 2027-01-01 by the CTO session. It records the principal's choice of
> option 3 in [`BOUNDED-ANCHOR-OPTIONS.md`](BOUNDED-ANCHOR-OPTIONS.md) and the operating rules that
> choice implies. It amends no A&D, changes no code and spends nothing. The approval row for the
> decision still has to be written by `tools/approval-log`, which ships with the airdlc plugin and
> is not in this checkout.

**The decision.** Asked to choose between reporting the corpus-scale non-result, a bounded
one-session anchor and the full pass, the principal answered on 2027-01-01: *"Full pass, about 22
sessions"*. So the frozen anchor is untouched, no A&D amendment is needed, and criterion 2 of the
Phase A delivery review is produced by carrying the one-shot feature pass across many owner-supplied
molab sessions at $0.

**Nothing can start yet.** The TDC anchor files are still unreachable (ledger F1; Harvard Dataverse
re-checked 2027-01-01 from the agent container and refused at the egress proxy, HTTP 403). Supply
the two `.tab` files, or egress, and the pass can begin on the next session.

## What actually accumulates between sessions

Read from the code, not measured. There are **two** caches and only one of them survives a session.

| Cache | Where | Survives a new session? |
|---|---|---|
| Per-compound LBM feature rows (`features/cache.py`, `FeatureCache`) | the **client** running the pipeline: `projects/chipsim-transport/.checkpoints/lbm-features/` | yes, if the same working copy is reused |
| Per-pair co-fold results (`runners/molab.py`) | the **sandbox**: `/marimo/cona306_lbm/boltz_cache` | no — it dies with the sandbox a 410 retires |

So the pass accumulates in the client-side feature cache, and nowhere else. Three rules follow, and
each of them can silently cost the whole 254 hours.

1. **Run every session from the same working copy on a host that persists.** That directory is
   gitignored (`.gitignore:101`), so a fresh clone, a throwaway container or a different machine
   starts the pass from zero with nothing in the repository to say so.
2. **Do not touch `configs/panel.yaml` until the pass is complete.** A cached row is served only
   under the panel fingerprint it was computed with (`panel_fingerprint`, `cache.py`), so changing a
   panel member turns every one of the rows already paid for into a miss. A code change is safe —
   the feature cache is keyed by compound and panel, not by `CODE_VERSION`.
3. **Copy the cache somewhere durable after each session.** It is a few hundred bytes of JSON per
   compound, so the whole 2077-compound pass is on the order of megabytes. A tarball per session, a
   W&B artifact or a committed data directory would each do; the choice is open.

## Slice size, and why it matters more than it looks

`features/lbm.py` submits **one job for every missing compound in the run** and writes the client
cache only after that job returns. A run cut off by the end of a session therefore banks **nothing**
client-side, however many compounds it had already folded.

- Measured cost is 440.8 s per compound (ledger E1), so a 12 h session holds about 98 compounds —
  but a slice sized to the whole session is exactly the slice most likely to be cut off.
- Run slices of **20 to 30 compounds** (≈ 2.5 to 3.7 h) instead, several per session. Each
  completed run banks its rows.
- If a run is cut off while the sandbox is still alive, re-run the same slice at once: the
  sandbox's own `boltz_cache` makes the repeat nearly free and the retry is what writes the rows
  client-side.

`--limit n` takes the first `n` **distinct compounds in corpus order** (`pipeline.py`,
`_take_compounds`), so the slices are a stable prefix: session after session, raise the limit and
everything below it is served from the cache for free.

## Per-session protocol

From `projects/chipsim-transport`, in the persistent working copy, with the owner's session in the
environment and never written to a file:

```bash
uv sync --all-extras
export MOLAB_M8_URL=... MOLAB_M8_TOKEN=...
uv run chipsim-transport probe            # READY; TERMINATED/UNAUTHORISED means ask for a new session
uv run chipsim-transport run --limit 30   # then 60, 90, ... raising by the slice each run
find .checkpoints/lbm-features -name '*.json' | wc -l   # progress; the target is 2077
```

Then add the session's row to [`ledger.md`](ledger.md): compounds added, hours used, $0, and the
session's end state. A 410 or a 401/403 is a stale pointer, never an availability finding and never
a reason to escalate to a billed runner (approvals rows 3 and 19).

**The intermediate runs are feature accumulation only.** Each one trains and scores on a truncated
corpus, and that score is not a result: it is not a ledger result row, it goes in no report, and it
is never the criterion-2 delta. Only the final run over the whole corpus produces the scored
outcome.

## When the cache reaches 2077

P5.4 costs no GPU at that point — the features are cached, so the ≤20 configurations at ≥5 seeds
each score on CPU against the pre-registered null bar, and the LBM-vs-baseline delta (U2) is
reported with its spread and a `positive | null | negative` verdict. That closes delivery criterion
2, and the transfer limitation is stated wherever the result is reported, as it is everywhere else.

## Sources

- [`BOUNDED-ANCHOR-OPTIONS.md`](BOUNDED-ANCHOR-OPTIONS.md) — the three options and the measured sizing.
- [`ledger.md`](ledger.md) — E1, E2 and finding F1.
- [`PLAN.md`](PLAN.md) — P5.3 and P5.4.
- `projects/chipsim-transport/chipsim_transport/{features/cache.py,features/lbm.py,runners/molab.py,pipeline.py}` — the cache, the job boundary and the limit, all read at `4236ae4`.
