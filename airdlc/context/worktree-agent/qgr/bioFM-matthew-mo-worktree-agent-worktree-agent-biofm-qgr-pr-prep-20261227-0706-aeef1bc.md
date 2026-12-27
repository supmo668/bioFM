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
gate_start: 8b8761cf33450001ef865db2989847e22d5172af
module_path: projects/chipsim-transport
hash_a: 6e6ee4a8239a3bf1cdb623d5f30639e540a18303ac58352c4a33c9ff83f8e8c9
hash_b: 2113e5edb5524b2952936ff645686f01e775f7f89ea993a712d96bea2a4ad666
hash_c: eb02c1ad2014141fb67969e9dd6259a7f19a533c46607b4882fb73ca998ae49a
hash_d: eb02c1ad2014141fb67969e9dd6259a7f19a533c46607b4882fb73ca998ae49a
hash_d_source: "auto-approved — no principal 1B1 (CTO ruling 312b158c defect-fix gate)"
hash_e: aeef1bcc87e821aac3ea022cb8c3eb19490b670812e32dba3f2f795840c336af
test_result: pass
test_attempts:
  - "batch=whole attempt=1 class=none timeouts=0 other=0 result=pass exit=0 limit=900"
date: 2026-12-27T07:06:29Z
---

# Receipt: pr-prep — biofm

## Verifiable hashes (computed by receipt-sign; E recomputed + matched by receipt-verify)

- A (original): 6e6ee4a — artifact entering the gate (at 8b8761c)
- E (final):    aeef1bc — artifact after all fixes (verification anchor)

## Procedural attestation log (recorded, not independently verifiable)

These attest that each stage ran. Their inputs are ephemeral (review output,
triage notes, 1B1 transcripts) and cannot be reconstructed after the fact, so
they are a procedural log — NOT a cryptographic chain.

- B (findings):  2113e5e
- C (triage):    eb02c1a
- D (principal): eb02c1a — auto-approved — no principal 1B1 (CTO ruling 312b158c defect-fix gate)

## Review Summary
CONA-306 P5 defect fixes per CTO ruling 312b158c: evidence corrected to 16/16 success (never-fabricate reframed as code+hermetic-tests; FIT inferred ml-2) + runner/driver/checkpoint findings (peak_vram wiring, hermetic never-fabricate coverage, F-STAGE verbs off checkpoint, SMILES escape, https guard, exception wrapping, content-addressed cache key); reviewer-ux: skipped (not-user-facing)
