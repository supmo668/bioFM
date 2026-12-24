"""Shared spec facts for the sealed pre-print suite (U-001..U-009).

Written from the spec only (workstreams/lung-on-chipsim-preprint/A-and-D.md, PLAN.md and the unit
statements in .aiadlc/v2r/register.json) and the public signatures of ``chipsim.paper``.

No biological number is written here. Every expected value is READ from a tracked file at test
time: the roster config, the adjudication CSV, the re-audit ledger's own front matter and the
snapshot pins in tests/test_published_snapshot_claims.py. Strings shaped like forbidden content
(InChIKey, DrugBank accession, claude.ai URL) are assembled at run time so this source carries none.
"""

from __future__ import annotations

import csv
import re
from collections import Counter
from dataclasses import dataclass
from pathlib import Path

import pytest
import yaml

MODULE = Path(__file__).resolve().parents[2]
REPO = MODULE.parents[1]
PAPER = MODULE / "paper"

# CONA-266 moves workstreams/<ws>/ to airdlc/context/<ws>/ with the same content. New location first.
WS = "lung-on-chipsim"
CONTEXT_ROOTS = ("airdlc/context", "workstreams")


def find_ws_rel(repo: Path) -> str:
    """Repo-relative directory holding this workstream's records; neither location is an error."""
    for root in CONTEXT_ROOTS:
        if (repo / root / WS / "approvals.md").is_file():
            return f"{root}/{WS}"
    raise RuntimeError(f"no {WS}/approvals.md under any of {CONTEXT_ROOTS} in {repo}")


WS_REL = find_ws_rel(REPO)
LEDGER_DIR = REPO / WS_REL / "findings-staging"
REAUDIT = LEDGER_DIR / "2026-11-02-roster-26-reaudit.md"
OCT1_LEDGERS = (
    LEDGER_DIR / "2026-11-01-oct1-exploratory-pass1.md",
    LEDGER_DIR / "2026-11-02-oct1-exploratory-pass2.md",
)
ADJUDICATION_CSV = MODULE / "configs" / "pgp_adjudication.csv"
ROSTER_YAML = MODULE / "configs" / "poc_compounds.yaml"
SNAPSHOT_PIN_TEST = MODULE / "tests" / "test_published_snapshot_claims.py"
SNAPSHOT_SIDECAR = MODULE / "data" / "processed" / "drugbank_compounds.sha256"


def fake_inchikey() -> str:
    """InChIKey-SHAPED, not a real key: 14 / 10 / 1 upper-case letters."""
    return "Q" * 14 + "-" + "Z" * 10 + "-" + "X"


def fake_db_accession() -> str:
    return "D" + "B" + "9" * 5


def fake_artifact_url() -> str:
    return "https://" + "claude" + ".ai/" + "artifact/sealed-probe"


@dataclass(frozen=True)
class SpecFacts:
    roster_names: tuple[str, ...]
    adjudication_rows: tuple[dict[str, str], ...]
    combined: dict[str, int]
    literature_only: dict[str, int]
    nda_ids: tuple[str, ...]
    ruled_measured_count: int
    wrong_source_compounds: tuple[str, ...]
    pinned_rows: int
    pinned_distinct: int


def _read_facts() -> SpecFacts:
    roster = yaml.safe_load(ROSTER_YAML.read_text())["compounds"]
    names = tuple(str(c["name"]) for c in roster)

    rows = tuple(csv.DictReader(ADJUDICATION_CSV.open(newline="")))
    combined = Counter(r["adjudicated_label"] for r in rows)
    # Literature only: a verdict whose source is an FDA review document is not literature; without
    # it that row is unknown (A&D §6.4: "FDA review documents settle three more rows").
    lit = Counter(
        "unknown" if r["evidence_doi"].strip().upper().startswith("FDA") else r["adjudicated_label"]
        for r in rows
    )
    nda = tuple(
        sorted(
            re.sub(r"^FDA\s*", "", r["evidence_doi"].strip())
            for r in rows
            if r["evidence_doi"].strip().upper().startswith("FDA")
        )
    )

    status = REAUDIT.read_text().split("\n---", 1)[0]
    m = re.search(r"surviving\s+count\s+of\s+(\d+)\s+is\s+RATIFIED", status)
    assert m, "re-audit ledger front matter no longer states its ruled count"
    w = re.search(r"([A-Z][a-z]+)\s+and\s+([A-Z][a-z]+)\s+STAY\s+IN\s+THE\s+ROSTER", status)
    assert w, "re-audit ledger front matter no longer names the two wrong-source rows"

    pins = SNAPSHOT_PIN_TEST.read_text()
    pr = re.search(r"^PUBLISHED_ROWS\s*=\s*(\d+)", pins, re.MULTILINE)
    pd = re.search(r"^PUBLISHED_DISTINCT_KEYS\s*=\s*(\d+)", pins, re.MULTILINE)
    assert pr and pd, "snapshot pins moved out of tests/test_published_snapshot_claims.py"

    return SpecFacts(
        roster_names=names,
        adjudication_rows=rows,
        combined={k: combined.get(k, 0) for k in ("yes", "no", "unknown")},
        literature_only={k: lit.get(k, 0) for k in ("yes", "no", "unknown")},
        nda_ids=nda,
        ruled_measured_count=int(m.group(1)),
        wrong_source_compounds=(w.group(1), w.group(2)),
        pinned_rows=int(pr.group(1)),
        pinned_distinct=int(pd.group(1)),
    )


@pytest.fixture(scope="session")
def facts() -> SpecFacts:
    return _read_facts()


def bare_macro(name: str) -> str:
    """``macro_name`` may return the name with or without its backslash; normalise to ``\\name``."""
    return "\\" + name.lstrip("\\")


def expand_macros(text: str, manifest) -> str:
    """Expand claim macros in generated TeX so a test can read the numbers the reader sees."""
    from chipsim.paper.render import format_count, macro_name

    for claim in manifest.claims:
        m = bare_macro(macro_name(claim.key))
        text = re.sub(re.escape(m + "Value") + r"(?![A-Za-z])", str(claim.value), text)
        text = re.sub(re.escape(m) + r"(?![A-Za-z])", lambda _m, c=claim: format_count(c), text)
    return text


def integers_in(text: str) -> list[int]:
    """Integers as a reader sees them; a thousands separator (``,`` ``{,}`` ``\\,``) is joined."""
    joined = re.sub(r"(?<=\d)(?:\{,\}|\\,|,|\\thinspace\s*)(?=\d{3}\b)", "", text)
    return [int(t) for t in re.findall(r"(?<![\w.])\d+(?![\w.])", joined)]


def write(path: Path, text: str) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text)
    return path
