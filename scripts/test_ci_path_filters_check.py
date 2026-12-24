"""Tests for scripts/ci_path_filters_check.py: it must be able to fail before it is trusted.

Run: python scripts/test_ci_path_filters_check.py
"""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import ci_path_filters_check as check

WORKFLOW = """
name: demo
on:
  push:
    branches: [main]
    paths: ["airdlc/context/**/approvals.md", "agency.yaml"]
  pull_request:
    paths:
      - "workstreams/demo/**"
      - "!docs/**"
  workflow_dispatch:
jobs: {}
"""
TRACKED = ["airdlc/context/demo/approvals.md", "agency.yaml", "docs/a.md"]


class FilterTest(unittest.TestCase):
    def test_glob_semantics(self):
        cases = [
            ("agency.yaml", "agency.yaml", True),
            ("agency.yaml", "agencyXyaml", False),
            ("a/**", "a/b/c.md", True),
            ("a/**", "ab/c.md", False),
            ("a/*.md", "a/b.md", True),
            ("a/*.md", "a/b/c.md", False),
            ("a/**/x.md", "a/x.md", True),
            ("a/**/x.md", "a/b/c/x.md", True),
            ("**/x.toml", "x.toml", True),
            ("**/x.toml", "p/q/x.toml", True),
            ("**/paper/**.tex", "p/paper/s/a.tex", True),
            ("**/paper/**.tex", "p/paper/a.bib", False),
            ("*.jsx?", "page.js", True),
            ("[ab].md", "a.md", True),
            ("[ab].md", "c.md", False),
        ]
        for pattern, path, expected in cases:
            with self.subTest(pattern=pattern, path=path):
                found = check.filter_regex(pattern).fullmatch(path) is not None
                self.assertEqual(found, expected)

    def test_a_filter_on_a_moved_folder_is_reported(self):
        dead, count = check.dead_filters({"demo.yml": WORKFLOW}, TRACKED)
        self.assertEqual(count, 4)
        self.assertEqual(
            dead,
            [
                "demo.yml: pull_request.paths: 'workstreams/demo/**' matches no tracked file"
            ],
        )

    def test_every_filter_live(self):
        tracked = [*TRACKED, "workstreams/demo/PVR.md"]
        self.assertEqual(check.dead_filters({"demo.yml": WORKFLOW}, tracked), ([], 4))

    def test_a_workflow_without_filters_counts_nothing(self):
        for text in ("on: push\n", "on: [push]\n", "on:\n  push:\n", ""):
            self.assertEqual(check.dead_filters({"x.yml": text}, TRACKED), ([], 0))


if __name__ == "__main__":
    unittest.main()
