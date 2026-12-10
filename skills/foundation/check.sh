#!/usr/bin/env bash
# The project's definition of "done". The Stop hook runs this, and so can you.
# Runs every step, even after one fails, so one round shows every problem; prints only those.
set -uo pipefail
export UV_FROZEN=1  # never update the lockfile during a check

failed=0
uv run ruff format --check --quiet . || failed=1
uv run ruff check --quiet --output-format concise . || failed=1
uv run ty check --output-format concise --error-on-warning || failed=1

# pytest exits with 5 when there are no tests yet; treat that as a pass.
uv run python -m pytest -q -x --no-header || [ $? -eq 5 ] || failed=1
exit $failed
