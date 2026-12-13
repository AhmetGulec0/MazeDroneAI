#!/usr/bin/env bash
set -Eeuo pipefail
ROOT="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
TRAIN_ENV="$HOME/MazeDroneAI/training-venv"
python3 -m venv "$TRAIN_ENV"
"$TRAIN_ENV/bin/python" -m pip install torch==2.7.1 --index-url https://download.pytorch.org/whl/cpu
"$TRAIN_ENV/bin/python" -m pip install sentencepiece==0.2.1 numpy==2.2.6 pytest==9.2.0
"$TRAIN_ENV/bin/python" -m pip freeze > "$ROOT/config/requirements-training.lock"
echo 'Separate CPU training environment ready; flight and PX4 environments unchanged.'
