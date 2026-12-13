#!/usr/bin/env bash
set -Eeuo pipefail
ROOT="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
exec 8>"$ROOT/logs/demo.lock"
flock -n 8 || { echo 'A demo launch or mission is already active.' >&2; exit 1; }
exec 9>"$ROOT/logs/mission.lock"
flock -n 9 || { echo 'A mission is active; land first.' >&2; exit 1; }
flock -u 9
exec 9>&-
export HEADLESS=1
bash "$ROOT/scripts/stop_simulation.sh"
sleep 2
# Wait for prior profile cleanup/calibration restore before starting another world.
flock -w 25 "$ROOT/logs/phase4-profile.lock" true
nohup python3 "$ROOT/scripts/start_phase4_simulation.py" "${1:-easy}" > "$ROOT/logs/phase4-simulation.log" 2>&1 < /dev/null 8>&- &
python3 "$ROOT/scripts/wait_phase4_sitl.py"
"$HOME/MazeDroneAI/.venv/bin/python" "$ROOT/scripts/run_phase4.py" --maze "${1:-easy}" --model "${2:-tinystories}" --mode "${3:-navigate}" --timeout "${4:-900}"
