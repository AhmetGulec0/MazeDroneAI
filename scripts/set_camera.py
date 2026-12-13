"""Change only the viewer camera, never the vehicle entity pose."""
import argparse
import json
import subprocess
from pathlib import Path

p=argparse.ArgumentParser()
p.add_argument('--maze',choices=['easy','medium','hard'],default='easy')
p.add_argument('--view',choices=['top','perspective','start'],default='perspective')
args=p.parse_args()
root=Path(__file__).resolve().parents[1]
config=json.loads((root/f'config/mazes/{args.maze}.json').read_text())
pose=config['cameras'][args.view] if args.view!='start' else [*config['start_world'],6,0,1.5707963267948966,0]
x,y,z,r,pitch,yaw=pose
import math
# RPY -> quaternion (roll is zero for both stored views).
qz=math.sin(yaw/2)*math.cos(pitch/2)
qy=math.cos(yaw/2)*math.sin(pitch/2)
qx=-math.sin(yaw/2)*math.sin(pitch/2)
qw=math.cos(yaw/2)*math.cos(pitch/2)
pose_message=f'position: {{x:{x},y:{y},z:{z}}}, orientation: {{x:{qx},y:{qy},z:{qz},w:{qw}}}'
request='pose: {'+pose_message+'}'
result=subprocess.run(['gz','service','-s','/gui/move_to/pose','--reqtype','gz.msgs.GUICamera',
                       '--reptype','gz.msgs.Boolean','--timeout','3000','--req',request],
                      text=True,capture_output=True,timeout=5)
print(result.stdout+result.stderr)
if result.returncode or 'data: true' not in result.stdout:
    raise SystemExit('Camera service unavailable; open Gazebo GUI first.')
