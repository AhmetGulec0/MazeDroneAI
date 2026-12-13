"""Real physics contact instrumentation test after flight, using a separate falling box."""
import json
import subprocess
import sys
import time
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from src.sensors.lidar import GazeboSensors

root=Path(__file__).resolve().parents[1]
sensors=GazeboSensors('easy')
fixture=root/'results/phase2/contact_probe.sdf'
fixture.write_text('''<sdf version="1.9"><model name="phase2_contact_probe"><pose>-2 0 4.4 0 0 0</pose>
<link name="link"><inertial><mass>0.1</mass><inertia><ixx>0.001</ixx><iyy>0.001</iyy><izz>0.001</izz></inertia></inertial>
<collision name="collision"><geometry><box><size>0.16 0.16 0.16</size></box></geometry></collision>
<visual name="visual"><geometry><box><size>0.16 0.16 0.16</size></box></geometry></visual>
</link></model></sdf>''')
created=subprocess.run(['gz','service','-s','/world/easy/create','--reqtype','gz.msgs.EntityFactory',
                        '--reptype','gz.msgs.Boolean','--timeout','5000','--req',f'sdf_filename: "{fixture}"'],
                       text=True,capture_output=True,timeout=10)
if 'data: true' not in created.stdout:
    raise SystemExit('Contact fixture could not be spawned')
deadline=time.monotonic()+15
while time.monotonic()<deadline and not sensors.contact_pairs:
    time.sleep(.1)
result=dict(source='REAL_GAZEBO_PHYSICS_CONTACT_FIXTURE',fixture='falling box, not drone',
            contact_messages=sensors.contact_messages,pairs=sorted(sensors.contact_pairs),
            drone_contact_events=sensors.collision_events,subscribed_topics=sensors.contact_topics)
result['status']='PASS' if any('phase2_contact_probe' in a or 'phase2_contact_probe' in b for a,b in sensors.contact_pairs) else 'FAIL'
subprocess.run(['gz','service','-s','/world/easy/remove','--reqtype','gz.msgs.Entity',
                '--reptype','gz.msgs.Boolean','--timeout','3000','--req','name: "phase2_contact_probe" type: MODEL'],
               capture_output=True,timeout=5)
(root/'results/phase2/contact-verification.json').write_text(json.dumps(result,indent=2))
print(json.dumps(result,indent=2))
raise SystemExit(0 if result['status']=='PASS' else 1)
