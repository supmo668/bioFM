#!/bin/sh
# Referee command for lung-on-chipsim (agency.yaml: tests.referee_command_lung-on-chipsim).
#
# tools/referee runs this from the repository root and reads stdout for the
# `PLAN <n>` + `RESULT pass|fail|skip <category>` dialect (reference/REFERENCE-SEALED-TDD.md).
# pytest's own output is sent to stderr-free quiet mode and discarded; only the plugin's lines
# survive, so no assertion text reaches the implementer.
#
# The sealed suite lives at projects/lung-on-chipsim/tests/sealed/ (tests.sealed_dir under the
# module). The module loop's `pytest -q` does not collect it (norecursedirs in pyproject.toml).
set -u
here="$(cd "$(dirname "$0")" && pwd)"
module="$(dirname "$here")"
cd "$module" || { echo "RESULT fail referee-setup"; exit 0; }
# SUITE_DIR exists for probing the runner itself on a throwaway suite; the referee never sets it.
suite="${SUITE_DIR:-tests/sealed}"
if [ ! -d "$suite" ]; then
  # No suite: emit nothing but an empty plan, which the referee reads as zero results and
  # refuses to sign. Absence must never look like a pass.
  echo "PLAN 0"
  exit 0
fi
PYTHONPATH="$here${PYTHONPATH:+:$PYTHONPATH}" \
  uv run --frozen --all-extras pytest "$suite" -p referee_plugin -q --no-header \
  -p no:cacheprovider -o addopts="" -o console_output_style=classic 2>/dev/null \
  | grep -E '^(PLAN [0-9]+|RESULT (pass|fail|skip) [A-Za-z0-9_./-]+)$'
exit 0
