"""The claims manifest: every quantity the manuscript reports, derived from a tracked file (U-001).

A :class:`Claim` holds one reported quantity with its value, the noun naming what it counts
(PVR §6.1: every count names its subject in the same sentence), the repository-relative file it
was derived from, and whether that value is ratified. Values are computed by the project's own
derivers (``chipsim.eval.provenance_block.label_counts``, ``chipsim.harmonize.roster``) at build
time; this module holds no literal biological value.

The snapshot counts (distinct canonical identities and rows) describe an untracked build output
whose digest sidecar is tracked. Their claim records ``derivation="pinned"`` with the sidecar and
the pinning test as its source, and is re-derived from the parquet when its bytes match the
sidecar (``derivation="derived"``). The manifest never invents a value for an absent artifact.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Literal

Derivation = Literal["derived", "pinned"]

#: Manifest keys the manuscript may reference. Adding a key is a design change (A&D §3).
CLAIM_KEYS: tuple[str, ...] = (
    "roster_compounds",
    "roster_searched",
    "pgp_yes",
    "pgp_no",
    "pgp_unknown",
    "roster_measured_target_site",
    "roster_wrong_source_defects",
    "snapshot_distinct_identities",
    "snapshot_rows",
    "simulation_runs",
    "fit_runs",
    "evaluation_runs",
)


@dataclass(frozen=True)
class Claim:
    """One reported quantity."""

    key: str
    value: int
    subject: str
    source: str
    ratified: bool
    derivation: Derivation = "derived"


@dataclass(frozen=True)
class ClaimsManifest:
    """The ordered set of claims, keyed by :attr:`Claim.key`."""

    claims: tuple[Claim, ...]

    def get(self, key: str) -> Claim:
        """Return the claim for ``key``; raise ``KeyError`` naming the key when absent."""
        raise NotImplementedError("U-001")

    def to_json(self) -> str:
        """Serialise deterministically (sorted keys, fixed order, trailing newline)."""
        raise NotImplementedError("U-001")

    @classmethod
    def from_json(cls, text: str) -> ClaimsManifest:
        """Inverse of :meth:`to_json`; refuse an unknown key or a missing field."""
        raise NotImplementedError("U-001")


def build_manifest(project_root: Path) -> ClaimsManifest:
    """Derive every claim in :data:`CLAIM_KEYS` from the tracked files under ``project_root``."""
    raise NotImplementedError("U-001")


def write_manifest(manifest: ClaimsManifest, path: Path) -> Path:
    """Write ``manifest.to_json()`` to ``path`` and return it."""
    raise NotImplementedError("U-001")
