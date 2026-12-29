"""B1.1 spike — freeze the pre-registered bounded anchor from the real corpus.

Reproducible evidence generator (CONA-309). It applies the pre-registered
selection rule (see `b1_1_preregistration.md`, approvals row 21) to the real,
provenance-verified TDC frozen anchor and writes an auditable record of the
resulting bounded anchor to `b1_1_bounded_anchor.json`.

It is a SPIKE evidence script, not a landed feature: it designs no generator and
builds no loop, and it adds nothing to the Phase A `chipsim_transport` package
(which the sealed suite refs). It only *reads* the Phase A ingest to obtain the
corpus exactly as production does.

The record does NOT redistribute SMILES (the ChipSim data plan forbids
redistributing the corpus; .gitignore keeps `data/` untracked). It stores only
the selection keys (SHA-256 of the canonical SMILES) and one digest over the
ordered selected keys, so anyone holding the corpus can re-run this script and
match the digest, but the structures themselves are not republished.

Run from the chipsim-transport project root:
    uv run python <this file> <path-to-this-evidence-dir>
"""

from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

# N and the rule are PRE-REGISTERED (approvals row 21, b1_1_preregistration.md);
# they are fixed here as literals, never computed from the data or a result.
N = 64
CORPUS_CACHE = Path("data/tdc")


def compound_key(compound_id: str) -> str:
    """The pre-registered selection key: SHA-256 hex of the canonical SMILES.

    Depends only on the chemical identity string -- never on the target Y, the
    task, or any run output -- so the subset cannot be selected against a result.
    """
    return hashlib.sha256(compound_id.encode("utf-8")).hexdigest()


def main(out_dir: Path) -> None:
    from chipsim_transport.corpus.ingest import (
        TASK_EFFLUX,
        TASK_PERMEABILITY,
        load_corpus,
    )

    records = load_corpus(["Caco2_Wang", "pgp_broccatelli"], CORPUS_CACHE)

    # Distinct union compounds (one molecule = one unit), and which task(s) each
    # carries -- a shared molecule (41 of them) carries both.
    tasks_by_id: dict[str, set[str]] = {}
    for r in records:
        tasks_by_id.setdefault(r.compound_id, set()).add(r.task)

    distinct = sorted(tasks_by_id)  # deterministic base order before hashing
    keyed = sorted(distinct, key=compound_key)  # rank ascending by fixed hash
    # tie-break by compound_id ascending is already the stable order of `sorted`
    # over equal keys because `distinct` was pre-sorted; make it explicit:
    keyed = sorted(distinct, key=lambda cid: (compound_key(cid), cid))

    selected = keyed[:N]
    selected_keys = [compound_key(cid) for cid in selected]

    # One digest over the ORDERED selected keys freezes the set auditably.
    anchor_digest = hashlib.sha256("\n".join(selected_keys).encode("utf-8")).hexdigest()

    n_perm = sum(1 for cid in selected if TASK_PERMEABILITY in tasks_by_id[cid])
    n_eff = sum(1 for cid in selected if TASK_EFFLUX in tasks_by_id[cid])
    n_shared = sum(1 for cid in selected if len(tasks_by_id[cid]) == 2)

    # The cut boundary: the 64th selected key vs the 65th (first rejected), to
    # prove where the deterministic rule drew the line.
    boundary = {
        "last_selected_key": selected_keys[-1],
        "first_rejected_key": compound_key(keyed[N]) if len(keyed) > N else None,
    }

    record = {
        "spike": "CONA-309 B1.1",
        "authority": "approvals row 21; b1_1_preregistration.md (pre-registered BEFORE corpus load)",
        "selection_rule": (
            "distinct union compound_ids (canonical SMILES) ranked ascending by "
            "sha256(compound_id.encode('utf-8')).hexdigest(), tie-break compound_id "
            "ascending; take the first N"
        ),
        "N": N,
        "corpus": {
            "sources": ["Caco2_Wang", "pgp_broccatelli"],
            "total_records": len(records),
            "distinct_union_compounds": len(distinct),
        },
        "bounded_anchor": {
            "size": len(selected),
            "permeability_compounds": n_perm,
            "efflux_compounds": n_eff,
            "shared_both_tasks": n_shared,
            "anchor_digest_sha256": anchor_digest,
            "selected_keys_sha256": selected_keys,
            "cut_boundary": boundary,
        },
        "note": (
            "SMILES are NOT recorded (data plan / .gitignore). The keys are "
            "hashes of the canonical SMILES; re-running this script on the same "
            "corpus reproduces the same keys and anchor_digest. Scoring (baseline "
            "+ BLM-treatment arms, scaffold-disjoint never-trained-on) runs in the "
            "one GPU/molab session, not here."
        ),
    }

    out = out_dir / "b1_1_bounded_anchor.json"
    out.write_text(json.dumps(record, indent=2) + "\n", encoding="utf-8")
    print("WROTE", out)
    print("distinct union compounds:", len(distinct))
    print(f"bounded anchor N={len(selected)}: perm={n_perm} efflux={n_eff} shared={n_shared}")
    print("anchor_digest_sha256:", anchor_digest)


if __name__ == "__main__":
    main(Path(sys.argv[1]) if len(sys.argv) > 1 else Path.cwd())
