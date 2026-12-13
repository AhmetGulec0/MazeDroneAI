"""Real Medium/Hard world+SITL+LiDAR launch checks, without arming."""
import fcntl
import json
import os
import subprocess
import sys
import time
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from scripts.check_telemetry import require_sitl
from src.sensors.lidar import GazeboSensors

root=Path(__file__).resolve().parents[1]
with (root/'logs/mission.lock').open('w') as lock:
    fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
    results=[]
    for name in ('medium','hard'):
        subprocess.run(['bash',str(root/'scripts/stop_simulation.sh')],check=True)
        time.sleep(2)
        with (root/f'logs/launch-{name}.log').open('w') as log:
            child=subprocess.Popen(['bash',str(root/'scripts/start_maze.sh'),name],
                                   env={**os.environ,'HEADLESS':'1'},stdin=subprocess.DEVNULL,stdout=log,stderr=subprocess.STDOUT)
            try:
                sensor=GazeboSensors(name)
                deadline=time.monotonic()+45
                while time.monotonic()<deadline:
                    if child.poll() is not None:
                        raise RuntimeError('Simulation launcher exited')
                    if sensor.scan and sensor.scan.fresh(sensor.sim_now):
                        break
                    time.sleep(.1)
                else:
                    raise TimeoutError('Real model LiDAR not ready')
                require_sitl()
                start=sensor.sim_now
                time.sleep(1)
                assert sensor.sim_now>start
                results.append(dict(world=name,status='PASS',source='REAL_GAZEBO_PX4_SITL',
                                    lidar_samples=len(sensor.scan.ranges),clock_advanced=True,armed=False))
            except Exception as exc:
                results.append(dict(world=name,status='FAIL',error=str(exc)))
            finally:
                subprocess.run(['bash',str(root/'scripts/stop_simulation.sh')],check=True)
                child.wait(timeout=15)
    (root/'results/phase2/world-launches.json').write_text(json.dumps(results,indent=2))
    print(json.dumps(results,indent=2))
    raise SystemExit(0 if all(r['status']=='PASS' for r in results) else 1)
