#!/bin/sh
set -eu
project=$(CDPATH='' cd -- "$(dirname -- "$0")/.." && pwd)
cd "$project"
if [ -x .tools/bin/uv ]; then
    export PATH="$project/.tools/bin:$PATH" UV_CACHE_DIR="$project/.tools/cache" UV_PYTHON_INSTALL_DIR="$project/.tools/python"
fi
uv sync --managed-python --locked
export PATH="$project/.venv/bin:$PATH"
# Supply the base revision on CI or locally to measure changed Python lines.
base=${1:-}
if [ -n "$base" ]; then
    git rev-parse --verify --end-of-options "$base^{commit}" >/dev/null
    export COVERAGE_FILE="$project/.coverage"
    coverage erase
fi

run_python_test() {
    if [ -n "$base" ]; then
        coverage run "$@"
    else
        python "$@"
    fi
}

run_python_test -m unittest discover -s tests/unit
run_python_test tests/ontology_rules.py
run_python_test tests/execution_upgrade.py
run_python_test tests/discovery.py
run_python_test tests/guides.py
run_python_test tests/feature_context.py
run_python_test tests/tasks.py
run_python_test tests/handoff.py
sh tests/smoke.sh
sh tests/ids.sh
run_python_test tests/markdown.py
run_python_test tests/hooks.py
run_python_test tests/relocation.py
run_python_test tests/architecture.py
run_python_test tests/roadmap.py
run_python_test tests/milestone.py
run_python_test tests/register_move.py
run_python_test tests/release_flow.py
run_python_test tests/version_gate.py

if [ -n "$base" ]; then
    coverage combine
    coverage report
    coverage xml
    diff-cover coverage.xml --compare-branch="$base" --fail-under=90 --total-percent-float
fi
