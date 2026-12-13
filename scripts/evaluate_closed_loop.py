"""Independent synthetic topology rollout QA. This is NOT Gazebo flight evidence."""
import csv
import argparse
import json
import sys
from datetime import datetime,timezone
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from scripts.build_navigation_dataset import graph,canonical
from src.llm.tiny_engine import TinyEngine
from src.llm.navigation import NavigationObservation
from src.memory.topology import TopologicalMemory
from src.navigation.protocol import features,serialize,LABEL_TO_ACTION
from src.navigation.classical import teacher
ROOT=Path(__file__).resolve().parents[1]

def main():
    parser=argparse.ArgumentParser();parser.add_argument('--phase4',action='store_true');parser.add_argument('--seed-start',type=int,default=90000);parser.add_argument('--graphs',type=int,default=10);args=parser.parse_args()
    selected=json.loads((ROOT/('config/phase4/tinystories_active.json' if args.phase4 else 'config/tinystories_active.json')).read_text())
    protocol_serialize=serialize
    if args.phase4 and selected.get('protocol')=='phase4-edge-marks-parent-allowed-v4':
        from src.phase4.protocol import serialize as protocol_serialize
    engines={'original':TinyEngine(ROOT/'models/tinystories/original/stories260K.pt'),
             'finetuned':TinyEngine(ROOT/selected['checkpoint'])}
    excluded=set()
    for version in ('v1','v2'):
        manifest=json.loads((ROOT/f'data/phase3/{version}/manifest.json').read_text())
        excluded.update(t for split in ('train','validation','test') for t in manifest[split]['topology_ids'])
    for path in (ROOT/'config/mazes').glob('*.json'):
        cells=set(map(tuple,json.loads(path.read_text())['cells']))
        excluded.add(canonical([(a,b) for a in cells for b in cells if a<b and abs(a[0]-b[0])+abs(a[1]-b[1])==1]))
    if args.phase4:
        for path in (ROOT/'data/phase4').glob('*/manifest.json'):
            manifest=json.loads(path.read_text())
            excluded.update(t for split in ('train','validation','test') for t in manifest[split]['topology_ids'])
    run=datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%f')
    dest=ROOT/('results/phase4/synthetic-rollouts' if args.phase4 else 'results/phase3/synthetic-rollouts')/run;dest.mkdir(parents=True)
    results=[]
    directions=((0,1),(1,0),(0,-1),(-1,0))
    with (dest/'steps.jsonl').open('x') as trace:
        accepted=0
        for seed in range(args.seed_start,args.seed_start+1000):
            g=graph(seed);topology=canonical([(a,b) for a in g for b in g[a] if a<b])
            if topology in excluded:continue
            excluded.add(topology);accepted+=1
            goal=max(g,key=lambda p:p[0]+p[1])
            for model in ('original','finetuned','classical'):
                pos=(0,0);heading=1;memory=TopologicalMemory();history=[];result='STEP_LIMIT'
                for step in range(512):
                    sectors={}
                    for key,offset in [('front_m',0),('left_m',-1),('right_m',1)]:
                        dx,dy=directions[(heading+offset)%4]
                        sectors[key]=10.0 if (pos[0]+dx,pos[1]+dy) in g[pos] else 1.8
                    sectors['back_m']=None
                    context=memory.observe(pos[1]*4,pos[0]*4,heading*90,sectors)
                    allowed=('HOVER','TURN_LEFT','TURN_RIGHT','TURN_AROUND')
                    if sectors['front_m']>4.85:allowed+=('MOVE_FORWARD',)
                    obs=NavigationObservation(sectors,heading*90,(pos[1]*4,pos[0]*4),allowed,tuple(history[-10:]),(),{},nav_memory=context)
                    f=features(obs)
                    label=teacher(f) if model=='classical' else engines[model].generate(protocol_serialize(f),f['a'])
                    trace.write(json.dumps(dict(source='SYNTHETIC_CLOSED_LOOP_NOT_FLIGHT',seed=seed,topology_id=topology,
                                               model=model,step=step,features=f,label=label))+'\n')
                    action=LABEL_TO_ACTION[label]
                    if label=='F':
                        dx,dy=directions[heading];pos=(pos[0]+dx,pos[1]+dy)
                    elif label in 'LRB':heading=(heading+dict(L=-1,R=1,B=2)[label])%4
                    memory.complete(action,pos[1]*4,pos[0]*4);history.append(action)
                    if pos==goal:result='GOAL';break
                    if context['loop']['repeated_heading']>=12:result='LOOP';break
                row=dict(source='SYNTHETIC_CLOSED_LOOP_NOT_FLIGHT',seed=seed,topology_id=topology,model=model,
                         checkpoint_sha256=engines[model].digest if model in engines else None,result=result,
                         decisions=step+1,known_places=len(memory.nodes),goal=goal)
                results.append(row);print(json.dumps(row),flush=True)
                (dest/'summary.json').write_text(json.dumps(results,indent=2))
            if accepted==args.graphs:break
    (dest/'summary.json').write_text(json.dumps(results,indent=2))
    with (dest/'summary.csv').open('x',newline='') as file:
        writer=csv.DictWriter(file,fieldnames=list(results[0]));writer.writeheader();writer.writerows(results)

if __name__=='__main__':main()
