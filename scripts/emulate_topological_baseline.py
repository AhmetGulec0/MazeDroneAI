"""OFFLINE sensor emulator for debugging only. Not flight data or an inference route."""
import json
import argparse
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from src.memory.topology import TopologicalMemory
from src.llm.navigation import NavigationObservation
from src.navigation.protocol import features,LABEL_TO_ACTION
from src.navigation.classical import teacher,teacher_v1
ROOT=Path(__file__).resolve().parents[1]
results=[]
parser=argparse.ArgumentParser()
parser.add_argument('--teacher-version',choices=['v1','v2'],default='v2')
args=parser.parse_args()
policy=teacher_v1 if args.teacher_version=='v1' else teacher
for name in ('easy','medium','hard'):
    config=json.loads((ROOT/f'config/mazes/{name}.json').read_text())
    cells=set(map(tuple,config['cells']));pos=(0,0);heading=1;memory=TopologicalMemory();moves=0;turns=0
    directions=((0,1),(1,0),(0,-1),(-1,0));history=[]
    for step in range(500):
        distances=[]
        for o in (0,-1,1):
            dx,dy=directions[(heading+o)%4]
            distances.append(10 if (pos[0]+dx,pos[1]+dy) in cells else 1.8)
        sectors=dict(zip(['front_m','left_m','right_m'],distances));sectors['back_m']=None
        ctx=memory.observe(pos[1]*4,pos[0]*4,heading*90,sectors)
        allowed=['TURN_LEFT','TURN_RIGHT','TURN_AROUND','HOVER']
        if distances[0]>4.85:allowed.insert(0,'MOVE_FORWARD')
        obs=NavigationObservation(sectors,heading*90,(pos[1]*4,pos[0]*4),tuple(allowed),tuple(history[-10:]),(),{},nav_memory=ctx)
        action=LABEL_TO_ACTION[policy(features(obs))]
        if action=='MOVE_FORWARD':
            dx,dy=directions[heading];pos=(pos[0]+dx,pos[1]+dy);moves+=1
        else:heading=(heading+{'TURN_LEFT':-1,'TURN_RIGHT':1,'TURN_AROUND':2,'HOVER':0}[action])%4;turns+=1
        memory.complete(action,pos[1]*4,pos[0]*4);history.append(action)
        if pos==tuple(config['goal_cell']):break
    results.append(dict(source='OFFLINE_GRID_SENSOR_EMULATION_NOT_REAL_FLIGHT',maze=name,goal_reached=pos==tuple(config['goal_cell']),
                        decisions=step+1,moves=moves,turns=turns,known_places=len(memory.nodes)))
(ROOT/f'results/phase3/offline-memory-debug-{args.teacher_version}.json').write_text(json.dumps(results,indent=2))
print(json.dumps(results,indent=2))
