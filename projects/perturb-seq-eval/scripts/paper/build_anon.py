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
reports the main-body page count: the page on which the References begin, the measure F41 uses.

With `--package SLUG` and a clean T4.3, the PDF is copied to
`paper/peer_review/package/SLUG/manuscript.pdf`.

Resources: tectonic, pdftotext and pdfinfo (poppler). A missing one stops the build (exit 2)
and is named; nothing is built another way.
"""

from __future__ import annotations

import argparse
import importlib.util
import shutil
import subprocess
import sys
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


def main_body_pages(text: str) -> int | None:
    """The page (1-based, pages split on form feeds as pdftotext writes them) on which a line
    reading exactly "References" stands: the main body ends there. None when there is none."""
    for i, page in enumerate(text.split("\f"), start=1):
        if any(line.strip() == "References" for line in page.splitlines()):
            return i
    return None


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
    pages = main_body_pages(text)
    print(f"built {pdf} ({args.style} stylefile)")
    print(
        f"main body: {pages} pages (the References begin on page {pages})"
        if pages
        else "main body: not measured (no References heading found in the text)"
    )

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
