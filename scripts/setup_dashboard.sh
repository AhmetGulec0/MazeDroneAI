#!/usr/bin/env bash
set -Eeuo pipefail
ROOT="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
DASH_ENV="$HOME/MazeDroneAI/dashboard-venv"
python3 -m venv "$DASH_ENV"
"$DASH_ENV/bin/python" -m pip install -r "$ROOT/config/requirements-dashboard.txt"
"$DASH_ENV/bin/python" -m pip freeze > "$ROOT/config/requirements-dashboard.lock"
