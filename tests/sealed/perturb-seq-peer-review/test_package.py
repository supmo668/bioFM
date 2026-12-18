"""R4 package: `check.py all` against T4.1, T4.2 and T4.3 (CONA-207).

Spec only: AND.md C4 (`PR/package/<venue-slug>/`: manuscript in venue format, `cover_letter.md`, `statements.yaml`,
`form_guide.md`, `checklist.yaml`), C7 (`build/anon/paper.pdf` for a double-blind venue), D4 (a check on the built
PDF's text and metadata), Failure handling ("The anonymised PDF still names the author or a self-link: C9 fails"),
Resource requirements (`pdftotext`, for the anonymisation check), Per-requirement spec R4 (T4.1, T4.2, T4.3) and
PLAN.md tasks 4.1 and 4.2 ("a fixture PDF text holding the author's name or a paper DOI fails"; "a missing
statement key or a `met: false` item fails").

Fixture conventions (readings, stated so a failure can be traced to one of them):

- Every test builds a whole phase-4 state: `venues.yaml` with `tmlr` chosen (approvals row 12), the package in
  `package/tmlr/`, and a valid evidence index for `tmlr` (T5.1), so that `check.py all` has nothing else to fail
  on. A breach is asserted on `check.py all` only: C9 fixes that `all` runs every deliverable present, and the
  contract does not name the package subcommand.
- The package's manuscript PDF is `package/<slug>/manuscript.pdf` (CR17, ruled on CONA-207; T4.1 and C4 said
  only "the manuscript PDF"). The suite writes the PDF there and, for C7, the same bytes to
  `projects/perturb-seq-eval/build/anon/paper.pdf`; for a double-blind venue the anonymised PDF is those bytes.
  The missing-PDF test removes only the package's `manuscript.pdf` (the build copy is not part of the package),
  and a package that holds the PDF under another name (`paper.pdf`) fails T4.1.
- The five T4.1 statement keys are `data_and_code_availability`, `prior_versions`, `preregistration`,
  `language_model_assistance` and `competing_interests`; each holds a mapping whose `text` is the statement.
  A key whose value is empty, or whose `text` is empty, is empty.
- `checklist.yaml` is `items: [{item, source_url, met}]`; every URL is `https://` (Data & state).
- The author's identity is the one `CITATION.cff` records (name, ORCID, affiliation, `repository-code`); the
  GitHub handle is the owner in that URL. The fixture's `CITATION.cff` carries the same values.
- The fixture PDF is written by the suite with a compressed content stream, so its text is visible only to a
  text extractor. Every T4.3 test that needs the check to read a double-blind PDF skips, naming the missing
  tool, when `pdftotext` (and for a metadata case `pdfinfo`) is not on PATH: it never passes without them.
"""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

from prs_helpers import (
    ANON_INFO,
    ANON_TEXT,
    CHECK,
    AUTHOR_AFFILIATION,
    AUTHOR_NAME,
    AUTHOR_ORCID,
    CONCEPT_DOI,
    FIGSHARE_DOIS,
    GITHUB_HANDLE,
    REPOSITORY_URL,
    V063_DOI,
    ZENODO_VERSION_DOIS,
    assert_fails,
    assert_passes,
    build_pdf,
    citation_cff_with_authors,
    valid_venues,
)

pytestmark = pytest.mark.v2r_category("peer-review-package")

SLUG = "tmlr"
STATEMENT_KEYS = [
    "data_and_code_availability",
    "prior_versions",
    "preregistration",
    "language_model_assistance",
    "competing_interests",
]

PDFTOTEXT = shutil.which("pdftotext")
PDFINFO = shutil.which("pdfinfo")
needs_pdftotext = pytest.mark.skipif(
    PDFTOTEXT is None, reason="pdftotext is not on PATH: the T4.3 check of a built PDF cannot be exercised")
needs_pdfinfo = pytest.mark.skipif(
    PDFTOTEXT is None or PDFINFO is None,
    reason="pdftotext or pdfinfo is not on PATH: the T4.3 check of a built PDF's metadata cannot be exercised")


# ------------------------------------------------------------------ fixture builders
def statements() -> dict:
    return {
        "data_and_code_availability": {"text": "Code and data are released with the archived version."},
        "prior_versions": {"text": f"Earlier versions are archived on Zenodo ({CONCEPT_DOI}) and Figshare."},
        "preregistration": {"text": "The study was pre-registered before the run; five amendments are listed."},
        "language_model_assistance": {"text": "A language model assisted with wording; the author checked it."},
        "competing_interests": {"text": "The author declares no competing interests."},
    }


def checklist() -> dict:
    return {"items": [
        {"item": "Submission uses the venue's LaTeX stylefile", "source_url": "https://jmlr.org/tmlr/author-guide.html",
         "met": True},
        {"item": "The submission is anonymised", "source_url": "https://jmlr.org/tmlr/author-guide.html",
         "met": True},
        {"item": "A first-page footnote discloses language-model use", "source_url": "https://jmlr.org/tmlr/faq.html",
         "met": True},
    ]}


def evidence_index(venue: dict) -> dict:
    """T5.1 for the chosen venue: its policy and board items are the venue's proof captures."""
    pr, eb = venue["proof"]["peer_review"], venue["proof"]["editorial_board"]
    return {"items": [
        {"kind": "policy", "source_url": pr["url"], "captured_at": pr["captured_at"], "file": pr["file"],
         "sha256": pr["sha256"]},
        {"kind": "board", "source_url": eb["url"], "captured_at": eb["captured_at"], "file": eb["file"],
         "sha256": eb["sha256"]},
    ]}


def pdf_paths(repo) -> list[Path]:
    pkg = repo.pr / "package" / SLUG
    return [pkg / "manuscript.pdf", repo.project / "build" / "anon" / "paper.pdf"]


def write_pdf(repo, data: bytes) -> None:
    for path in pdf_paths(repo):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)


def phase4(repo, *, blind: str = "single", pdf: bytes | None = None) -> dict:
    """A complete phase-4 state for `tmlr`; returns the venues document written."""
    repo.write_project("CITATION.cff", citation_cff_with_authors())
    venues = valid_venues(repo)
    tmlr = next(v for v in venues["shortlist"] if v["slug"] == SLUG)
    if blind == "double":
        tmlr["blind"] = "double"
        tmlr["anonymised_copy_with_public_version"] = "allows"
        venues["archive_timing"] = "before"
    repo.write_yaml("venues.yaml", venues)
    repo.write_yaml(f"evidence/{SLUG}/index.yaml", evidence_index(tmlr))
    pkg = f"package/{SLUG}"
    write_pdf(repo, pdf if pdf is not None else build_pdf(ANON_TEXT, ANON_INFO))
    repo.write(f"{pkg}/cover_letter.md", "# Cover letter\n\nWe submit the manuscript for review.\n", base=repo.pr)
    repo.write(f"{pkg}/form_guide.md", "# Form guide\n\nTitle, abstract and keywords for the venue's form.\n",
               base=repo.pr)
    repo.write_yaml(f"{pkg}/statements.yaml", statements())
    repo.write_yaml(f"{pkg}/checklist.yaml", checklist())
    return venues


def pdf_text(data: bytes, tmp_path: Path) -> str:
    """The suite's own read of a fixture PDF, to show the fixture holds what a test says it holds."""
    p = tmp_path / "probe.pdf"
    p.write_bytes(data)
    out = subprocess.run([PDFTOTEXT, str(p), "-"], capture_output=True, text=True, timeout=60)
    assert out.returncode == 0, f"pdftotext could not read the fixture PDF: {out.stderr}"
    return out.stdout


# ------------------------------------------------------------------ positive controls
def test_t4_1_complete_package_passes(repo):
    """T4.1, T4.2: a single-blind venue's package with the PDF, the four files and five non-empty statements passes."""
    phase4(repo)
    assert_passes(repo.check("all"))


@needs_pdftotext
def test_t4_3_clean_anonymised_pdf_passes(repo, tmp_path):
    """T4.3: for a double-blind venue, a PDF whose text and metadata name none of the identifying items passes."""
    data = build_pdf(ANON_TEXT, ANON_INFO)
    text = pdf_text(data, tmp_path)
    assert "Anonymous authors" in text, "the fixture PDF's text must be readable by pdftotext"
    phase4(repo, blind="double", pdf=data)
    assert_passes(repo.check("all"))


def test_t4_3_single_blind_venue_may_name_the_author(repo):
    """T4.3 applies only to a double-blind venue: a single-blind package's PDF may name the author and the DOI."""
    data = build_pdf(ANON_TEXT + [f"{AUTHOR_NAME}, {AUTHOR_AFFILIATION}", f"https://doi.org/{V063_DOI}"],
                     {"Author": AUTHOR_NAME})
    phase4(repo, blind="single", pdf=data)
    assert_passes(repo.check("all"))


# ------------------------------------------------------------------ T4.1
@pytest.mark.parametrize("name", ["manuscript.pdf", "cover_letter.md", "statements.yaml", "form_guide.md"])
def test_t4_1_missing_package_file_fails(repo, name):
    """T4.1: the package directory has the manuscript PDF, cover_letter.md, statements.yaml and form_guide.md."""
    phase4(repo)
    (repo.pr / "package" / SLUG / name).unlink()
    assert_fails(repo.check("all"))


def test_t4_1_package_pdf_under_another_name_fails(repo):
    """T4.1 with CR17: the package's manuscript PDF is `package/<slug>/manuscript.pdf`; a package that holds the
    PDF only as `paper.pdf` (C7's build copy still present) does not have it."""
    phase4(repo)
    pkg = repo.pr / "package" / SLUG
    (pkg / "manuscript.pdf").rename(pkg / "paper.pdf")
    assert (repo.project / "build" / "anon" / "paper.pdf").is_file()
    assert_fails(repo.check("all"))


@pytest.mark.parametrize("key", STATEMENT_KEYS)
def test_t4_1_missing_statement_key_fails(repo, key):
    """T4.1: statements.yaml holds all five keys (PLAN 4.2: a missing statement key fails)."""
    phase4(repo)
    data = statements()
    del data[key]
    repo.write_yaml(f"package/{SLUG}/statements.yaml", data)
    assert_fails(repo.check("all"))


@pytest.mark.parametrize("key", STATEMENT_KEYS)
@pytest.mark.parametrize("empty", ["empty_string", "null", "empty_text"])
def test_t4_1_empty_statement_fails(repo, key, empty):
    """T4.1: all five statement keys are non-empty (an empty value, a null, or a statement with empty `text`)."""
    phase4(repo)
    data = statements()
    data[key] = {"empty_string": "", "null": None, "empty_text": {"text": ""}}[empty]
    repo.write_yaml(f"package/{SLUG}/statements.yaml", data)
    assert_fails(repo.check("all"))


def test_t4_1_statements_not_a_mapping_fails(repo):
    """T4.1: a statements.yaml that is not a mapping of the five keys fails."""
    phase4(repo)
    repo.write(f"package/{SLUG}/statements.yaml", "- just a list\n- of lines\n", base=repo.pr)
    assert_fails(repo.check("all"))


# ------------------------------------------------------------------ T4.2
def test_t4_2_missing_checklist_fails(repo):
    """T4.2 with C4: the package holds checklist.yaml."""
    phase4(repo)
    (repo.pr / "package" / SLUG / "checklist.yaml").unlink()
    assert_fails(repo.check("all"))


@pytest.mark.parametrize("index", [0, 2])
def test_t4_2_met_false_fails(repo, index):
    """T4.2: any item with `met: false` fails, wherever it sits in the list."""
    phase4(repo)
    data = checklist()
    data["items"][index]["met"] = False
    repo.write_yaml(f"package/{SLUG}/checklist.yaml", data)
    assert_fails(repo.check("all"))


@pytest.mark.parametrize("bad", ["missing", "string_true", "null"])
def test_t4_2_met_not_true_fails(repo, bad):
    """T4.2: each item has `met: true`; a missing `met`, the string "true" or a null is not `met: true`."""
    phase4(repo)
    data = checklist()
    if bad == "missing":
        del data["items"][1]["met"]
    else:
        data["items"][1]["met"] = {"string_true": "true", "null": None}[bad]
    repo.write_yaml(f"package/{SLUG}/checklist.yaml", data)
    assert_fails(repo.check("all"))


@pytest.mark.parametrize("bad", ["missing", "empty", "http"])
def test_t4_2_item_without_https_source_url_fails(repo, bad):
    """T4.2: each item has its source URL; Data & state: every URL is https://."""
    phase4(repo)
    data = checklist()
    if bad == "missing":
        del data["items"][1]["source_url"]
    else:
        data["items"][1]["source_url"] = {"empty": "", "http": "http://jmlr.org/tmlr/author-guide.html"}[bad]
    repo.write_yaml(f"package/{SLUG}/checklist.yaml", data)
    assert_fails(repo.check("all"))


# ------------------------------------------------------------------ T4.3
IDENTIFYING = {
    "author_name": AUTHOR_NAME,
    "orcid": AUTHOR_ORCID,
    "affiliation": AUTHOR_AFFILIATION,
    "github_handle": f"github.com/{GITHUB_HANDLE}",
    "repository_url": REPOSITORY_URL,
    "zenodo_concept_doi": CONCEPT_DOI,
    "zenodo_v063_doi": V063_DOI,
    "zenodo_v1_doi": ZENODO_VERSION_DOIS[0],
    "figshare_doi": FIGSHARE_DOIS[0],
    "figshare_version_doi": FIGSHARE_DOIS[-1],
}


@needs_pdftotext
@pytest.mark.parametrize("what", sorted(IDENTIFYING))
def test_t4_3_identifying_text_in_anonymised_pdf_fails(repo, tmp_path, what):
    """T4.3: the double-blind PDF's text holds none of the author's name, ORCID, affiliation, GitHub handle,
    repository URL, or any of the paper's Zenodo or Figshare DOIs (PLAN 4.1)."""
    needle = IDENTIFYING[what]
    data = build_pdf(ANON_TEXT + [f"Acknowledgements and links: {needle}"], ANON_INFO)
    assert needle in pdf_text(data, tmp_path), "the fixture PDF's text must hold the identifying item"
    phase4(repo, blind="double", pdf=data)
    assert_fails(repo.check("all"))


@needs_pdftotext
def test_t4_3_bare_github_handle_in_anonymised_pdf_fails(repo, tmp_path):
    """T4.3: the GitHub handle alone, outside any URL, names the author."""
    data = build_pdf(ANON_TEXT + [f"Thanks to @{GITHUB_HANDLE} for the scripts."], ANON_INFO)
    assert GITHUB_HANDLE in pdf_text(data, tmp_path)
    phase4(repo, blind="double", pdf=data)
    assert_fails(repo.check("all"))


@needs_pdfinfo
@pytest.mark.parametrize("field,value", [
    ("Author", AUTHOR_NAME),
    ("Subject", f"https://doi.org/{CONCEPT_DOI}"),
    ("Keywords", REPOSITORY_URL),
])
def test_t4_3_identifying_metadata_in_anonymised_pdf_fails(repo, tmp_path, field, value):
    """T4.3: the double-blind PDF's metadata, as well as its text, names none of the identifying items."""
    info = dict(ANON_INFO)
    info[field] = value
    data = build_pdf(ANON_TEXT, info)
    text = pdf_text(data, tmp_path)
    assert value not in text, "the identifying item must be in the metadata only, not in the page text"
    phase4(repo, blind="double", pdf=data)
    assert_fails(repo.check("all"))


def test_t4_3_double_blind_check_does_not_pass_without_pdftotext(repo, tmp_path):
    """T4.3 with Resource requirements (pdftotext, for the anonymisation check): when pdftotext cannot be run, a
    double-blind package whose PDF names the author is not accepted (the check may not pass on what it did not
    read)."""
    data = build_pdf(ANON_TEXT + [f"{AUTHOR_NAME}, {AUTHOR_AFFILIATION}"], {"Author": AUTHOR_NAME})
    phase4(repo, blind="double", pdf=data)
    bindir = tmp_path / "bin"
    bindir.mkdir()
    for tool in ("git", "sh", "env"):
        found = shutil.which(tool)
        if found:
            os.symlink(found, bindir / tool)
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    env["GIT_CONFIG_NOSYSTEM"] = "1"
    env["PATH"] = str(bindir)
    proc = subprocess.run([sys.executable, str(CHECK), "all", "--root", str(repo.root), "--pr-dir", str(repo.pr)],
                          capture_output=True, text=True, cwd=repo.root, timeout=300, env=env)
    assert proc.returncode != 0, (
        f"a double-blind PDF that names the author passed with pdftotext off PATH\nstdout:\n{proc.stdout}\n"
        f"stderr:\n{proc.stderr}")


def test_schema_package_fixture_pdf_is_a_pdf():
    """C4 fixture sanity: the suite's PDF starts with the PDF header and keeps its page text compressed."""
    data = build_pdf(ANON_TEXT + [AUTHOR_NAME], {"Author": "Anonymous"})
    assert data.startswith(b"%PDF-")
    assert AUTHOR_NAME.encode() not in data
