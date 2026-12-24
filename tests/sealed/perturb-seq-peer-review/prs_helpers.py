"""Shared fixtures for the sealed suite of workstream perturb-seq-peer-review, phase 1 (CONA-169).

Written from the spec only: workstreams/perturb-seq-peer-review/AND.md (C8, C9, Data & state, T0.1,
T1.1-T1.3, T3.1-T3.6, T3.4b, T6.1-T6.2, T8.1-T8.4) and PLAN.md phase 1 tasks 1.1-1.5 ("Test first"
lines). The implementation is never imported: every test drives the command-line contract

    projects/perturb-seq-eval/scripts/peer_review/check.py <deliverable> [--root DIR] [--pr-dir DIR]
    projects/perturb-seq-eval/scripts/peer_review/citations.py collect --month YYYY-MM [--dry-run] [--sources a,b]

against a throw-away fixture repository built in a temporary directory: a git repo holding the locked
paths at tag ``v0.6.3``, the approvals log, and the deliverable YAML files under the default
``<root>/projects/perturb-seq-eval/paper/peer_review``.

Readings of the contract this suite relies on (stated so a failure can be traced to one of them):

- A capture's ``file`` (venue proof, ``capture_file``) is a relative path. The suite writes it as
  ``evidence/<slug>/<name>`` and places the same bytes both under the PR dir and under the root, so
  either base resolves.
- YAML dates and UTC times are written unquoted (``2026-12-17``, ``2026-12-17T10:00:00Z``), as a person
  writing the file would; a loader sees date/datetime values.
- The approvals log is ``<root>/<context root>/perturb-seq-peer-review/approvals.md``; a row exists when its
  ``| <n> |`` table line does. The context root is where the checkout under test holds that log:
  ``airdlc/context`` (CONA-266), else ``workstreams``. The fixture root uses the same one.
- The "delivery month" of T8.2 is the month the check runs in (the only clock the CLI has).
- A ``stopped`` item's ``card`` names the card (``K1`` .. ``K5``).
"""

from __future__ import annotations

import datetime as dt
import hashlib
import os
import shutil
import subprocess
import sys
from pathlib import Path

import yaml

WS = "perturb-seq-peer-review"
PROJECT_REL = Path("projects/perturb-seq-eval")
PR_REL = PROJECT_REL / "paper" / "peer_review"
SCRIPTS_REL = PROJECT_REL / "scripts" / "peer_review"
# CONA-266 moves workstreams/<ws>/ to airdlc/context/<ws>/ with the same content. New location first.
CONTEXT_ROOTS = (Path("airdlc/context"), Path("workstreams"))

CONCEPT_DOI = "10.5281/zenodo.19716140"
V063_DOI = "10.5281/zenodo.24519260"
ZENODO_VERSION_DOIS = [
    "10.5281/zenodo.19716141",
    "10.5281/zenodo.19721470",
    "10.5281/zenodo.19748260",
    "10.5281/zenodo.20060974",
    "10.5281/zenodo.20074427",
    "10.5281/zenodo.23422745",
    "10.5281/zenodo.24430429",
    "10.5281/zenodo.24518637",
    V063_DOI,
]
FIGSHARE_DOIS = ["10.6084/m9.figshare.32086920"] + [
    f"10.6084/m9.figshare.32086920.v{n}" for n in range(1, 10)
]
# The paper's title is the `title` in projects/perturb-seq-eval/CITATION.cff (AND.md CR11).
PAPER_TITLE = ("Does Multi-Agent Confidence Predict Task Difficulty, or Only React to It? "
               "A Pre-registered Test on Perturb-seq")
PAPER_KEY = "perturb-seq"

# AND.md, C9 lock check: project-relative paths that may not change against tag v0.6.3.
LOCKED_FILES = [
    "paper/PREREGISTRATION.md",
    "artifacts/v0.6.0/results.json",
    "configs/runs/v060.yaml",
    "scripts/paper/fill_v060_numbers.py",
    "scripts/paper/fill_v060_exploratory.py",
    "scripts/paper/make_v060_figures.py",
    "paper/sections/generated_numbers.tex",
    "paper/sections/generated_exploratory.tex",
]
UNLOCKED_FILES = [
    "paper/paper.tex",
    "paper/sections/introduction.tex",
    "paper/references.bib",
    "paper/README.md",
    "paper/SUBMISSION.md",
]
# AND.md T2.2: the two reproduction tests are pytest files (C9 counts their `assert` statements per test
# function), so the fixture holds them as Python, never as placeholder text. A change to them is a
# T2.2/T2.3 matter (a change_list entry, no fewer asserts), not the lock check's: they are not in
# UNLOCKED_FILES, whose edits the lock check must pass with no change_list.yaml present.
REPRO_TESTS = {
    "tests/test_fill_v060_numbers.py": "def test_numbers():\n    assert 1 == 1\n    assert 2 == 2\n",
    "tests/test_fill_v060_exploratory.py": "def test_exploratory():\n    assert 'a' == 'a'\n",
}

APPROVALS_HEADER = """# Approval log — perturb-seq-peer-review

<!-- Written only by tools/approval-log. Rows are never edited: a correction is a new row (Corrects = the row it fixes). A 'Human' route carries its evidence. -->

| # | Date | Decision | Route | By | Evidence | Corrects |
|---|---|---|---|---|---|---|
"""
ROW_6 = (
    "| 6 | 2026-12-15 | Q1: the Caltech paper is left out of this ticket; it is not reviewed or submitted "
    "until the author opens a ticket for it | principal | Human | quote: \"Leave it out for now\"; session: "
    "paperclip interaction eebb5707-133c-41a6-b340-e9f9fab9f8e4 on CONA-146 |  |"
)


def _row(n: int, decision: str, human: bool = False) -> str:
    if human:
        return (f"| {n} | 2026-12-15 | {decision} | principal | Human | quote: \"accepted\"; session: "
                f"paperclip interaction 0000000{n}-0000-0000-0000-000000000000 on CONA-146 |  |")
    return f"| {n} | 2026-12-15 | {decision} | assumed | Agent · assumed | unconfirmed — on the L0's Decisions needed |  |"


def approvals_text(*, row6: str | None = ROW_6, rows: int = 13) -> str:
    lines = []
    for n in range(1, rows + 1):
        if n == 6:
            if row6 is not None:
                lines.append(row6)
        elif n in (7, 12):
            lines.append(_row(n, "PVR approved" if n == 7 else "Blueprint approved", human=True))
        else:
            lines.append(_row(n, f"D{n}: fixture decision {n}"))
    return APPROVALS_HEADER + "\n".join(lines) + "\n"


# ---------------------------------------------------------------- YAML with unquoted dates and times
class Date(str):
    """An ISO date written unquoted in YAML."""


class Time(str):
    """A UTC ISO 8601 time written unquoted in YAML."""


class _Dumper(yaml.SafeDumper):
    pass


def _represent_ts(dumper: yaml.SafeDumper, value: str):
    return dumper.represent_scalar("tag:yaml.org,2002:timestamp", str(value))


_Dumper.add_representer(Date, _represent_ts)
_Dumper.add_representer(Time, _represent_ts)


def dump_yaml(data) -> str:
    return yaml.dump(data, Dumper=_Dumper, sort_keys=False, allow_unicode=True, default_flow_style=False)


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


# ---------------------------------------------------------------- locating the code under test
def _find_repo() -> Path:
    env = os.environ.get("PEER_REVIEW_REPO")
    if env:
        return Path(env).resolve()
    here = Path(__file__).resolve()
    for parent in here.parents:
        if (parent / PROJECT_REL).is_dir() and any((parent / r).is_dir() for r in CONTEXT_ROOTS):
            return parent
    # The referee may stage this directory outside the checkout; fall back to the cwd's git top.
    out = subprocess.run(["git", "rev-parse", "--show-toplevel"], capture_output=True, text=True)
    return Path(out.stdout.strip() or ".").resolve()


def find_approvals_rel(repo: Path) -> Path:
    """Where ``repo`` holds this workstream's approvals log, new location first.

    Neither location is an error, never a default: a fixture log written where the checker does not look
    would let every "must fail" approvals test pass without checking anything."""
    for root in CONTEXT_ROOTS:
        rel = root / WS / "approvals.md"
        if (repo / rel).is_file():
            return rel
    raise RuntimeError(f"no {WS}/approvals.md under any of {[r.as_posix() for r in CONTEXT_ROOTS]} in {repo}")


REPO = _find_repo()
APPROVALS_REL = find_approvals_rel(REPO)
CHECK = REPO / SCRIPTS_REL / "check.py"
CITATIONS = REPO / SCRIPTS_REL / "citations.py"


# ---------------------------------------------------------------- git fixture repo
_GIT = ["git", "-c", "user.name=fixture", "-c", "user.email=fixture@example.invalid",
        "-c", "commit.gpgsign=false", "-c", "tag.gpgsign=false", "-c", "core.hooksPath=/dev/null",
        "-c", "init.defaultBranch=main"]


def clean_env() -> dict[str, str]:
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    env["GIT_CONFIG_NOSYSTEM"] = "1"
    return env


def git(root: Path, *args: str) -> str:
    out = subprocess.run(_GIT + list(args), cwd=root, capture_output=True, text=True, env=clean_env())
    if out.returncode != 0:
        raise RuntimeError(f"git {' '.join(args)} failed: {out.stderr}")
    return out.stdout.strip()


class FixtureRepo:
    """A minimal repository root as check.py sees it through --root."""

    def __init__(self, root: Path):
        self.root = root
        self.project = root / PROJECT_REL
        self.pr = root / PR_REL
        self.approvals = root / APPROVALS_REL

    # -- files
    def write(self, rel: str | Path, text: str, *, base: Path | None = None) -> Path:
        path = (base or self.root) / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
        return path

    def write_project(self, rel: str, text: str) -> Path:
        return self.write(rel, text, base=self.project)

    def write_yaml(self, name: str, data) -> Path:
        return self.write(name, dump_yaml(data), base=self.pr)

    def capture(self, rel: str, text: str) -> str:
        """Write a captured file at ``rel`` under both the PR dir and the root; return its sha256."""
        data = text.encode("utf-8")
        for base in (self.pr, self.root):
            p = base / rel
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_bytes(data)
        return sha256_bytes(data)

    # -- git
    def commit(self, message: str) -> str:
        git(self.root, "add", "-A")
        git(self.root, "commit", "-q", "--allow-empty", "-m", message)
        return git(self.root, "rev-parse", "HEAD")

    # -- running the CLI
    def check(self, deliverable: str, *, pr_dir: Path | bool = True, cwd: Path | None = None
              ) -> subprocess.CompletedProcess:
        args = [sys.executable, str(CHECK), deliverable, "--root", str(self.root)]
        if pr_dir is True:
            args += ["--pr-dir", str(self.pr)]
        elif isinstance(pr_dir, Path):
            args += ["--pr-dir", str(pr_dir)]
        return subprocess.run(args, capture_output=True, text=True, cwd=cwd or self.root,
                              timeout=300, env=clean_env())


def violations(proc: subprocess.CompletedProcess) -> list[str]:
    return [ln for ln in proc.stdout.splitlines() if ln.strip()]


def assert_passes(proc: subprocess.CompletedProcess) -> None:
    assert proc.returncode == 0, (
        f"expected exit 0, got {proc.returncode}\nstdout:\n{proc.stdout}\nstderr:\n{proc.stderr}")


def assert_fails(proc: subprocess.CompletedProcess) -> None:
    assert proc.returncode == 1, (
        f"expected exit 1, got {proc.returncode}\nstdout:\n{proc.stdout}\nstderr:\n{proc.stderr}")
    assert violations(proc), "exit 1 must print at least one violation line on stdout"


def citation_cff_text() -> str:
    """The fixture's CITATION.cff: CR11 reads the paper's title from it."""
    return ("cff-version: 1.2.0\n"
            "message: If you use this software, please cite it.\n"
            "title: >-\n"
            "  Does Multi-Agent Confidence Predict Task Difficulty, or Only React to It?\n"
            "  A Pre-registered Test on Perturb-seq\n"
            f"doi: {CONCEPT_DOI}\n"
            "type: software\n")


def _build_repo(tmp_path: Path) -> FixtureRepo:
    root = tmp_path / "repo"
    root.mkdir()
    git(root, "init", "-q")
    repo = FixtureRepo(root)
    for rel in LOCKED_FILES + UNLOCKED_FILES:
        repo.write_project(rel, f"% fixture content of {rel} at v0.6.3\n")
    for rel, text in REPRO_TESTS.items():
        repo.write_project(rel, text)
    repo.write_project("CITATION.cff", citation_cff_text())
    repo.write(APPROVALS_REL, approvals_text())
    repo.commit("fixture: manuscript 0.6.3")
    git(root, "tag", "-a", "v0.6.3", "-m", "v0.6.3")
    repo.pr.mkdir(parents=True, exist_ok=True)
    return repo


def build_repo(tmp_path: Path) -> FixtureRepo:
    """A clean fixture root: the lock is clean, approvals rows 1-13 exist (row 6 with its card), PR/ is empty."""
    return _build_repo(tmp_path)


# ---------------------------------------------------------------- valid deliverable documents
def _venue(repo: FixtureRepo, slug: str, name: str, domains: list[str], policy_url: str, board_url: str,
           *, blind: str = "single", type_: str = "journal") -> dict:
    pol = f"evidence/{slug}/peer_review_policy.txt"
    brd = f"evidence/{slug}/editorial_board.txt"
    pol_sha = repo.capture(pol, f"{name} peer review policy page, captured for the fixture.\n")
    brd_sha = repo.capture(brd, f"{name} editorial board page, captured for the fixture.\n")
    return {
        "slug": slug,
        "name": name,
        "domains": domains,
        "type": type_,
        "fit": f"{name} publishes evaluations of machine-learning methods; the paper fits its scope.",
        "fee": "none",
        "prior_publication": "allows",
        "prior_publication_source": policy_url,
        "preprint_policy": "Preprints on arXiv, Zenodo and similar servers are allowed.",
        "anonymised_copy_with_public_version": "allows" if blind == "double" else "n/a",
        "first_decision_time": "about two months",
        "next_deadline": Date("2027-01-22"),
        "indexing": "DBLP, Google Scholar",
        "blind": blind,
        "proof": {
            "peer_review": {"url": policy_url, "captured_at": Time("2026-12-17T10:00:00Z"),
                            "file": pol, "sha256": pol_sha},
            "editorial_board": {"url": board_url, "captured_at": Time("2026-12-17T10:05:00Z"),
                                "file": brd, "sha256": brd_sha},
        },
    }


def valid_venues(repo: FixtureRepo) -> dict:
    """Five counting venues, one of them double-blind with an allowed anonymised copy; tmlr chosen (row 12)."""
    shortlist = [
        _venue(repo, "tmlr", "Transactions on Machine Learning Research", ["jmlr.org", "openreview.net"],
               "https://jmlr.org/tmlr/editorial-policies.html", "https://www.jmlr.org/tmlr/editorial-board.html"),
        _venue(repo, "plos-one", "PLOS ONE", ["plos.org"],
               "https://journals.plos.org/plosone/s/editorial-and-peer-review-process",
               "https://journals.plos.org/plosone/s/editorial-board"),
        _venue(repo, "sci-rep", "Scientific Reports", ["nature.com"],
               "https://www.nature.com/srep/journal-policies/editorial-policies",
               "https://www.nature.com/srep/about/editors"),
        _venue(repo, "ismb-eccb-2027", "ISMB/ECCB 2027", ["iscb.org"],
               "https://www.iscb.org/ismbeccb2027/call-for-papers", "https://www.iscb.org/ismbeccb2027/committees",
               type_="conference"),
        _venue(repo, "icml-2027", "ICML 2027", ["icml.cc"],
               "https://icml.cc/Conferences/2027/CallForPapers", "https://icml.cc/Conferences/2027/Committees",
               blind="double", type_="conference"),
    ]
    return {
        "shortlist": shortlist,
        "excluded": [
            {"name": "Journal of Computational Results",
             "reason": "predatory signal: listed on a predatory-journal watch list"},
            {"name": "Bioinformatics Letters",
             "reason": "prior_publication: forbids (a posted preprint counts as prior publication)"},
        ],
        "recommended_by_author": [],
        "chosen": {"slug": "tmlr", "approvals_row": 12, "date": Date("2026-12-17")},
        "history": [],
    }


def sixth_venue(repo: FixtureRepo) -> dict:
    return _venue(repo, "jmlr", "Journal of Machine Learning Research", ["jmlr.org"],
                  "https://www.jmlr.org/author-info.html", "https://www.jmlr.org/editorial-board.html")


SECTIONS = ["findings_support", "statistics", "limits", "references", "language"]


def finding(fid: str, section: str, severity: str = "minor", status: str = "open", **extra) -> dict:
    f = {
        "id": fid,
        "section": section,
        "location": f"sec. {int(fid[1:]) % 7 + 1}.2, para 3",
        "severity": severity,
        "finding": f"Fixture finding {fid} in {section}.",
        "proposed_fix": f"Reword the sentence cited by {fid}.",
        "status": status,
    }
    f.update(extra)
    return f


def valid_review() -> dict:
    """All five sections, each with a finding; one out_of_scope with its ticket; open blocking allowed (phase 1)."""
    return {
        "manuscript": {"version": "0.6.3", "tag": "v0.6.3", "doi": V063_DOI},
        "sections": list(SECTIONS),
        "findings": [
            finding("F01", "findings_support", "blocking"),
            finding("F02", "statistics", "major"),
            finding("F03", "limits", "minor"),
            finding("F04", "references", "minor"),
            finding("F05", "language", "major", "out_of_scope", ticket="CONA-170"),
        ],
    }


def last_day(year: int, month: int) -> dt.date:
    nxt = dt.date(year + (month == 12), month % 12 + 1, 1)
    return nxt - dt.timedelta(days=1)


def months_through_now() -> list[tuple[int, int]]:
    today = dt.datetime.now(dt.timezone.utc).date()
    out, y, m = [], 2026, 12
    while (y, m) <= (today.year, today.month):
        out.append((y, m))
        y, m = (y + 1, 1) if m == 12 else (y, m + 1)
    return out or [(2026, 12)]


def sources() -> list[dict]:
    return [
        {"source": "openalex", "count": 3,
         "verify_url": f"https://api.openalex.org/works?filter=doi:{V063_DOI}"},
        {"source": "crossref", "count": "not read",
         "verify_url": f"https://api.crossref.org/works/{V063_DOI}"},
        {"source": "google_scholar", "count": "not read",
         "verify_url": "https://scholar.google.com/citations?user=FIXTURE"},
    ]


def citation_entry(y: int, m: int, *, current: bool, paper: str = PAPER_KEY) -> dict:
    month = f"{y:04d}-{m:02d}"
    if current:
        now = dt.datetime.now(dt.timezone.utc).replace(microsecond=0)
        e = {"month": month, "paper": paper, "made_at": Time(now.strftime("%Y-%m-%dT%H:%M:%SZ")),
             "partial": True}
    else:
        e = {"month": month, "paper": paper,
             "made_at": Time(f"{last_day(y, m).isoformat()}T12:00:00Z")}
    e["sources"] = sources()
    return e


def tracked_paper() -> dict:
    return {"key": PAPER_KEY, "title": PAPER_TITLE,
            "dois": [CONCEPT_DOI] + ZENODO_VERSION_DOIS + FIGSHARE_DOIS}


def valid_citations() -> dict:
    """One entry per month 2026-12 .. now; the current (delivery) month's entry is partial."""
    months = months_through_now()
    entries = [citation_entry(y, m, current=(i == len(months) - 1)) for i, (y, m) in enumerate(months)]
    return {"tracked": [tracked_paper()], "entries": entries}


def copy_scripts_into(repo: FixtureRepo) -> Path:
    """Copy scripts/peer_review/ into the fixture root so a run resolves its paths there, not in the real repo."""
    dst = repo.root / SCRIPTS_REL
    if dst.exists():
        shutil.rmtree(dst)
    shutil.copytree(REPO / SCRIPTS_REL, dst, ignore=shutil.ignore_patterns("__pycache__"))
    return dst


# ---------------------------------------------------------------- phase 4: author identity and a built PDF
# AND.md T4.3 names what an anonymised PDF may not hold. The values are the author's, as
# projects/perturb-seq-eval/CITATION.cff records them (`authors`, `repository-code`); the GitHub handle is
# the owner in the repository URL.
AUTHOR_NAME = "Mang-yin Mo"
AUTHOR_ORCID = "0009-0009-5233-3142"
AUTHOR_AFFILIATION = "Carnegie Mellon University"
GITHUB_HANDLE = "supmo668"
REPOSITORY_URL = "https://github.com/supmo668/bioFM"


def citation_cff_with_authors() -> str:
    """CITATION.cff as the real one gives the identity T4.3 reads: authors and the repository URL."""
    return (citation_cff_text()
            + "authors:\n"
            + '  - family-names: "Mo"\n'
            + '    given-names: "Mang-yin"\n'
            + f'    affiliation: "{AUTHOR_AFFILIATION}"\n'
            + f'    orcid: "https://orcid.org/{AUTHOR_ORCID}"\n'
            + f'repository-code: "{REPOSITORY_URL}"\n')


def _pdf_escape(text: str) -> str:
    return text.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")


def build_pdf(lines: list[str], info: dict[str, str] | None = None) -> bytes:
    """A one-page PDF whose page text is ``lines`` and whose document information is ``info``.

    The page's content stream is Flate-compressed, as a TeX engine writes it, so the text is not in the file's
    bytes: only a text extractor (pdftotext) sees it. ``info`` (Title, Author, Subject, Keywords, ...) is the
    PDF metadata, written in the clear as every engine writes it."""
    import zlib

    ops = ["BT", "/F1 10 Tf", "12 TL", "72 720 Td"]
    for ln in lines:
        ops.append(f"({_pdf_escape(ln)}) Tj T*")
    ops.append("ET")
    content = zlib.compress("\n".join(ops).encode("latin-1"))
    info = dict(info or {})
    info.setdefault("Producer", "sealed-suite fixture")
    info_dict = "<< " + " ".join(f"/{k} ({_pdf_escape(v)})" for k, v in info.items()) + " >>"
    objects = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Contents 4 0 R "
        b"/Resources << /Font << /F1 5 0 R >> >> >>",
        b"<< /Length " + str(len(content)).encode() + b" /Filter /FlateDecode >>\nstream\n" + content
        + b"\nendstream",
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica /Encoding /WinAnsiEncoding >>",
        info_dict.encode("latin-1"),
    ]
    out = bytearray(b"%PDF-1.4\n%\xe2\xe3\xcf\xd3\n")
    offsets = []
    for i, body in enumerate(objects, start=1):
        offsets.append(len(out))
        out += f"{i} 0 obj\n".encode() + body + b"\nendobj\n"
    xref = len(out)
    out += f"xref\n0 {len(objects) + 1}\n0000000000 65535 f \n".encode()
    for off in offsets:
        out += f"{off:010d} 00000 n \n".encode()
    out += (f"trailer\n<< /Size {len(objects) + 1} /Root 1 0 R /Info {len(objects)} 0 R >>\n"
            f"startxref\n{xref}\n%%EOF\n").encode()
    return bytes(out)


ANON_TEXT = [
    "Does Multi-Agent Confidence Predict Task Difficulty, or Only React to It?",
    "A Pre-registered Test on Perturb-seq",
    "Anonymous authors. Paper under double-blind review.",
    "Code and data are provided as anonymised supplementary material.",
]
ANON_INFO = {"Title": "Does Multi-Agent Confidence Predict Task Difficulty, or Only React to It?",
             "Author": "Anonymous"}
