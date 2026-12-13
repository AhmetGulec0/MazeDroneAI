#!/usr/bin/env bash
set -Eeuo pipefail
ROOT="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"
mkdir -p logs
exec 7>logs/dashboard.lock
flock -n 7 || { echo 'Dashboard zaten çalışıyor.'; exit 0; }
PY="$HOME/MazeDroneAI/dashboard-venv/bin/python"
[[ -x "$PY" && -f dashboard/frontend/dist/index.html ]] || { echo 'Dashboard ortamı veya derlenmiş frontend eksik.' >&2; exit 1; }
exec "$PY" -m uvicorn dashboard.app:app --host 127.0.0.1 --port 8765 --no-access-log --timeout-graceful-shutdown 3
