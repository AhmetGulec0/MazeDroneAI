#!/usr/bin/env bash
set -Eeuo pipefail
ROOT="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
PYTHON="$HOME/MazeDroneAI/training-venv/bin/python"
STAMP="$(date -u +%Y%m%dT%H%M%S)"
for seed in 42 43 44; do
  "$PYTHON" "$ROOT/scripts/train_tinystories.py" --stage full --seed "$seed" --steps 1200 > "$ROOT/logs/phase3-full-$STAMP-seed$seed.log" 2>&1
done
"$PYTHON" "$ROOT/scripts/select_tinystories.py"
