#!/usr/bin/env bash
set -Eeuo pipefail
ROOT="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
PYTHON="$HOME/MazeDroneAI/.venv/bin/python"
MAZE="${1:-easy}"
MODE="${2:-navigate}"
MODEL="${4:-legacy}"
TIMEOUT="${5:-600}"
if [[ "${3:-}" == headless ]]; then export HEADLESS=1; fi
exec 8>"$ROOT/logs/demo.lock"
flock -n 8 || { echo 'A demo launch or flight is already active; simulator restart refused.' >&2; exit 1; }
exec 9>"$ROOT/logs/mission.lock"
flock -n 9 || { echo 'A flight mission is active; request safe mission stop first.' >&2; exit 1; }
flock -u 9
exec 9>&-
bash "$ROOT/scripts/stop_simulation.sh"
sleep 2
nohup bash "$ROOT/scripts/start_maze.sh" "$MAZE" > "$ROOT/logs/demo-simulation.log" 2>&1 < /dev/null 8>&- &
sim=$!
trap 'bash "$ROOT/scripts/stop_mission.sh"; wait "$sim" || true' INT TERM
sleep 12
if ! curl -fsS --max-time 3 http://127.0.0.1:11435/api/version >/dev/null 2>&1; then
  nohup python3 "$ROOT/scripts/ollama_wsl_bridge.py" > "$ROOT/logs/ollama-wsl-bridge.log" 2>&1 < /dev/null 8>&- &
  sleep 1
fi
"$PYTHON" "$ROOT/scripts/run_mission.py" --maze "$MAZE" --mode "$MODE" --model "$MODEL" --timeout "$TIMEOUT"
