#!/usr/bin/env python3
"""Peer-review deliverable checker (C9 of workstreams/perturb-seq-peer-review/AND.md).

    check.py <deliverable> [--root DIR] [--pr-dir DIR] [--approvals FILE] [--today YYYY-MM-DD]

Deliverables: lock, venues, review, citations, caltech, all.
Exit 0 when the deliverable meets its contract; exit 1 with one line per violation on stdout.
A named deliverable whose file is missing fails; `all` skips deliverables whose file is absent and
always runs the lock check.
"""

from __future__ import annotations

import argparse
import ast
import datetime as dt
import re
import subprocess
import sys
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml

PROJECT_REL = "projects/perturb-seq-eval"
PR_REL = "paper/peer_review"
APPROVALS_REL = "workstreams/perturb-seq-peer-review/approvals.md"
BASE_TAG = "v0.6.3"

# AND.md, "lock check": no change against v0.6.3 under these project-relative paths.
LOCKED_PATHS = (
    "paper/PREREGISTRATION.md",
    "artifacts/v0.6.0/",
    "configs/runs/",
    "scripts/paper/fill_v060_numbers.py",
    "scripts/paper/fill_v060_exploratory.py",
    "scripts/paper/make_v060_figures.py",
    "paper/sections/generated_numbers.tex",
    "paper/sections/generated_exploratory.tex",
)
# The reproduction tests may change an expected string but may not lose an assert (T2.2).
REPRODUCTION_TESTS = (
    "tests/test_fill_v060_numbers.py",
    "tests/test_fill_v060_exploratory.py",
)

# T0.1: the PVR "No answer" rule covers K1, K1b, K2, K3 and K4, not K5.
STOPPABLE_CARDS = ("K1", "K1b", "K2", "K3", "K4")
NO_ANSWER_DAYS = 14
NOT_READ = "not read"


@dataclass
class Ctx:
    root: Path
    project: Path
    pr_dir: Path
    approvals: Path
    today: dt.date

    def rel(self, path: Path) -> str:
        try:
            return str(path.relative_to(self.root))
        except ValueError:
            return str(path)


# ---------------------------------------------------------------- shared helpers


def parse_date(value: Any) -> dt.date | None:
    if isinstance(value, dt.datetime):
        return value.date()
    if isinstance(value, dt.date):
        return value
    if isinstance(value, str):
        try:
            return dt.date.fromisoformat(value.strip())
        except ValueError:
            return None
    return None


def parse_datetime(value: Any) -> dt.datetime | None:
    if isinstance(value, dt.datetime):
        return value if value.tzinfo else value.replace(tzinfo=dt.timezone.utc)
    if isinstance(value, str):
        try:
            v = dt.datetime.fromisoformat(value.strip().replace("Z", "+00:00"))
        except ValueError:
            return None
        return v if v.tzinfo else v.replace(tzinfo=dt.timezone.utc)
    return None


def filled(value: Any) -> bool:
    if value is None:
        return False
    if isinstance(value, str):
        return value.strip() != ""
    if isinstance(value, (list, dict)):
        return len(value) > 0
    return True


def load_yaml(path: Path) -> tuple[Any, list[str]]:
    try:
        return yaml.safe_load(path.read_text()), []
    except yaml.YAMLError as exc:
        return None, [f"{path.name}: not valid YAML ({exc.__class__.__name__})"]


def check_stopped(stopped: Any, where: str) -> list[str]:
    """T0.1: a `stopped` item stands in for a card answer only with `card`, `raised` and
    `since`, `since` at least 14 days after `raised`, and only for K1, K1b, K2, K3 or K4."""
    if not isinstance(stopped, dict):
        return [f"{where}: stopped must be a mapping with card, raised and since"]
    errs: list[str] = []
    card = stopped.get("card")
    if card not in STOPPABLE_CARDS:
        errs.append(
            f"{where}: stopped card {card!r} is not one of {', '.join(STOPPABLE_CARDS)}"
        )
    raised, since = parse_date(stopped.get("raised")), parse_date(stopped.get("since"))
    if raised is None:
        errs.append(f"{where}: stopped needs a raised date (YYYY-MM-DD)")
    if since is None:
        errs.append(f"{where}: stopped needs a since date (YYYY-MM-DD)")
    if raised and since and (since - raised).days < NO_ANSWER_DAYS:
        errs.append(
            f"{where}: stopped since {since} is {(since - raised).days} days after raised "
            f"{raised}; the No-answer rule needs {NO_ANSWER_DAYS}"
        )
    return errs


def approval_rows(path: Path) -> dict[int, list[str]]:
    """Rows of an approvals.md table, keyed by row number; each value is the row's cells."""
    rows: dict[int, list[str]] = {}
    if not path.is_file():
        return rows
    for line in path.read_text().splitlines():
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if line.lstrip().startswith("|") and cells and cells[0].isdigit():
            rows[int(cells[0])] = cells
    return rows


# ---------------------------------------------------------------- lock check (T2.4, T2.2)


def _git(ctx: Ctx, *args: str) -> subprocess.CompletedProcess:
    return subprocess.run(
        ["git", "-C", str(ctx.root), *args], capture_output=True, text=True, check=False
    )


def _assert_counts(source: str) -> dict[str, int]:
    counts: dict[str, int] = {}
    for node in ast.walk(ast.parse(source)):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            counts[node.name] = sum(isinstance(n, ast.Assert) for n in ast.walk(node))
    return counts


def check_lock(ctx: Ctx) -> list[str]:
    if _git(ctx, "rev-parse", "--verify", "--quiet", f"{BASE_TAG}^{{commit}}").returncode:
        return [f"lock: base tag {BASE_TAG} not found; the lock check cannot run"]
    prefix = ctx.project.relative_to(ctx.root).as_posix()
    specs = [f"{prefix}/{p}" for p in LOCKED_PATHS]
    errs: list[str] = []
    changed = _git(ctx, "diff", "--name-only", BASE_TAG, "--", *specs).stdout.split()
    untracked = _git(ctx, "ls-files", "--others", "--exclude-standard", "--", *specs).stdout
    for path in sorted(set(changed) | set(untracked.split())):
        errs.append(f"lock: {path} changed against {BASE_TAG} (locked path)")
    for rel in REPRODUCTION_TESTS:
        path = ctx.project / rel
        old = _git(ctx, "show", f"{BASE_TAG}:{prefix}/{rel}")
        if old.returncode:
            continue
        if not path.is_file():
            errs.append(f"lock: {prefix}/{rel} deleted (reproduction test)")
            continue
        before, after = _assert_counts(old.stdout), _assert_counts(path.read_text())
        for fn, n in sorted(before.items()):
            if after.get(fn, 0) < n:
                errs.append(
                    f"lock: {prefix}/{rel}::{fn} has {after.get(fn, 0)} asserts, "
                    f"{n} at {BASE_TAG}"
                )
    return errs


# ---------------------------------------------------------------- dispatch


@dataclass
class Deliverable:
    name: str
    files: tuple[str, ...]  # PR-dir-relative files that make the deliverable present
    run: Callable[[Ctx], list[str]]


def deliverables() -> dict[str, Deliverable]:
    return {
        "lock": Deliverable("lock", (), check_lock),
    }


def main(argv: list[str] | None = None, out: Callable[[str], None] = print) -> int:
    table = deliverables()
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("deliverable", choices=[*table, "all"])
    ap.add_argument("--root", type=Path, help="repository root (default: git top level)")
    ap.add_argument("--pr-dir", type=Path, help="peer-review directory")
    ap.add_argument("--approvals", type=Path, help="approvals.md of the workstream")
    ap.add_argument("--today", type=dt.date.fromisoformat, help="date the check runs as")
    args = ap.parse_args(argv)

    if args.root is None:
        top = subprocess.run(
            ["git", "rev-parse", "--show-toplevel"], capture_output=True, text=True
        ).stdout.strip()
        args.root = Path(top or ".")
    root = args.root.resolve()
    project = root / PROJECT_REL
    ctx = Ctx(
        root=root,
        project=project,
        pr_dir=(args.pr_dir or project / PR_REL).resolve(),
        approvals=(args.approvals or root / APPROVALS_REL).resolve(),
        today=args.today or dt.datetime.now(dt.timezone.utc).date(),
    )

    errs: list[str] = []
    if args.deliverable == "all":
        for d in table.values():
            if all((ctx.pr_dir / f).exists() for f in d.files) or not d.files:
                errs += d.run(ctx)
    else:
        d = table[args.deliverable]
        missing = [f for f in d.files if not (ctx.pr_dir / f).exists()]
        errs = [f"{d.name}: {ctx.rel(ctx.pr_dir / f)} missing" for f in missing] or d.run(ctx)
    for e in errs:
        out(e)
    return 1 if errs else 0


if __name__ == "__main__":
    sys.exit(main())
