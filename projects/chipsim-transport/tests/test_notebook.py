"""The marimo notebook is the surface the owner follows along (R9).

A notebook that has quietly stopped running is worse than no notebook, so
these guard two things: that it still compiles, and that it is a *view* over
the pipeline rather than a second implementation that can disagree with it.

The end-to-end execution check is marked `slow` -- it runs the real pipeline
over 50 compounds. Run it with `-m slow`, and in the pre-PR gate.
"""

from __future__ import annotations

import ast
import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

NOTEBOOK = Path(__file__).resolve().parents[1] / "notebooks" / "chipsim_transport_poc.py"


def test_notebook_exists_and_compiles() -> None:
    source = NOTEBOOK.read_text(encoding="utf-8")
    compile(source, str(NOTEBOOK), "exec")


def test_notebook_is_a_view_over_the_pipeline() -> None:
    """It must import the real stages, not re-implement them.

    A notebook that recomputes a score its own way can agree with itself while
    disagreeing with every other surface, which is the failure mode this test
    exists to prevent.
    """
    tree = ast.parse(NOTEBOOK.read_text(encoding="utf-8"))
    imported: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.ImportFrom) and (node.module or "").startswith("chipsim_transport"):
            imported.update(a.name for a in node.names)

    for required in ("ingest", "build_split", "featurize", "evaluate", "render_report"):
        assert required in imported, f"notebook does not use the real {required}"


def test_notebook_does_not_define_its_own_scoring() -> None:
    """No function in the notebook may compute a metric itself."""
    tree = ast.parse(NOTEBOOK.read_text(encoding="utf-8"))
    banned = {"rmse", "spearman", "roc_auc", "score_arm", "fit"}
    for node in ast.walk(tree):
        if isinstance(node, ast.FunctionDef) and node.name.lower() in banned:
            pytest.fail(f"notebook defines its own {node.name}; it must call the pipeline")


@pytest.mark.slow
def test_notebook_runs_end_to_end(tmp_path: Path) -> None:
    """R9: runnable end to end, not an afterthought."""
    if shutil.which("marimo") is None:
        try:
            import marimo  # noqa: F401
        except ImportError:
            pytest.skip("marimo not installed; run with --extra notebook")

    env = {**os.environ, "CHIPSIM_TRACING": "off", "MPLBACKEND": "Agg"}
    out = tmp_path / "nb.html"
    result = subprocess.run(
        [sys.executable, "-m", "marimo", "export", "html", str(NOTEBOOK), "-o", str(out)],
        capture_output=True,
        text=True,
        env=env,
        timeout=1800,
        check=False,
    )
    combined = result.stdout + result.stderr
    assert "MarimoExceptionRaisedError" not in combined, combined[-3000:]
    assert result.returncode == 0, combined[-3000:]
    assert out.exists()
