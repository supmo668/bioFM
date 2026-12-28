# B1.1 Phase B feasibility spike — CPU-side scoping (CONA-309)

Status: **CPU-side scoping done; GPU + corpus falsification leg blocked.** This record is the
bounded CPU-side scoping the spike runs first; it designs and builds no generator and no loop
(PLAN §"Phases B and C — spike gates"). It writes no biological number.

## The spike claim (PVR goal 6, closes R8/R9)

From a target/NL specification, can a BLM-driven generator compose a *runnable* environment — of the
Phase A five-verb, frozen-anchor-judged shape (R9) — that matches a held-out reference **better than a
fixed baseline**? Reuses the Phase A engines (`chipsim-transport`: AND §2/§3 five-verb shape, §6
frozen-anchor scoring) and the frozen never-trained-on anchor **unchanged**.

## Two separable legs

The claim decomposes into a structural leg (runnable CPU-side now) and a falsification leg (GPU +
real anchor corpus).

### Leg A — structural: the five-verb engine runs CPU-side (DONE, measured)

The Phase A engine instantiates and runs its five verbs (`configure/reset/step/observe/score`) on the
CPU fallback arm against a fixture corpus, with no GPU and no network.

- **Evidence (measured 2026-12-28):** `cd projects/chipsim-transport && GOMEMLIMIT=3GiB uv run pytest
  tests/test_env_environment.py -q` → **26 passed in 13.24s**. These exercise the five verbs end-to-end
  on the fallback arm, including the malformed-SMILES typed error (R1) and the non-degenerate
  within-ensemble SD (R2). Provenance: `cited` (own test run, reproducible).
- So the part of R9 that is "the generated environment exposes the five verbs and is runnable" is
  demonstrable CPU-side: a generated env config can be instantiated and its verbs driven without GPU.

### Leg B — falsification: anchor-judged match-vs-baseline (BLOCKED on three inputs)

The spike's *verify* criterion — "reports the match metric + its uncertainty against the held-out
reference; scored against the frozen never-trained-on anchor (R9)" — cannot be computed here. It is
blocked on three inputs, none of which the Worktree Agent may resolve or route around:

1. **Frozen-anchor corpus is egress-blocked (rr-4, F1 — pre-existing, confirmed).** The TDC
   `Caco2_Wang` + `pgp_broccatelli` anchor is served from Harvard Dataverse, which returns **HTTP 403
   "Access Denied"** to the container and the molab sandbox alike (Cloudflare/WAF egress block). The
   only on-disk copy, `projects/chipsim-transport/data/tdc/caco2_wang.tab`, is **the 403 HTML page
   itself** (10 lines of `<HTML>…Access Denied…</HTML>`), not anchor data. `TransportEnv.reset/score/
   _anchor_delta` cannot load the anchor, so **no anchor-judged scoring — bounded or full — can run**
   until the corpus is provisioned. Per CLAUDE.md this 403 is reported, never retried or routed around,
   and no value is written from a snippet. Owner/CTO action: supply the `.tab` files, or open egress to
   Dataverse.

2. **No molab session supplied; local BLM/Boltz inference is banned on the host.** The BLM generator
   (BioReason/Qwen3-class) and the Boltz-2 co-folder both run only on GPU, and local model inference /
   >1 GiB weights on the shared host are prohibited (AIR-4487, CLAUDE.md "Shared host"). molab is a
   per-session credential the owner supplies per session on CONA-232 (approvals rows 3, 19); none is in
   this session. Owner action on CONA-232: supply a molab session (`MOLAB_M8_URL` / `MOLAB_M8_TOKEN`)
   when the falsification leg is run. Cost/slowness is never an escalation to a billed runner.

3. **Undecided design: the anchor under the one-molab-session bound (F1 consequence, escalated to the
   CTO).** The spike must reuse the frozen anchor *unchanged*, yet the full frozen-anchor Boltz feature
   pass is ≈254 GPU-h / ≈22 sessions — measured infeasible in one molab session and accepted in the
   Phase A delivery (ledger F1). These two constraints are in direct tension. The ledger records the
   choice as escalated to the CTO and it is **not yet resolved** in `approvals.md` (max row 19): either
   (a) score against a **pre-registered bounded anchor** — a fixed, held-out, never-trained-on subset
   of the real TDC anchor sized to one session (a change to the frozen anchor requiring A&D sign-off,
   preserving R4/§A6 never-trained-on discipline), or (b) record a corpus-scale **non-result/null**
   (R6/A&D K-2, publishable) and open no build. The verify protocol cannot be finalized — and the
   harness cannot be built without guessing — until this is decided.

## Recommendation to the CTO

Resolve (3) as **(a) a pre-registered bounded anchor** sized to one molab session: it keeps the
never-trained-on discipline (R4/§A6: the held-out subset is a *reported* external check only, never a
selection target) while fitting the molab envelope the spike is explicitly bounded to, and it lets the
falsification actually run once (1) the corpus and (2) a molab session are provided. This is contingent
on A&D sign-off for the bounded subset and on corpus provisioning. If the corpus cannot be provisioned,
(b) the recorded corpus-scale null is the honest outcome and the spike opens no Phase B build.

## What is NOT done and why

No generator harness is built this turn: building it before the anchor design (3) is decided would mean
guessing the verify target, which the worktree contract forbids ("work from an approved design; if
ambiguous, ask the CTO — don't guess"). Once (1)–(3) land, the CPU-side harness (NL-spec → runnable
five-verb env config, a fixed baseline config, the held-out split, the §6 `EvalHarness`/null-bar
scoring wiring) is built with a stub generator on the bounded anchor, then the BLM + Boltz legs run on
the supplied molab session.
