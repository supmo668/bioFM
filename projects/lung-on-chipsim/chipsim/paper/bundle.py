"""The arXiv bundle preflight (U-008).

The bundle itself is built in CI by the repository's generic pipeline
(``scripts/arxiv_package.py`` + ``.github/workflows/arxiv-package.yml``), which discovers any
``arxiv.toml``. This module checks, without TeX, that the paper directory will yield the metadata
the arXiv form needs: title, abstract, authors and categories.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class BundleMetadata:
    """The paste-ready fields the packaging job emits."""

    title: str
    abstract: str
    authors: tuple[str, ...]
    categories: tuple[str, ...]


def read_metadata(paper_dir: Path) -> BundleMetadata:
    """Resolve the metadata the way the pipeline does (``arxiv.toml``, then its ``citation_cff``);
    raise ``ValueError`` naming every missing field."""
    raise NotImplementedError("U-008")
