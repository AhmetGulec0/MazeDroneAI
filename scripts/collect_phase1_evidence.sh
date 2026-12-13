#!/usr/bin/env bash
set -Eeuo pipefail
ROOT=/mnt/c/ProjeX/MazeDroneAI
WORK=/home/mazedrone/MazeDroneAI
cd "$ROOT"
python3 scripts/spawn_test_obstacle.py > logs/obstacle-check.log
bash scripts/check_simulation.sh > logs/sensor-check.log
"$WORK/.venv/bin/python" scripts/check_telemetry.py > logs/telemetry-check.log 2>&1
python3 - <<'PY'
import json, re, pathlib, math
root = pathlib.Path('/mnt/c/ProjeX/MazeDroneAI/results')
scan = (root / 'lidar-scan.txt').read_text()
values = [float(x) for x in re.findall(r'^ranges:\s*(\S+)', scan, re.M)]
summary = {'source': 'REAL_GAZEBO_TRANSPORT', 'samples': len(values),
           'finite_ranges': sum(math.isfinite(x) for x in values),
           'nonfinite_ranges': sum(not math.isfinite(x) for x in values)}
for field in ('angle_min', 'angle_max', 'angle_step', 'range_min', 'range_max'):
    match = re.search(r'^' + field + r':\s*(\S+)', scan, re.M)
    summary[field] = float(match.group(1)) if match else None
finite = [v for v in values if math.isfinite(v)]
if not finite:
    raise SystemExit('Real obstacle produced no finite ranges; verification failed')
summary['minimum_finite_range_m'] = min(finite)
stats = (root / 'world-stats.txt').read_text()
summary['world_iterations'] = [int(x) for x in re.findall(r'^iterations:\s*(\d+)', stats, re.M)]
(root / 'simulation-summary.json').write_text(json.dumps(summary, indent=2))
print(json.dumps(summary, indent=2))
PY
shellcheck scripts/*.sh
"$WORK/.venv/bin/python" -m pytest -q --junitxml=results/pytest-linux.xml
