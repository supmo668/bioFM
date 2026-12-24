#!/bin/sh
# Referee command for the organ-chip-sim (Phase A) sealed suite (module chipsim-transport).
#
# Usage: sealed_suite_results.sh <sealed commit>     (run from anywhere inside the checkout under test)
#
# Prints the referee dialect (reference/REFERENCE-SEALED-TDD.md) on stdout and nothing else:
#
#   PLAN <n>                                   once, the suite's FIXED expected size (below)
#   RESULT pass|fail|skip <category>           one per test, <category> = <deliverable>/<requirement>
#   RESULT fail collection/<area>              one per test module that failed to import
#
# HACA-655: pytest runs with --continue-on-collection-errors, so a module that cannot import no
# longer stops the run before any test executes; every collected test still reports. The failed
# module reports `RESULT fail collection/<area>` (test_config.py -> collection/config), and PLAN is
# the fixed count in <commit>:_referee/expected_count, not the number that happened to collect: a
# run missing a module has fewer results than its plan, so it is unaccounted and never green. A
# clean collection whose size differs from expected_count reports `RESULT fail
# collection/plan-mismatch`. The Test Author bumps expected_count with every suite change.
#
# Modelled on tests/sealed/chipsim-transport-poc/_referee/sealed_suite_results.sh (HACA-498,
# HACA-525, CONA-170). The branch under test must not be able to report its own sealed result, so
# everything that decides or reports a result is read from <commit>, never from the checkout:
#
#   - this runner        <commit>:tests/sealed/organ-chip-sim/_referee/sealed_suite_results.sh
#                        (agency.yaml fetches the sealed branch and pipes this file into `sh -s -- <commit>`)
#   - the sealed suite   <commit>:tests/sealed/organ-chip-sim/ (incl. its conftest.py, which gives
#                        every test its category; _referee/ is dropped from the staged copy)
#   - the result plugin  <commit>:tests/sealed/organ-chip-sim/_referee/referee_plugin.py
#   - the pytest config  written below; the branch's pytest configuration is ignored
#
# What stays the branch's: the implementation under projects/chipsim-transport/ and nothing else.
# The interpreter is $REFEREE_PYTHON when the referee sets it (agency.yaml builds a hermetic uv
# environment and exports it), else the module's own <module>/.venv/bin/python. It must import
# pytest and numpy, or the run is a setup failure.
#
# The package is imported from the branch's source tree, not from an install: PYTHONPATH is set to
# the directory holding `chipsim_transport/` (flat layout, else src/). An install step would run the
# branch's build backend, which is the branch deciding how it is refereed.
#
# NOTE for the implementer: this suite seals only the NEW Phase-A surfaces — `chipsim_transport.env`
# (outcome/config/environment), `chipsim_transport.surrogate.ensemble`, and the `runners/molab.py`
# pause-prompt refine. Until they exist, importing the suite's `cs_helpers.py` raises ImportError, so
# every module reports `RESULT fail collection/<area>` (P0.1 acceptance). The hermetic environment
# installs pytest, numpy, pandas, scikit-learn, rdkit and requests, and deliberately NOT weave/wandb;
# the suite never calls `init_tracing`, and it exports CHIPSIM_TRACING=off so an incidental `@stage`
# import needs no backend.
#
# The branch's other ways in are shut as in the predecessor runner: conftest.py files outside the
# stage are never loaded (--confcutdir), entry-point plugins are off (PYTEST_DISABLE_PLUGIN_AUTOLOAD=1),
# PYTEST_ADDOPTS / PYTEST_PLUGINS are dropped, git ignores replace refs, the staged suite is compared
# byte for byte with <commit>'s tree, and results are read from a private file the plugin writes,
# never from pytest's stdout (which goes to /dev/null). A pytest exit code of 3 or more is a setup
# failure.
#
# The staged copy sits at <top>/.referee.XXXXXXXX/sealed/ and is removed on exit.
#
# Every setup failure prints `RESULT fail referee-setup` and no PLAN, which the referee refuses as
# unaccounted. Absence must never look like a pass.
set -u
GIT_NO_REPLACE_OBJECTS=1
export GIT_NO_REPLACE_OBJECTS
module_rel="projects/chipsim-transport"
sealed_rel="tests/sealed/organ-chip-sim"
referee_rel="$sealed_rel/_referee"
setup_fail() { echo "RESULT fail referee-setup"; exit 0; }

[ $# -ge 1 ] && [ -n "$1" ] || setup_fail
rev="$(git rev-parse --verify -q "$1^{commit}")" || setup_fail
top="$(git rev-parse --show-toplevel 2>/dev/null)" || setup_fail
module="$top/$module_rel"
[ -d "$module" ] || setup_fail
cd "$top" || setup_fail

git -C "$top" cat-file -e "$rev:$sealed_rel" 2>/dev/null || { echo "PLAN 0"; exit 0; }

regular_blob() {
  case "$(git -C "$top" ls-tree --full-tree "$rev" -- "$1" 2>/dev/null)" in
    "100644 blob "*|"100755 blob "*) return 0 ;;
    *) return 1 ;;
  esac
}
regular_blob "$referee_rel/referee_plugin.py" || setup_fail
regular_blob "$referee_rel/expected_count" || setup_fail
expected="$(git -C "$top" cat-file blob "$rev:$referee_rel/expected_count" | tr -d ' \t\r\n')" || setup_fail
case "$expected" in ''|0*|*[!0-9]*) setup_fail ;; esac

# `<blob sha>\t<path>` listings, sorted, of a tree at <commit> and of a directory on disk (raw bytes,
# no .gitattributes filters). Only regular files count.
tree_listing() {
  t="$(git -C "$top" -c core.quotePath=false ls-tree -r --full-tree "$1")" || return 1
  printf '%s\n' "$t" | awk -F '\t' 'NF { split($1, a, " ");
    if (a[1] != "100644" && a[1] != "100755") bad = 1 } END { exit bad }' || return 1
  printf '%s\n' "$t" | awk -F '\t' 'NF { split($1, a, " "); print a[3] "\t" $2 }' | LC_ALL=C sort
}
dir_listing() {
  [ -d "$1" ] && [ ! -L "$1" ] || return 1
  odd="$(cd "$1" && find . ! -type d ! -type f)" || return 1
  [ -z "$odd" ] || return 1
  names="$(cd "$1" && find . -type f)" || return 1
  out=""
  while IFS= read -r f; do
    [ -n "$f" ] || continue
    h="$(cd "$1" && git hash-object --no-filters -- "$f")" || return 1
    out="$out$h	${f#./}
"
  done <<EOF
$names
EOF
  printf '%s' "$out" | LC_ALL=C sort
}

want_sealed="$(tree_listing "$rev:$sealed_rel")" || setup_fail
want_sealed="$(printf '%s\n' "$want_sealed" | awk -F '\t' 'NF && index($2, "_referee/") != 1')"
[ -n "$want_sealed" ] || setup_fail
plugin_blob="$(git -C "$top" rev-parse --verify -q "$rev:$referee_rel/referee_plugin.py")" || setup_fail

# Where the package lives in the branch's tree. Flat layout first (A&D §1), then src/.
if [ -d "$module/chipsim_transport" ]; then
  pkg_root="$module"
elif [ -d "$module/src/chipsim_transport" ]; then
  pkg_root="$module/src"
else
  setup_fail
fi

py="${REFEREE_PYTHON:-$module/.venv/bin/python}"
[ -x "$py" ] || setup_fail
env -u PYTEST_ADDOPTS -u PYTEST_PLUGINS -u PYTHONPATH -u REFEREE_RESULTS_FILE -u REFEREE_EXPECTED_COUNT \
  "$py" -I -c 'import pytest, numpy' >/dev/null 2>&1 </dev/null || setup_fail

stage="$(mktemp -d "$top/.referee.XXXXXXXX")" || setup_fail
trap 'rm -rf "$stage"' EXIT
trap 'exit 1' HUP INT TERM

mkdir "$stage/sealed" || setup_fail
git -C "$top" archive --format=tar "$rev:$sealed_rel" | tar -x -C "$stage/sealed" || setup_fail
rm -rf "$stage/sealed/_referee" || setup_fail
have="$(dir_listing "$stage/sealed")" || setup_fail
[ "$have" = "$want_sealed" ] || setup_fail

plugin="referee_plugin_$(basename "$stage" | tr -c 'A-Za-z0-9\n' '_')"
mkdir "$stage/_plugin" || setup_fail
git -C "$top" cat-file blob "$plugin_blob" >"$stage/_plugin/$plugin.py" || setup_fail
[ "$(git hash-object --no-filters -- "$stage/_plugin/$plugin.py")" = "$plugin_blob" ] || setup_fail

cat >"$stage/pytest.ini" <<'EOF' || setup_fail
[pytest]
markers =
    v2r_category(name): register category a sealed test reports under
EOF

results="$stage/results"
: >"$results" || setup_fail

env -u PYTEST_ADDOPTS -u PYTEST_PLUGINS \
  PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 \
  PYTHONDONTWRITEBYTECODE=1 \
  CHIPSIM_TRACING=off \
  REFEREE_RESULTS_FILE="$results" \
  REFEREE_EXPECTED_COUNT="$expected" \
  PYTHONPATH="$stage/_plugin:$pkg_root" \
  "$py" -m pytest "$stage/sealed" \
  -c "$stage/pytest.ini" --rootdir "$stage" --confcutdir "$stage" \
  -p "$plugin" -p no:cacheprovider --continue-on-collection-errors -q --no-header >/dev/null 2>&1 </dev/null
rc=$?
[ "$rc" -le 2 ] || setup_fail

grep -E '^(PLAN [0-9]+|RESULT (pass|fail|skip) [A-Za-z0-9_./-]+)$' "$results"
exit 0
