---
receipt_version: 4
type: qgr
boundary: pr-prep
org: bioFM
principal: matthew-mo
agent: worktree-agent
workstream: worktree-agent
project: biofm
diff_base: origin/main
gate_start: fa3251fc5a2f1d13c70331a5b701203b1c141dee
module_path: projects/chipsim-transport
hash_a: ff1ed601ba70660124948960b53ab9687002f6f3139bf9d36b5f4d98d73cc84d
hash_b: 11b20bd9ec723f50dfc1e0c581a3909a5a13ef8e44e3f1ba314fa2a0fac3197c
hash_c: 6a753484c7d2a51663913ec663b7b8c4f98413487cc1fa99de15b671c2d742ed
hash_d: 6a753484c7d2a51663913ec663b7b8c4f98413487cc1fa99de15b671c2d742ed
hash_d_source: "auto-approved — no principal 1B1 (CTO handback ad419c87 sealed-R6 re-gate)"
hash_e: 2cd5c1df6415ebea7462cebf8c0291e4fad48747f4319d33dd9f5c52c5ff13cc
test_result: pass
test_attempts:
  - "batch=whole attempt=1 class=none timeouts=0 other=0 result=pass exit=0 limit=900"
date: 2026-12-27T08:18:50Z
---

# Receipt: pr-prep — biofm

## Verifiable hashes (computed by receipt-sign; E recomputed + matched by receipt-verify)

- A (original): ff1ed60 — artifact entering the gate (at fa3251f)
- E (final):    2cd5c1d — artifact after all fixes (verification anchor)

## Procedural attestation log (recorded, not independently verifiable)

These attest that each stage ran. Their inputs are ephemeral (review output,
triage notes, 1B1 transcripts) and cannot be reconstructed after the fact, so
they are a procedural log — NOT a cryptographic chain.

- B (findings):  11b20bd
- C (triage):    6a75348
- D (principal): 6a75348 — auto-approved — no principal 1B1 (CTO handback ad419c87 sealed-R6 re-gate)

## Review Summary
CONA-306 P5 sealed-R6 re-gate: probe() token-over-cleartext fix (N-3/CWE-319, convergent HIGH) + molab coverage gaps (_sandbox_execute scheme/redaction, _poll success); referee 61/61 molab/R6 9/9, 388 passed; reviewer-ux: skipped (not-user-facing)
