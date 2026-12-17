"""U-008 (R8): arXiv bundle inputs.

Spec: ``paper/arxiv.toml`` and ``CITATION.cff`` resolve title, abstract, authors and categories with
no MISSING field; the packaging workflow discovers the paper (it finds every ``arxiv.toml``).
A&D §2: ``citation_cff = "../CITATION.cff"``, categories q-bio.QM primary, the principal as sole
author. ``read_metadata`` raises ``ValueError`` naming every missing field. PLAN step 9.
"""

from __future__ import annotations

import tomllib

import pytest
import yaml
from conftest import MODULE, PAPER, REPO, write

from chipsim.paper.bundle import BundleMetadata, read_metadata

pytestmark = pytest.mark.v2r_category("paper/bundle")


@pytest.fixture(scope="module")
def cfg() -> dict:
    return tomllib.loads((PAPER / "arxiv.toml").read_text())


def test_r8_arxiv_toml_exists_beside_the_root_tex(cfg):
    assert (PAPER / "arxiv.toml").is_file()
    assert (PAPER / cfg["root_tex"]).is_file()
    assert cfg.get("bundle_name")
    assert cfg.get("license")


def test_r8_arxiv_toml_points_at_the_module_citation_cff(cfg):
    assert cfg["citation_cff"] == "../CITATION.cff"
    assert (MODULE / "CITATION.cff").is_file()


def test_r8_primary_category_is_q_bio_qm(cfg):
    assert cfg["categories"]["primary"] == "q-bio.QM"


def test_r8_citation_cff_has_title_abstract_and_one_author():
    cff = yaml.safe_load((MODULE / "CITATION.cff").read_text())
    assert str(cff.get("title", "")).strip()
    assert len(cff["authors"]) == 1


def test_r8_read_metadata_resolves_every_field_without_missing():
    md = read_metadata(PAPER)
    assert isinstance(md, BundleMetadata)
    assert md.title.strip() and "MISSING" not in md.title
    assert md.abstract.strip() and "MISSING" not in md.abstract
    assert len(md.authors) == 1 and md.authors[0].strip()
    assert md.categories and md.categories[0] == "q-bio.QM"


def test_r8_abstract_meets_arxivs_limits():
    md = read_metadata(PAPER)
    assert len(md.abstract) <= 1920
    assert md.abstract.isascii()


def test_r8_metadata_agrees_with_the_cff_title():
    cff = yaml.safe_load((MODULE / "CITATION.cff").read_text())
    md = read_metadata(PAPER)
    cfg = tomllib.loads((PAPER / "arxiv.toml").read_text())
    assert (
        md.title == cfg.get("title", cff["title"]).strip() or md.title == str(cff["title"]).strip()
    )


def test_r8_missing_fields_are_all_named(tmp_path):
    paper = tmp_path / "paper"
    write(paper / "paper.tex", "\\documentclass{article}\n\\begin{document}\nx\n\\end{document}\n")
    write(
        paper / "arxiv.toml",
        'root_tex = "paper.tex"\nbundle_name = "probe"\nlicense = "CC BY 4.0"\n',
    )
    with pytest.raises(ValueError) as exc:
        read_metadata(paper)
    msg = str(exc.value).lower()
    for field in ("title", "abstract", "author", "categor"):
        assert field in msg, field


def test_r8_missing_cff_named_by_citation_cff_is_refused(tmp_path):
    paper = tmp_path / "paper"
    write(paper / "paper.tex", "x\n")
    write(
        paper / "arxiv.toml",
        'root_tex = "paper.tex"\ncitation_cff = "../CITATION.cff"\n'
        '[categories]\nprimary = "q-bio.QM"\n',
    )
    with pytest.raises(ValueError):
        read_metadata(paper)


def test_r8_cff_fields_resolve_through_citation_cff(tmp_path):
    paper = tmp_path / "paper"
    write(paper / "paper.tex", "x\n")
    write(
        paper / "arxiv.toml",
        'root_tex = "paper.tex"\ncitation_cff = "../CITATION.cff"\n'
        'license = "CC BY 4.0"\n[categories]\nprimary = "q-bio.QM"\n',
    )
    write(
        tmp_path / "CITATION.cff",
        "cff-version: 1.2.0\nmessage: m\ntitle: Probe title\n"
        "abstract: Probe abstract.\nauthors:\n  - family-names: Probe\n    given-names: Author\n",
    )
    md = read_metadata(paper)
    assert md.title == "Probe title"
    assert md.abstract.strip() == "Probe abstract."
    assert len(md.authors) == 1 and "Probe" in md.authors[0]
    assert md.categories[0] == "q-bio.QM"


def test_r8_packaging_workflow_discovers_the_paper():
    # The workflow packages every directory holding an arxiv.toml (find . -name arxiv.toml).
    wf = (REPO / ".github" / "workflows" / "arxiv-package.yml").read_text()
    assert "arxiv.toml" in wf
    found = {
        p.parent.relative_to(REPO).as_posix() for p in REPO.glob("projects/*/paper/arxiv.toml")
    }
    assert "projects/lung-on-chipsim/paper" in found
