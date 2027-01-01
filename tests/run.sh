#!/bin/sh
set -eu
project=$(CDPATH='' cd -- "$(dirname -- "$0")/.." && pwd)
cd "$project"
if [ -x .tools/bin/uv ]; then
    export PATH="$project/.tools/bin:$PATH" UV_CACHE_DIR="$project/.tools/cache" UV_PYTHON_INSTALL_DIR="$project/.tools/python"
fi
uv sync --managed-python --locked
export PATH="$project/.venv/bin:$PATH"
uv run --managed-python --locked python tests/ontology_rules.py
uv run --managed-python --locked python tests/execution_upgrade.py
uv run --managed-python --locked python tests/discovery.py
uv run --managed-python --locked python tests/guides.py
uv run --managed-python --locked python tests/tasks.py
uv run --managed-python --locked python tests/handoff.py
sh tests/smoke.sh
sh tests/ids.sh
uv run --managed-python --locked python tests/markdown.py
uv run --managed-python --locked python tests/hooks.py
uv run --managed-python --locked python tests/relocation.py
uv run --managed-python --locked python tests/architecture.py
uv run --managed-python --locked python tests/roadmap.py
uv run --managed-python --locked python tests/milestone.py
uv run --managed-python --locked python tests/register_move.py
uv run --managed-python --locked python tests/release_flow.py
uv run --managed-python --locked python tests/version_gate.py
