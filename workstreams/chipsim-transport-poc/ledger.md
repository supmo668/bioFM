# Experiment ledger — chipsim-transport-poc

Unit of cost: trials. Budget 20, trip-wire 40. The money ceiling is the $300 **Vertex AI
escalation cap** (§4 of the PVR), not a budget: expected irreversible cloud spend on the
planned molab-first path is $0. A row is added when an experiment finishes. Passing either
trip-wire stops the work for a fresh §1–§3 diagnosis before any further experiment.

This ledger is also the record of record for **insufficiency findings**. No GPU leg moves
from molab to Vertex AI without a row here naming the leg, which test it failed (fit:
>32 GB VRAM at batch size 1 after standard memory reductions; finish: >12 h projected wall
clock or a session limit that checkpoint-resume cannot carry; availability: runner down or
quota refused), and the measurement behind it. Cost alone is never a reason.

| # | hypothesis | change | cost | result | rules out | running cost |
|---|---|---|---|---|---|---|
| — | — | (no experiments run yet; PVR approved 2026-12-18, build starting) | — | — | — | 0 |
