#!/bin/sh
# Referee command for lung-on-chipsim (agency.yaml: tests.referee_command_lung-on-chipsim).
#
# tools/referee reads stdout for the `PLAN <n>` + `RESULT pass|fail|skip <category>` dialect
# (reference/REFERENCE-SEALED-TDD.md). No assertion text reaches the implementer.
#
# TRUST (HACA-498, HACA-525). The branch under test must not be able to report its own sealed
# result. So this script is NOT run from the branch's working tree: agency.yaml fetches the sealed
# branch and pipes the copy of THIS file kept at <commit>:<module>/tests/sealed/_referee/ into
# `sh -s -- <commit>`. Everything that decides or reports a result is then taken from <commit>'s
# sealed directory, never from the branch under test and never from a re-synced trunk path:
#
#   - the sealed suite            <commit>:<module>/tests/sealed/      (incl. its conftest.py;
#                                 _referee/ is dropped from the staged copy, it holds no tests)
#   - the shared test conftest    <commit>:<module>/tests/sealed/_referee/tests_conftest.py
#   - the result plugin           <commit>:<module>/tests/sealed/_referee/referee_plugin.py
#   - this runner                 <commit>:<module>/tests/sealed/_referee/sealed_suite_results.sh
#   - the pytest configuration    written below; the branch's pyproject [tool.pytest] is ignored
#   - the test fixtures           <module>/tests/fixtures must equal <commit>'s, or the run is
#                                 refused (the staged conftest reads them from the module); a
#                                 fixture change therefore needs the sealed branch re-synced first
#
# and the branch's other ways in are shut:
#
#   - conftest.py files outside the staged copy are never loaded (--confcutdir = the stage);
#   - setuptools-entry-point pytest plugins are off (PYTEST_DISABLE_PLUGIN_AUTOLOAD=1), and
#     PYTEST_ADDOPTS / PYTEST_PLUGINS / PYTHONPATH from the environment are dropped;
#   - results are read from a file the trusted plugin writes, not from pytest's stdout, so a
#     `RESULT pass` line printed by anything else is discarded;
#   - the branch's project is installed (`uv sync`, which runs its build backend and hooks) before
#     that file exists and without its name in the environment, and pytest runs with --no-sync;
#   - a pytest exit code of 3 or more (an internal error, e.g. the plugin could not write) is a
#     setup failure, so a results file someone else filled is never reported.
#
# What stays the branch's: the implementation itself and its locked environment (uv.lock), since
# that is what is being tested. Code imported by the sealed tests runs in the same process as the
# plugin; this runner does not defend against an implementation written to tamper with pytest
# from the inside. That is the reviewer's to catch, not the referee's. The same holds for code the
# install step runs (a build hook can leave a process behind), and for a process sharing the
# checkout's .git (its config and hooks decide what `git fetch origin` brings back).
#
# NOT CLOSED HERE (HACA-498 review, R1; plugin change AIR-4491): tools/referee reads this command
# line from agency.yaml in the checkout it referees, i.e. from the branch under test, and evals it.
# A branch that rewrites tests.referee_command_lung-on-chipsim skips everything above. Until
# tools/referee takes the command from a trusted ref, a diff to that key is a referee change.
#
# TRUST ANCHOR (HACA-525): the sealed-push guard (tools/git-push) protects only tests/sealed/ on the
# sealed branch; every other path there is the trunk's copy as of the last re-sync, so an
# implementer change landed on the trunk would reach a runner read from there. The runner, the
# plugin and the shared conftest therefore live in tests/sealed/_referee/, which only the Test
# Author writes. This file and scripts/referee_plugin.py on the trunk are the reviewed source the
# Test Author copies from; the referee never runs them. Landing order: the files must be on the
# sealed branch before agency.yaml names them; until then `git show` finds nothing, the piped
# script is empty, nothing is printed, and the referee refuses every run.
#
# The staged copy sits at <module>/.referee.XXXXXXXX/sealed/, the same depth as tests/sealed/,
# so the suite's `Path(__file__).parents[2]` still resolves to the module. It is removed on exit.
#
# Every setup failure prints `RESULT fail referee-setup` and no PLAN, which the referee refuses
# as unaccounted. Absence must never look like a pass.
set -u
module_rel="projects/lung-on-chipsim"
setup_fail() { echo "RESULT fail referee-setup"; exit 0; }

[ $# -ge 1 ] && [ -n "$1" ] || setup_fail
rev="$(git rev-parse --verify -q "$1^{commit}")" || setup_fail
top="$(git rev-parse --show-toplevel 2>/dev/null)" || setup_fail
module="$top/$module_rel"
cd "$module" 2>/dev/null || setup_fail
# git runs from the top: `git archive <rev>:<path>` run from a subdirectory archives nothing.

git -C "$top" cat-file -e "$rev:$module_rel/tests/sealed" 2>/dev/null || { echo "PLAN 0"; exit 0; }
# The plugin and the shared conftest come from the sealed directory only (HACA-525), never from a
# path the sealed-push guard does not protect. Either one missing is a setup failure.
referee_rel="$module_rel/tests/sealed/_referee"
git -C "$top" cat-file -e "$rev:$referee_rel/referee_plugin.py" 2>/dev/null || setup_fail
git -C "$top" cat-file -e "$rev:$referee_rel/tests_conftest.py" 2>/dev/null || setup_fail

# The shared conftest (staged from <commit>'s _referee/tests_conftest.py) reads its fixtures from <module>/tests/fixtures, which is
# the branch's copy. A sealed test may compare against that data, so it must be <commit>'s exactly:
# no tracked difference and no extra file (ignored ones included), or the run is refused.
fixtures="$module_rel/tests/fixtures"
git -C "$top" diff --quiet "$rev" -- "$fixtures" 2>/dev/null || setup_fail
[ -z "$(git -C "$top" ls-files --others -- "$fixtures" 2>/dev/null)" ] || setup_fail

# Install the branch's locked environment FIRST, before the stage or the results file exists and
# without REFEREE_RESULTS_FILE: installing the project runs the branch's build backend and hooks,
# which must have nothing to write a forged result into. pytest then runs with --no-sync.
env -u PYTEST_ADDOPTS -u PYTEST_PLUGINS -u PYTHONPATH -u REFEREE_RESULTS_FILE \
  uv sync --frozen --all-extras >/dev/null 2>&1 </dev/null || setup_fail

stage="$(mktemp -d "$module/.referee.XXXXXXXX")" || setup_fail
trap 'rm -rf "$stage"' EXIT
trap 'exit 1' HUP INT TERM

mkdir "$stage/sealed" || setup_fail
git -C "$top" archive --format=tar "$rev:$module_rel/tests/sealed" | tar -x -C "$stage/sealed" || setup_fail
# _referee/ holds this runner and its helpers, not tests: keep it out of the collected suite.
rm -rf "$stage/sealed/_referee" || setup_fail
git -C "$top" show "$rev:$referee_rel/tests_conftest.py" >"$stage/conftest.py" || setup_fail
# A per-run module name: nothing the branch installs can shadow it on sys.path.
plugin="referee_plugin_$(basename "$stage" | tr -c 'A-Za-z0-9\n' '_')"
mkdir "$stage/_plugin" || setup_fail
git -C "$top" show "$rev:$referee_rel/referee_plugin.py" >"$stage/_plugin/$plugin.py" || setup_fail

cat >"$stage/pytest.ini" <<'EOF' || setup_fail
[pytest]
markers =
    v2r_category(name): register category a sealed test reports under
    network: hits a live remote endpoint
    integration: requires a human-gated artifact or the fetched snapshot on disk
EOF

results="$stage/results"
: >"$results" || setup_fail

env -u PYTEST_ADDOPTS -u PYTEST_PLUGINS -u PYTHONPATH \
  PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 \
  REFEREE_RESULTS_FILE="$results" \
  PYTHONPATH="$stage/_plugin" \
  uv run --frozen --no-sync --all-extras pytest "$stage/sealed" \
  -c "$stage/pytest.ini" --rootdir "$stage" --confcutdir "$stage" \
  -p "$plugin" -p no:cacheprovider -q --no-header >/dev/null 2>&1 </dev/null
rc=$?
# 0 all passed, 1 some failed, 2 interrupted (a collection error, which the plugin reports as
# `RESULT fail collection`). 3+ is an internal or usage error (e.g. the plugin could not write its
# results): whatever the file holds was not written by a clean run, so it is not reported.
[ "$rc" -le 2 ] || setup_fail

grep -E '^(PLAN [0-9]+|RESULT (pass|fail|skip) [A-Za-z0-9_./-]+)$' "$results"
exit 0
