"""pytest wiring for the perturb-seq-peer-review sealed suite; the helpers live in prs_helpers.py."""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))

from prs_helpers import FixtureRepo, build_repo  # noqa: E402


def pytest_configure(config: pytest.Config) -> None:
    config.addinivalue_line("markers", "v2r_category(name): the register category of a sealed test")


@pytest.fixture
def repo(tmp_path: Path) -> FixtureRepo:
    """A clean fixture root: the lock is clean, approvals rows 1-13 exist (row 6 with its card), PR/ is empty."""
    return build_repo(tmp_path)
