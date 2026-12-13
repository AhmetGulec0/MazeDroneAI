"""V3: actual runtime memory serializer on diverse unseen synthetic graphs.
No real-flight observation, final maze geometry or target enters any training row.
"""
import hashlib,json,random,sys
from collections import Counter
from pathlib import Path
from types import SimpleNamespace
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from scripts.build_navigation_dataset import canonical
from src.memory.topology import TopologicalMemory
from src.navigation.protocol import features,serialize,LABEL_TO_ACTION
from src.navigation.classical import teacher
ROOT=Path(__file__).resolve().parents[1]
DIRS=((0,1),(1,0),(0,-1),(-1,0))

def graph(seed):
    rng=random.Random(seed);w,h=rng.randint(3,12),rng.randint(3,12)
    g={(x,y):set() for x in range(w) for y in range(h)};stack=[(0,0)];seen=set(stack)
    while stack:
        a=stack[-1];opts=[(a[0]+x,a[1]+y) for x,y in DIRS if (a[0]+x,a[1]+y) in g and (a[0]+x,a[1]+y) not in seen]
        if not opts:stack.pop();continue
        b=rng.choice(opts);g[a].add(b);g[b].add(a);seen.add(b);stack.append(b)
    density=rng.choice([0,.05,.15,.3,.5])
    for a in g:
        for dx,dy in DIRS[:2]:
            b=(a[0]+dx,a[1]+dy)
            if b in g and rng.random()<density:g[a].add(b);g[b].add(a)
    return g

def samples(g,seed):
    rng=random.Random(seed+501);pos=rng.choice(list(g));heading=rng.randrange(4);mem=TopologicalMemory()
    for step in range(1000):
        sectors={}
        for key,o in [('front_m',0),('left_m',-1),('right_m',1)]:
            dx,dy=DIRS[(heading+o)%4];sectors[key]=10. if (pos[0]+dx,pos[1]+dy) in g[pos] else 1.8
        sectors['back_m']=None
        context=mem.observe(pos[1]*4,pos[0]*4,heading*90,sectors)
        allowed=('MOVE_FORWARD',) if sectors['front_m']>4.85 else ()
        allowed+=('TURN_LEFT','TURN_RIGHT','TURN_AROUND','HOVER')
        if rng.random()<.15:allowed=('HOVER',);sectors={k:None for k in sectors}
        obs=SimpleNamespace(sectors=sectors,nav_memory=context,candidate_visits={},recent_actions=tuple(mem.actions),allowed_actions=allowed)
        f=features(obs);label=teacher(f)
        yield f,label
        # Exploration is for dataset coverage only, not the label or flight runtime.
        action=label if rng.random()>.35 else rng.choice(f['a'])
        if action=='F':
            dx,dy=DIRS[heading];pos=(pos[0]+dx,pos[1]+dy)
        elif action in 'LRB':heading=(heading+{'L':-1,'R':1,'B':2}[action])%4
        mem.complete(LABEL_TO_ACTION[action],pos[1]*4,pos[0]*4)

def main():
    out=ROOT/'data/phase4/v3';out.mkdir(parents=True,exist_ok=True)
    if (out/'manifest.json').exists():raise FileExistsError('Preserve existing V3 dataset')
    forbidden=set()
    for p in (ROOT/'config/mazes').glob('*.json'):
        cells=set(map(tuple,json.loads(p.read_text())['cells']))
        forbidden.add(canonical([(a,b) for a in cells for b in cells if a<b and abs(a[0]-b[0])+abs(a[1]-b[1])==1]))
    used=set(forbidden)
    for p in (ROOT/'data/phase3').glob('*/manifest.json'):
        m=json.loads(p.read_text())
        for split in ('train','validation','test'):used.update(m[split]['topology_ids'])
    seed=30000;manifest={}
    for split,total in [('train',15000),('validation',3000),('test',3000)]:
        rows=[];counts=Counter();ids=[]
        while len(rows)<total:
            s=seed;seed+=1;g=graph(s);identity=canonical([(a,b) for a in g for b in g[a] if a<b])
            if identity in used:continue
            used.add(identity);ids.append(identity)
            for f,label in samples(g,s):
                if counts[label]>=total//5:continue
                rows.append(dict(source='SYNTHETIC_RUNTIME_MEMORY_TEACHER',seed=s,topology_id=identity,features=f,prompt=serialize(f),label=label));counts[label]+=1
                if len(rows)==total:break
        p=out/f'{split}.jsonl';p.write_text(''.join(json.dumps(r)+'\n' for r in rows),encoding='utf-8')
        manifest[split]=dict(size=total,classes=dict(counts),topology_ids=ids,sha256=hashlib.sha256(p.read_bytes()).hexdigest())
    manifest.update(version='v3',seed_start=30000,final_worlds_excluded=True,prior_datasets_topologies_excluded=True,
                    rotation_reflection_grouping=True,runtime_memory=True,graph_dimensions='3..12',loop_density=[0,.05,.15,.3,.5],
                    exploration_probability=.35,teacher='observable-state teacher; no goal, no shortest route',real_flight_rows=0)
    (out/'manifest.json').write_text(json.dumps(manifest,indent=2),encoding='utf-8')
    print(json.dumps({k:len(v['topology_ids']) for k,v in manifest.items() if isinstance(v,dict)}))
if __name__=='__main__':main()
