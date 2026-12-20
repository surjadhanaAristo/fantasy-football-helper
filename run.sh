#!/usr/bin/env bash
# Start the app: sets everything up on first run, then serves it on port 8000.
# Usage: ./run.sh          (open http://localhost:8000, or the phone address it prints)
set -euo pipefail
cd "$(dirname "$0")"

command -v python3 >/dev/null || { echo "Python 3 is needed: https://www.python.org/downloads/"; exit 1; }
command -v npm >/dev/null || { echo "Node.js is needed: https://nodejs.org/ (the LTS version)"; exit 1; }

if [ ! -d .venv ]; then
  echo "First run: setting up Python…"
  python3 -m venv .venv
fi
.venv/bin/pip install -q --disable-pip-version-check -r backend/requirements.txt

echo "Building the web app…"
(cd frontend && { [ -d node_modules ] || npm install --silent; } && npm run build --silent >/dev/null)

PORT="${PORT:-8000}"
IP="$( (ipconfig getifaddr en0 || ipconfig getifaddr en1 || hostname -I | awk '{print $1}') 2>/dev/null || true)"
echo
echo "  On this computer:  http://localhost:$PORT"
[ -n "$IP" ] && echo "  On your phone:     http://$IP:$PORT   (same Wi-Fi)"
echo "  Stop with Ctrl+C"
echo
cd backend && exec ../.venv/bin/uvicorn app.main:app --host 0.0.0.0 --port "$PORT"
