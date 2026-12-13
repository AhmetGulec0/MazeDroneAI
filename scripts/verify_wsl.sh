#!/usr/bin/env bash
set -Eeuo pipefail
ROOT=/mnt/c/ProjeX/MazeDroneAI
WORK=/home/mazedrone/MazeDroneAI
cd "$ROOT"
python3 - <<'PY' > results/ollama-wsl-direct.json
import json, urllib.request
try:
    with urllib.request.urlopen('http://127.0.0.1:11434/api/version', timeout=3) as r:
        print(json.dumps({'transport': 'direct-http', 'status': 'PASS', 'response': json.load(r)}))
except Exception as e:
    print(json.dumps({'transport': 'direct-http', 'status': 'FAIL', 'error': str(e)}))
PY
if ! curl -fsS --max-time 3 http://127.0.0.1:11435/api/version >/dev/null; then
  nohup python3 scripts/ollama_wsl_bridge.py > logs/ollama-wsl-bridge.log 2>&1 < /dev/null &
  echo $! > logs/ollama-wsl-bridge.pid
  sleep 1
fi
"$WORK/.venv/bin/python" scripts/check_llm.py --url http://127.0.0.1:11435 --output results/llm-wsl.json
"$WORK/.venv/bin/python" -m pytest -q --junitxml=results/pytest-linux.xml
for script in scripts/*.sh; do bash -n "$script"; done
