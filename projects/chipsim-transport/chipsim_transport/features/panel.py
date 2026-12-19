"""A&D D-1 — the transporter panel the Boltz-2 arm folds against.

**The modelling choice.** Boltz-2 predicts structure and binding affinity for a
(protein, ligand) complex, so to turn it into a *transport* feature we need
proteins. The panel is anchored on **P-glycoprotein (ABCB1)**, the efflux
transporter, and the feature vector is predicted affinity plus the model's own
confidence scalars, concatenated across panel members.

Why that anchor rather than a generic embedding: the efflux label in this corpus
*is* the ABCB1 label. An affinity feature against the very protein the label
describes is the mechanistically right quantity rather than a proxy, and it
gives a null result interpretive teeth. If Boltz-2's predicted affinity against
ABCB1 adds nothing over MolLogP and TPSA at predicting ABCB1 efflux, that is a
sharp, publishable statement about LBM transfer to transport endpoints -- which
is exactly what R6 wants a null to be able to say.

**No protein sequence is written into this repository from memory.** The config
names gene symbols; sequences are fetched from UniProt at build time and recorded
with accession, retrieval date and a checksum as `cited` provenance. A fetch
failure raises. There is no bundled fallback sequence, because a remembered
sequence is exactly the kind of agent-written biological content the project
bans, and a wrong one would silently produce wrong affinities rather than an
error.
"""

from __future__ import annotations

import hashlib
from collections.abc import Callable
from dataclasses import dataclass
from datetime import date
from pathlib import Path
from typing import TYPE_CHECKING

from chipsim_transport.provenance import Provenance, cited

if TYPE_CHECKING:
    from collections.abc import Mapping, Sequence

UNIPROT_FASTA = "https://rest.uniprot.org/uniprotkb/{accession}.fasta"


class PanelError(RuntimeError):
    """The panel could not be resolved."""


@dataclass(frozen=True)
class PanelMember:
    """One protein in the panel, with its sequence fetched and attributed."""

    gene: str
    accession: str
    sequence: str
    provenance: Provenance

    @property
    def checksum(self) -> str:
        return hashlib.sha256(self.sequence.encode("ascii")).hexdigest()[:16]

    @property
    def length(self) -> int:
        return len(self.sequence)


@dataclass(frozen=True)
class Panel:
    """The fixed set of proteins the LBM arm folds every compound against."""

    members: tuple[PanelMember, ...]

    def __post_init__(self) -> None:
        if not self.members:
            raise PanelError("the panel is empty; the LBM arm has nothing to fold against")

    @property
    def genes(self) -> tuple[str, ...]:
        return tuple(m.gene for m in self.members)

    def feature_names(self, per_member: Sequence[str]) -> tuple[str, ...]:
        """Column names for the concatenated per-member features."""
        return tuple(f"{m.gene}.{name}" for m in self.members for name in per_member)


def load_panel(
    config: Path,
    *,
    fetch: Callable[[str], str] | None = None,
    retrieved: date | None = None,
) -> Panel:
    """Load the panel config and resolve every sequence.

    Args:
        config: YAML naming gene symbols and UniProt accessions.
        fetch: accession -> FASTA text. Defaults to a UniProt HTTP fetch;
            injectable so tests never need the network.

    Raises:
        PanelError: the config is malformed, or a sequence could not be fetched.
            Never falls back to a remembered sequence.
    """
    import yaml

    config = Path(config)
    if not config.is_file():
        raise PanelError(f"no panel config at {config}")

    raw = yaml.safe_load(config.read_text(encoding="utf-8")) or {}
    entries = raw.get("members") or []
    if not entries:
        raise PanelError(f"panel config {config} names no members")

    fetch = fetch or _fetch_uniprot
    retrieved = retrieved or date.today()

    members = []
    for entry in entries:
        members.append(_resolve(entry, fetch=fetch, retrieved=retrieved, config=config))
    return Panel(members=tuple(members))


def _resolve(
    entry: Mapping[str, object],
    *,
    fetch: Callable[[str], str],
    retrieved: date,
    config: Path,
) -> PanelMember:
    try:
        gene = str(entry["gene"])
        accession = str(entry["uniprot"])
    except (KeyError, TypeError) as exc:
        raise PanelError(f"panel entry in {config} needs 'gene' and 'uniprot': {entry!r}") from exc

    try:
        fasta = fetch(accession)
    except Exception as exc:
        raise PanelError(
            f"could not fetch the sequence for {gene} ({accession}): {exc}. "
            "Refusing to continue: there is no bundled fallback sequence, because a "
            "remembered sequence would be agent-written biological content and a "
            "wrong one would silently produce wrong affinities instead of an error"
        ) from exc

    sequence = _parse_fasta(fasta, accession=accession)

    return PanelMember(
        gene=gene,
        accession=accession,
        sequence=sequence,
        provenance=cited(
            source=f"UniProt {accession}",
            quote=f"{len(sequence)} aa, sha256[:16]={hashlib.sha256(sequence.encode()).hexdigest()[:16]}",
            retrieved=retrieved,
        ),
    )


def _parse_fasta(text: str, *, accession: str) -> str:
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    if not lines or not lines[0].startswith(">"):
        raise PanelError(f"UniProt response for {accession} is not FASTA")
    sequence = "".join(lines[1:])
    if not sequence or not sequence.isalpha():
        raise PanelError(f"UniProt response for {accession} carries no usable sequence")
    return sequence.upper()


def _fetch_uniprot(accession: str) -> str:
    import requests

    response = requests.get(UNIPROT_FASTA.format(accession=accession), timeout=30)
    response.raise_for_status()
    return response.text
