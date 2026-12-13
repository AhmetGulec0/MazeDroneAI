"""Real scan timing/FoV acceptance plus offline replay of real flight axis evidence."""
import json
import math
import sys
import time
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from src.sensors.lidar import GazeboSensors
from src.drone.flight import yaw_error

root=Path(__file__).resolve().parents[1]
sensors=GazeboSensors('easy')
stamps=set()
deadline=time.monotonic()+6
while time.monotonic()<deadline:
    if sensors.scan:
        stamps.add(sensors.scan.sim_time)
    time.sleep(.01)
scan=sensors.scan
if scan is None or not scan.fresh(sensors.sim_now):
    raise SystemExit('No fresh real LiDAR stream')
times=sorted(stamps)
result=dict(source='REAL_GAZEBO_STREAM',samples=len(scan.ranges),
            fov_deg=math.degrees(scan.angle_step*(len(scan.ranges)-1)),
            resolution_deg=math.degrees(scan.angle_step),
            measured_rate_sim_hz=(len(times)-1)/(times[-1]-times[0]) if len(times)>1 else None,
            sectors=scan.sectors(),back_unknown=scan.sector(180) is None,
            timestamps_advanced=len(times)>5)
assert result['samples']==1080 and result['back_unknown'] and result['timestamps_advanced']
result['status']='PASS'
(root/'results/phase2/lidar-stream-validation.json').write_text(json.dumps(result,indent=2))

flight_tests=[]
for p in sorted((root/'results/phase2').glob('*_flight-test/summary.json')):
    summary=json.loads(p.read_text())
    if summary['result']=='COMPLETED':
        flight_tests.append(p)
events=[json.loads(x) for x in flight_tests[-1].with_name('events.jsonl').read_text().splitlines()]
turns=[]
for i,event in enumerate(events):
    if event['kind']=='flight_test_pass' and event['action'].startswith('TURN'):
        before=next(e for e in reversed(events[:i]) if e['kind']=='flight_test_start' and e['action']==event['action'])
        delta=yaw_error(event['yaw'],before['yaw'])
        expected={'TURN_LEFT':-90,'TURN_RIGHT':90,'TURN_AROUND':180}[event['action']]
        ok=abs(abs(delta)-180)<10 if expected==180 else abs(delta-expected)<10
        assert ok
        turns.append(dict(action=event['action'],yaw_delta_deg=delta,pass_test=ok))
axes=dict(source='REPLAY_OF_RECORDED_REAL_SITL_FLIGHT',mission=flight_tests[-1].parent.name,
          status='PASS',turns=turns,frame='NED yaw positive right; LiDAR FLU positive left')
(root/'results/phase2/axes-validation.json').write_text(json.dumps(axes,indent=2))
print(json.dumps(result,indent=2))
print(json.dumps(axes,indent=2))
