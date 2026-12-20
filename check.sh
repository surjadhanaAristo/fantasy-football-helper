#!/usr/bin/env bash
# Run every check: backend tests, front-end type check + lint + build.
# Usage: ./check.sh            (offline, uses recorded sample data)
#        ./check.sh --live     (also imports a real Sleeper league and builds its weekly report)
set -euo pipefail
cd "$(dirname "$0")"

[ -d .venv ] || python3 -m venv .venv
.venv/bin/pip install -q --disable-pip-version-check -r backend/requirements-dev.txt
[ -d frontend/node_modules ] || (cd frontend && npm install --silent)

echo "== Backend tests"
(cd backend && ../.venv/bin/python -m pytest -q)

echo "== Front end: type check and build"
(cd frontend && npm run build --silent >/dev/null && echo "ok")

echo "== Front end: lint"
(cd frontend && npx --no-install oxlint src)

if [ "${1:-}" = "--live" ]; then
  echo "== Live smoke test against Sleeper"
  (cd backend && ../.venv/bin/python -m tests.smoke "${SLEEPER_USERNAME:-}")
fi
echo "All checks passed."
