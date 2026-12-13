"""Read-only ground-truth evaluator diagnostic. Never imported by flight or provider."""
import argparse
import json
import math
import sys
import threading
from datetime import datetime,timezone
from pathlib import Path
sys.path.append('/usr/lib/python3/dist-packages')
from gz.transport13 import Node
from gz.msgs10.pose_v_pb2 import Pose_V
parser=argparse.ArgumentParser();parser.add_argument('--maze',default='medium');args=parser.parse_args()
done=threading.Event();value={};node=Node()
def callback(message):
    for pose in message.pose:
        if pose.name=='x500_lidar_2d_0':
            q=pose.orientation
            yaw=math.degrees(math.atan2(2*(q.w*q.z+q.x*q.y),1-2*(q.y*q.y+q.z*q.z)))
            value.update(source='GROUND_TRUTH_DIAGNOSTIC_ONLY_NOT_NAVIGATION',timestamp=datetime.now(timezone.utc).isoformat(),
                         east=pose.position.x,north=pose.position.y,altitude=pose.position.z,yaw_ned_deg=(90-yaw+180)%360-180)
            done.set()
node.subscribe(Pose_V,f'/world/{args.maze}/pose/info',callback)
if not done.wait(8):raise RuntimeError('No ground truth pose received')
root=Path(__file__).resolve().parents[1]
dest=root/'results/phase3/ground-truth-diagnostics';dest.mkdir(exist_ok=True)
(dest/(datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%f')+'.json')).write_text(json.dumps(value,indent=2))
print(json.dumps(value))
