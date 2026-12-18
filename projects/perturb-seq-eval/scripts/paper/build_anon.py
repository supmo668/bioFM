#!/usr/bin/env python3
"""Build the anonymised manuscript for a double-blind venue (C7 of
workstreams/perturb-seq-peer-review/AND.md, decision D4; PLAN task 4.1).

    build_anon.py [--style tmlr] [--out build/anon] [--package SLUG]

One source: `paper/paper.tex` reads `\\paperanon` (sets `\\anontrue`: the author block and the
self-links drop out) and `\\venuepreamble` / `\\venuebst` (the venue's stylefile in place of the
article layout). This script copies the paper sources and the vendored stylefile
(`paper/styles/<style>/`, unedited) into `<out>/src`, writes a wrapper `paper_anon.tex` that
defines those three macros and inputs `paper.tex`, and compiles it with tectonic. It then reads
the built PDF's text and metadata (pdftotext, pdfinfo), runs T4.3 on them (`check.py anon`) and
reports the main-body page count in TMLR's measure ("main content, before references", TMLR FAQ):
the full pages before the one on which the References begin, plus the part of that page above the
References heading, read from the word positions `pdftotext -bbox-layout` gives (CONA-206). The
count is written to `<out>/page_count.json` beside the PDF.

With `--package SLUG` and a clean T4.3, the PDF is copied to
`paper/peer_review/package/SLUG/manuscript.pdf`.

Resources: tectonic, pdftotext and pdfinfo (poppler). A missing one stops the build (exit 2)
and is named; nothing is built another way.
"""

from __future__ import annotations

import argparse
import html
import importlib.util
import json
import math
import re
import shutil
import subprocess
import sys
from collections import Counter
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[2]
PAPER = PROJECT / "paper"
TOOLS = ("tectonic", "pdftotext", "pdfinfo")
# Kept out of the build copy: the peer-review deliverables, the stylefiles (copied flat below)
# and the products of an earlier named build.
SKIP = ("peer_review", "styles", "paper.pdf", "paper.aux", "paper.log", "paper.bbl", "paper.blg")


def _check_module():
    spec = importlib.util.spec_from_file_location(
        "peer_review_check_for_build", PROJECT / "scripts" / "peer_review" / "check.py"
    )
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod  # its dataclasses look their module up while it loads
    try:
        spec.loader.exec_module(mod)
    finally:
        sys.modules.pop(spec.name, None)
    return mod


def wrapper_tex(style: str) -> str:
    """The wrapper that turns the one source into the venue's anonymised build."""
    return "\n".join(
        [
            "% Written by scripts/paper/build_anon.py; not a source file.",
            r"\def\paperanon{}",
            rf"\def\venuepreamble{{\usepackage{{{style}}}}}",
            rf"\def\venuebst{{{style}}}",
            r"\input{paper}",
            "",
        ]
    )


def references_page(text: str) -> int | None:
    """The page (1-based, pages split on form feeds as pdftotext writes them) on which a line
    reading exactly "References" stands. None when there is none. It says where the References
    begin, not how long the main body is: see main_body_length."""
    for i, page in enumerate(text.split("\f"), start=1):
        if any(line.strip() == "References" for line in page.splitlines()):
            return i
    return None


# Kept for callers of the CONA-200 name; it never measured the main body (CONA-206).
main_body_pages = references_page

# A heading this close to the top of the text area is a page that opens with the References: the
# space above it is the heading's own skip, not main-body text.
TOP_SKIP = 0.02
# A running header or footer: a line in the top or bottom tenth of the page.
MARGIN = 0.10


_PAGE_RE = re.compile(r'<page\b[^>]*?\bheight="(?P<h>[\d.]+)"[^>]*>(?P<body>.*?)</page>', re.DOTALL)
_LINE_RE = re.compile(
    r'<line\b[^>]*?\byMin="(?P<y0>[\d.]+)"[^>]*?\byMax="(?P<y1>[\d.]+)"[^>]*>(?P<body>.*?)</line>',
    re.DOTALL,
)
_WORD_RE = re.compile(r"<word\b[^>]*>(.*?)</word>", re.DOTALL)


def _lines(bbox: str) -> list[list[tuple[str, float, float]]] | None:
    """Per page, the (text, yMin, yMax) of each line in `pdftotext -bbox-layout` output, with the
    running header and footer (a line in the top or bottom tenth of the page that recurs on half
    the pages or more, or is only a page number) left out. None when the output is not that."""
    # Read with patterns, not an XML parser: pdftotext writes word text as it finds it, and one
    # control character in a word makes the whole document ill-formed XML.
    pages: list[tuple[float, list[tuple[str, float, float]]]] = []
    for pm in _PAGE_RE.finditer(bbox):
        lines = []
        for lm in _LINE_RE.finditer(pm.group("body")):
            words = [html.unescape(w) for w in _WORD_RE.findall(lm.group("body"))]
            lines.append((" ".join(words).strip(), float(lm.group("y0")), float(lm.group("y1"))))
        pages.append((float(pm.group("h")), lines))
    if not pages:
        return None

    def in_margin(height: float, y0: float, y1: float) -> bool:
        return height > 0 and (y1 <= MARGIN * height or y0 >= (1 - MARGIN) * height)

    seen: Counter[str] = Counter()
    for h, lines in pages:
        seen.update({t for t, y0, y1 in lines if in_margin(h, y0, y1)})
    recurring = {t for t, n in seen.items() if n >= max(2, math.ceil(len(pages) / 2))}
    return [
        [
            (t, y0, y1)
            for t, y0, y1 in lines
            if not (in_margin(h, y0, y1) and (t in recurring or re.fullmatch(r"\d+", t)))
        ]
        for h, lines in pages
    ]


def references_position(bbox: str) -> tuple[int, float] | None:
    """Where the References begin: (page, fraction of that page's text area above the heading).
    The text area is measured on the page before (a full page of main body), from the top of its
    first line to the foot of its last; on page 1, on page 1 itself. None when the output cannot be
    read or no line reads exactly "References"."""
    pages = _lines(bbox)
    if not pages:
        return None
    for i, lines in enumerate(pages):
        heading = next((y0 for t, y0, _ in lines if t == "References"), None)
        if heading is None:
            continue
        frame = pages[i - 1] if i > 0 and pages[i - 1] else lines
        top = min(y0 for _, y0, _ in frame)
        foot = max(y1 for _, _, y1 in frame)
        frac = (heading - top) / (foot - top) if foot > top else 0.0
        return i + 1, min(1.0, max(0.0, frac))
    return None


def main_body_length(page: int, fraction: float) -> dict:
    """The main body in TMLR's measure (FAQ: "up to 12 pages (main content, before references)"):
    `pages` is the full pages before the References page plus the fraction of it above them;
    `tmlr_pages` is the pages the main content reaches into, the number set against 12."""
    frac = 0.0 if fraction < TOP_SKIP else fraction
    length = (page - 1) + frac
    tmlr = page - 1 + (1 if frac > 0 else 0)
    return {
        "references_page": page,
        "fraction_of_references_page": round(frac, 3),
        "pages": round(length, 2),
        "tmlr_pages": tmlr,
        "within_12": tmlr <= 12,
    }


def page_report(text: str, bbox: str | None) -> tuple[str, dict | None]:
    """The page-count line for the build log, and the measure (None when not measured)."""
    pos = references_position(bbox) if bbox else None
    if pos is not None:
        m = main_body_length(*pos)
        verdict = (
            "within TMLR's 12" if m["within_12"] else "over TMLR's 12 (longer review timescale)"
        )
        line = (
            f"main body: {m['tmlr_pages']} pages, main content before references, {verdict}; "
            f"it fills {m['pages']} pages: the References begin "
            f"{m['fraction_of_references_page']:.0%} of the way down page {m['references_page']}"
        )
        return line, m
    page = references_page(text)
    if page is None:
        return "main body: not measured (no References heading found in the text)", None
    line = (
        f"main body: not measured on the page (no word positions); the References begin on page "
        f"{page}, so the main content runs to page {page - 1} or into page {page}"
    )
    return line, None


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--style", default="tmlr", help="vendored stylefile under paper/styles/")
    ap.add_argument("--out", type=Path, default=PROJECT / "build" / "anon")
    ap.add_argument("--package", help="venue slug: copy a clean build into its package")
    args = ap.parse_args(argv)

    missing = [t for t in TOOLS if shutil.which(t) is None]
    if missing:
        print(f"missing resource: {', '.join(missing)} not found on PATH; nothing was built")
        return 2
    style_dir = PAPER / "styles" / args.style
    if not style_dir.is_dir():
        print(f"missing resource: stylefile {style_dir} not found; nothing was built")
        return 2

    out = args.out.resolve()
    src = out / "src"
    if src.exists():
        shutil.rmtree(src)
    shutil.copytree(PAPER, src, ignore=lambda d, names: [n for n in names if n in SKIP])
    for f in style_dir.iterdir():
        if f.suffix in (".sty", ".bst", ".cls"):
            shutil.copy2(f, src / f.name)
    (src / "paper_anon.tex").write_text(wrapper_tex(args.style))

    r = subprocess.run(
        ["tectonic", "--keep-logs", "paper_anon.tex"],
        cwd=src,
        capture_output=True,
        text=True,
        check=False,
    )
    built = src / "paper_anon.pdf"
    if r.returncode or not built.is_file():
        print(f"tectonic failed (exit {r.returncode}); see {src / 'paper_anon.log'}")
        print(r.stdout[-2000:] + r.stderr[-2000:])
        return 1
    pdf = out / "paper.pdf"
    shutil.copy2(built, pdf)

    text = subprocess.run(
        ["pdftotext", "-enc", "UTF-8", str(pdf), "-"], capture_output=True, check=True
    ).stdout.decode("utf-8", "replace")
    (out / "paper.txt").write_text(text)
    bbox = subprocess.run(
        ["pdftotext", "-bbox-layout", "-enc", "UTF-8", str(pdf), "-"],
        capture_output=True,
        check=False,
    )
    bbox_text = bbox.stdout.decode("utf-8", "replace") if bbox.returncode == 0 else None
    if bbox_text is not None:
        (out / "paper.bbox.html").write_text(bbox_text)
    line, measure = page_report(text, bbox_text)
    (out / "page_count.json").write_text(json.dumps(measure, indent=2) + "\n")
    print(f"built {pdf} ({args.style} stylefile)")
    print(line)

    check = _check_module()
    lines: list[str] = []
    code = check.main(
        ["anon", "--root", str(PROJECT.parents[1]), "--pdf", str(pdf)], out=lines.append
    )
    for ln in lines:
        print(ln)
    if code:
        print("T4.3 fails: the build is not anonymous; nothing was packaged")
        return 1
    print("T4.3: clean")
    if args.package:
        dest = PAPER / "peer_review" / "package" / args.package / check.MANUSCRIPT_PDF
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(pdf, dest)
        print(f"packaged {dest}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
