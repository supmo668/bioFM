"""``python -m chipsim.paper {claims,generate,check}``."""

from __future__ import annotations

import argparse
from collections.abc import Sequence


def build_parser() -> argparse.ArgumentParser:
    """The three subcommands and their options (``--paper-dir``, ``--repo-root``, ``--base``)."""
    raise NotImplementedError("U-001")


def main(argv: Sequence[str] | None = None) -> int:
    """Exit 0 on success, 1 when a check reports findings (each printed), 2 on usage error."""
    raise NotImplementedError("U-001")
