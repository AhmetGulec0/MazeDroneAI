"""Spawn a real static Gazebo obstacle; no flight commands or synthetic scans."""
import json
import subprocess
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
listed = subprocess.run(['gz', 'model', '--list'], capture_output=True, text=True, timeout=15, check=True)
if 'phase1_probe_obstacle' not in listed.stdout:
    request = f'sdf_filename: "{ROOT / "models/phase1_probe_obstacle/model.sdf"}" allow_renaming: false'
    result = subprocess.run(['gz', 'service', '-s', '/world/default/create',
                             '--reqtype', 'gz.msgs.EntityFactory', '--reptype', 'gz.msgs.Boolean',
                             '--timeout', '5000', '--req', request],
                            capture_output=True, text=True, timeout=15, check=True)
    if 'data: true' not in result.stdout:
        raise SystemExit('Gazebo did not confirm obstacle creation: ' + result.stdout + result.stderr)
    print(result.stdout)
else:
    print('Project probe obstacle already exists.')
(ROOT / 'results/obstacle-fixture.json').write_text(json.dumps({
    'kind': 'REAL_GAZEBO_STATIC_MODEL', 'name': 'phase1_probe_obstacle',
    'pose_m': [3, 0, 1], 'size_m': [1, 2, 2], 'flight_commands_sent': False}, indent=2))
