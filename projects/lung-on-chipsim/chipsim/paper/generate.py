"""Generated tables and figures (U-006). Nothing in ``paper/tables`` or ``paper/figures`` is drawn
by hand.

Tables are LaTeX (``booktabs``); figures are pgfplots source (``.tex``) compiled with the paper,
so the generator needs no plotting dependency and every output is a deterministic text file:
two runs over the same tracked files are byte-identical.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from chipsim.harmonize.roster import load_poc_roster
from chipsim.paper.claims import (
    ROSTER,
    ClaimsManifest,
    adjudication_frame,
    build_manifest,
    source_class,
)
from chipsim.paper.ledgers import (
    BAR_MEASURED,
    BAR_NOT_TARGET_SITE,
    BAR_WRONG_SOURCE,
    REAUDIT_LEDGER,
    EvidenceBarRow,
    evidence_bar_rows,
)
from chipsim.paper.render import GENERATED_HEADER, render_macros, tex_escape

#: File names the manuscript ``\\input``s, relative to the paper directory.
ADJUDICATION_TABLE = Path("tables/adjudication_outcome.tex")
EVIDENCE_BAR_TABLE = Path("tables/evidence_bars.tex")
ADJUDICATION_FIGURE = Path("figures/fig_adjudication_outcome.tex")
EVIDENCE_BAR_FIGURE = Path("figures/fig_evidence_bars.tex")
CLAIMS_MACROS = Path("sections/generated_claims.tex")
CLAIMS_JSON = Path("data/claims.json")

#: Display order of the three bars and of the three verdicts.
BAR_ORDER: tuple[str, ...] = (BAR_MEASURED, BAR_NOT_TARGET_SITE, BAR_WRONG_SOURCE)
VERDICTS: tuple[tuple[str, str], ...] = (
    ("yes", "Substrate (yes)"),
    ("no", "Non-substrate (no)"),
    ("unknown", "Unknown"),
)
SOURCE_LABELS = {"literature": "literature DOI", "regulatory": "FDA review, NDA id"}


@dataclass(frozen=True)
class SettledVerdict:
    """One roster row whose P-gp verdict is yes or no, with the source class it rests on."""

    compound: str
    verdict: str
    source_class: str
    source: str


def settled_verdicts(project_root: Path) -> tuple[SettledVerdict, ...]:
    """Every yes/no row of the tracked adjudication, named by its roster public name.

    The join is on the key, which is used and never printed (R3).
    """
    roster = load_poc_roster(project_root / ROSTER)
    names = dict(zip(roster["canonical_inchikey"], roster["name"], strict=True))
    frame = adjudication_frame(project_root)
    out: list[SettledVerdict] = []
    for key, label, evidence in zip(
        frame["canonical_inchikey"], frame["adjudicated_label"], frame["evidence_doi"], strict=True
    ):
        if label not in ("yes", "no"):
            continue
        if key not in names:
            raise ValueError("an adjudicated row has no roster entry; refusing to print it unnamed")
        out.append(SettledVerdict(names[key], label, source_class(evidence), evidence.strip()))
    return tuple(sorted(out, key=lambda v: (v.verdict != "yes", v.compound.casefold())))


def _v(manifest: ClaimsManifest, key: str) -> str:
    return f"{manifest.get(key).value:,}"


def adjudication_table(manifest: ClaimsManifest, settled: tuple[SettledVerdict, ...] = ()) -> str:
    """The P-gp adjudication outcome by verdict, every cell a manifest value.

    Literature-only and combined (literature plus FDA review documents) counts side by side, and
    the number of each combined verdict resting on an FDA review. ``settled`` lists each yes/no
    verdict with its source class and source id (a DOI or an FDA NDA id).
    """
    lines = [
        GENERATED_HEADER,
        "\\begin{table}[t]\n",
        "\\centering\n",
        (
            "\\caption{P-gp substrate adjudication of the roster by verdict. \\emph{Literature only}: "
            "verdicts resting on a literature DOI, every other row unknown. \\emph{Combined}: the "
            "tracked adjudication, where FDA review documents (cited by NDA id) settle further rows. "
            "Every regulatory determination is Caco-2 or transfected-cell, i.e.\\ off-tissue. "
            "Generated from \\texttt{configs/pgp\\_adjudication.csv}.}\n"
        ),
        "\\label{tab:adjudication}\n",
        "\\begin{tabular}{lrrr}\n",
        "\\toprule\n",
        "Verdict & Literature only & Combined & of which FDA review \\\\\n",
        "\\midrule\n",
    ]
    for label, title in VERDICTS:
        reg = _v(manifest, f"pgp_{label}_regulatory") if label != "unknown" else "--"
        lines.append(
            f"{title} & {_v(manifest, f'pgp_{label}_literature')} & "
            f"{_v(manifest, f'pgp_{label}')} & {reg} \\\\\n"
        )
    lines += [
        "\\midrule\n",
        f"Searched & {_v(manifest, 'roster_searched')} & {_v(manifest, 'roster_searched')} & \\\\\n",
        "\\bottomrule\n",
        "\\end{tabular}\n",
    ]
    if settled:
        lines += [
            "\n\\vspace{1ex}\n",
            "\\begin{tabular}{lll}\n",
            "\\toprule\n",
            "Compound & Verdict & Source (class) \\\\\n",
            "\\midrule\n",
        ]
        for row in settled:
            lines.append(
                f"{tex_escape(row.compound)} & {row.verdict} & "
                f"\\texttt{{{tex_escape(row.source)}}} "
                f"({SOURCE_LABELS.get(row.source_class, row.source_class)}) \\\\\n"
            )
        lines += ["\\bottomrule\n", "\\end{tabular}\n"]
    lines.append("\\end{table}\n")
    return "".join(lines)


def evidence_bar_table(rows: tuple[EvidenceBarRow, ...]) -> str:
    """One line per roster row naming its bar; the wrong-source rows marked as defects; captioned
    as drafted and unratified per row."""
    ordered = sorted(rows, key=lambda r: (BAR_ORDER.index(r.bar), r.compound.casefold()))
    lines = [
        GENERATED_HEADER,
        "\\begin{table}[t]\n",
        "\\centering\n",
        "\\small\n",
        (
            "\\caption{\\unratified{Per-row verdicts drafted and unratified.} The evidence bar each "
            "roster row's own citation reaches, from the roster re-audit ledger. Only the count at "
            "the measured target-site bar is ratified (it was ruled); the per-row verdicts are the "
            "ledger's drafts. Rows marked $\\dagger$ are disclosed wrong-source defects, retained "
            "in the roster by ruling, not by evidence.}\n"
        ),
        "\\label{tab:evidence-bars}\n",
        "\\begin{tabular}{llp{0.36\\linewidth}}\n",
        "\\toprule\n",
        "Compound & Cited DOI & Evidence bar \\\\\n",
        "\\midrule\n",
    ]
    for row in ordered:
        mark = "$^\\dagger$" if row.defect else ""
        lines.append(
            f"{tex_escape(row.compound)}{mark} & \\texttt{{\\detokenize{{{row.doi}}}}} & "
            f"{tex_escape(row.bar)} \\\\\n"
        )
    lines += ["\\bottomrule\n", "\\end{tabular}\n", "\\end{table}\n"]
    return "".join(lines)


def adjudication_figure(manifest: ClaimsManifest) -> str:
    """pgfplots source of the adjudication outcome."""
    coords = []
    for series in ("literature", None):
        points = " ".join(
            f"({label},{manifest.get(f'pgp_{label}_{series}' if series else f'pgp_{label}').value})"
            for label, _ in VERDICTS
        )
        coords.append(points)
    return "".join(
        [
            GENERATED_HEADER,
            "\\begin{figure}[t]\n",
            "\\centering\n",
            "\\begin{tikzpicture}\n",
            "\\begin{axis}[ybar, bar width=12pt, width=0.8\\linewidth, height=5cm,\n",
            "  symbolic x coords={yes,no,unknown}, xtick=data, ymin=0,\n",
            "  ylabel={compounds}, nodes near coords,\n",
            "  legend style={at={(0.02,0.98)}, anchor=north west}]\n",
            f"\\addplot coordinates {{{coords[0]}}};\n",
            f"\\addplot coordinates {{{coords[1]}}};\n",
            "\\legend{Literature only, Literature and FDA review}\n",
            "\\end{axis}\n",
            "\\end{tikzpicture}\n",
            (
                "\\caption{P-gp verdicts over the roster, from the literature alone and with the FDA "
                "review documents (Table~\\ref{tab:adjudication}).}\n"
            ),
            "\\label{fig:adjudication}\n",
            "\\end{figure}\n",
        ]
    )


def evidence_bar_figure(rows: tuple[EvidenceBarRow, ...]) -> str:
    """pgfplots source of the evidence-bar distribution over the roster."""
    keys = ("measured", "notarget", "wrongsource")
    labels = ("measured", "no target-site", "wrong source")
    counts = [sum(1 for r in rows if r.bar == bar) for bar in BAR_ORDER]
    points = " ".join(f"({n},{key})" for key, n in zip(keys, counts, strict=True))
    return "".join(
        [
            GENERATED_HEADER,
            "\\begin{figure}[t]\n",
            "\\centering\n",
            "\\begin{tikzpicture}\n",
            "\\begin{axis}[xbar, bar width=10pt, width=0.8\\linewidth, height=4.5cm,\n",
            f"  symbolic y coords={{{','.join(keys)}}}, ytick=data, xmin=0,\n",
            f"  yticklabels={{{', '.join(labels)}}},\n",
            "  xlabel={roster rows}, nodes near coords, y dir=reverse]\n",
            f"\\addplot coordinates {{{points}}};\n",
            "\\end{axis}\n",
            "\\end{tikzpicture}\n",
            (
                "\\caption{\\unratified{Per-row verdicts drafted and unratified.} Roster rows by the "
                "evidence bar their own citation reaches (Table~\\ref{tab:evidence-bars}). Only the "
                "measured-bar count is ratified.}\n"
            ),
            "\\label{fig:evidence-bars}\n",
            "\\end{figure}\n",
        ]
    )


def render_all(project_root: Path) -> dict[Path, str]:
    """Every generated file's path (relative to the paper directory) and its content."""
    project_root = Path(project_root)
    manifest = build_manifest(project_root)
    roster = load_poc_roster(project_root / ROSTER)
    repo_root = next(p for p in project_root.resolve().parents if (p / REAUDIT_LEDGER).is_file())
    rows = evidence_bar_rows(repo_root / REAUDIT_LEDGER, roster=list(roster["name"]))
    return {
        CLAIMS_JSON: manifest.to_json(),
        CLAIMS_MACROS: render_macros(manifest),
        ADJUDICATION_TABLE: adjudication_table(manifest, settled_verdicts(project_root)),
        EVIDENCE_BAR_TABLE: evidence_bar_table(rows),
        ADJUDICATION_FIGURE: adjudication_figure(manifest),
        EVIDENCE_BAR_FIGURE: evidence_bar_figure(rows),
    }


def generate(project_root: Path, paper_dir: Path) -> list[Path]:
    """Write the claims macros, both tables and both figures; return the written paths."""
    written: list[Path] = []
    for rel, content in render_all(project_root).items():
        path = Path(paper_dir) / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8", newline="\n")
        written.append(path)
    return written
