#!/usr/bin/env bash
# Finite verification after the final generic startup-anchor correction.
set -Eeuo pipefail
ROOT="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
PYTHON="$HOME/MazeDroneAI/.venv/bin/python"
"$PYTHON" "$ROOT/scripts/run_phase3_experiments.py" --pairs gemma:easy --repetitions 3 --timeout 600
"$PYTHON" "$ROOT/scripts/run_phase3_experiments.py" --pairs gemma:medium tinystories:easy --repetitions 1 --timeout 600
