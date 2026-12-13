"""Synthetic topology-grouped dataset; teacher sees only the serialized features."""
import hashlib
import argparse
import json
import random
import sys
from collections import Counter
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from src.navigation.protocol import serialize,LABELS
from src.navigation.classical import teacher
ROOT=Path(__file__).resolve().parents[1]

def canonical(edges):
    variants=[]
    for swap in (False,True):
        for sx in (-1,1):
            for sy in (-1,1):
                changed=[]
                for a,b in edges:
                    points=[]
                    for x,y in (a,b):
                        x,y=(y,x) if swap else (x,y)
                        points.append((sx*x,sy*y))
                    changed.append(points)
                minx=min(p[0] for e in changed for p in e)
                miny=min(p[1] for e in changed for p in e)
                normalized=sorted(tuple(sorted((x-minx,y-miny) for x,y in e)) for e in changed)
                variants.append(str(normalized))
    return hashlib.sha256(min(variants).encode()).hexdigest()

def graph(seed):
    rng=random.Random(seed)
    w,h=rng.randint(3,8),rng.randint(3,8)
    adjacency={(x,y):set() for x in range(w) for y in range(h)}
    stack=[(0,0)]; visited={(0,0)}
    while stack:
        a=stack[-1]
        options=[(a[0]+dx,a[1]+dy) for dx,dy in ((1,0),(-1,0),(0,1),(0,-1))
                 if (a[0]+dx,a[1]+dy) in adjacency and (a[0]+dx,a[1]+dy) not in visited]
        if not options:
            stack.pop();continue
        b=rng.choice(options);adjacency[a].add(b);adjacency[b].add(a);visited.add(b);stack.append(b)
    for a in adjacency:
        for b in ((a[0]+1,a[1]),(a[0],a[1]+1)):
            if b in adjacency and rng.random()<.15:
                adjacency[a].add(b);adjacency[b].add(a)
    return adjacency

def samples(g,seed):
    rng=random.Random(seed+9187)
    pos=rng.choice(list(g)); root=pos;heading=rng.randrange(4)
    parent={pos:None};marks=Counter();memory={};recent=[]
    directions=((0,1),(1,0),(0,-1),(-1,0))
    offsets=(0,-1,1,2)
    for _ in range(600):
        seen=memory.setdefault(pos,{})
        states=[]
        for i,o in enumerate(offsets):
            d=(heading+o)%4; dx,dy=directions[d];neighbor=(pos[0]+dx,pos[1]+dy)
            state='1' if neighbor in g[pos] else '0'
            if i<3:
                seen[d]=state
            states.append(state if i<3 else '?')
        exits=''.join(seen.get((heading+o)%4,'?') for o in offsets)
        visits=''.join(str(min(2,marks[(pos,(heading+o)%4)])) for o in offsets)
        pd='-'
        if parent.get(pos) is not None:
            par=parent[pos]
            for i,o in enumerate(offsets):
                dx,dy=directions[(heading+o)%4]
                if (pos[0]+dx,pos[1]+dy)==par:
                    pd=LABELS[i]
        f=dict(s=''.join(states),e=exits,v=visits,p=pd,d=int(exits.count('1')<=1 and '?' not in exits),
               c=int(len(recent)>=4 and all(a in 'LRB' for a in recent[-4:])),h=recent[-1] if recent else '-',
               a=('FLRBH' if states[0]=='1' else 'LRBH'))
        if rng.random()<.16:
            f={**f,'a':'H','s':'????'}
        label=teacher(f)
        yield f,label
        if label=='F':
            dx,dy=directions[heading];nxt=(pos[0]+dx,pos[1]+dy)
            if nxt not in g[pos]:
                raise ValueError('Teacher tried an unavailable edge')
            marks[(pos,heading)]+=1;marks[(nxt,(heading+2)%4)]+=1
            memory.setdefault(nxt,{})[(heading+2)%4]='1'
            if nxt not in parent:
                parent[nxt]=pos
            pos=nxt
        elif label in 'LRB':
            heading=(heading+{'L':-1,'R':1,'B':2}[label])%4
        recent.append(label)
        if pos==root and all(marks[(root,d)]>=2 for d,(dx,dy) in enumerate(directions) if (root[0]+dx,root[1]+dy) in g[root]):
            pos=rng.choice(list(g));root=pos;parent={pos:None};marks=Counter();memory={};recent=[]

def main():
    version='v2'
    parser=argparse.ArgumentParser()
    parser.add_argument('--output',type=Path,default=ROOT/f'data/phase3/{version}')
    args=parser.parse_args()
    dest=args.output
    if any((dest/name).exists() for name in ('train.jsonl','validation.jsonl','test.jsonl','manifest.json')):
        raise FileExistsError('Preserving existing dataset. Choose an empty directory with --output.')
    dest.mkdir(parents=True,exist_ok=True)
    forbidden=set()
    for p in (ROOT/'config/mazes').glob('*.json'):
        cells=set(map(tuple,json.loads(p.read_text())['cells']))
        edges=[(a,b) for a in cells for b in cells if a<b and abs(a[0]-b[0])+abs(a[1]-b[1])==1]
        forbidden.add(canonical(edges))
    old=json.loads((ROOT/'data/phase3/v1/manifest.json').read_text())
    used=set().union(*(set(old[k]['topology_ids']) for k in ('train','validation','test')))
    manifest={};seed=20000
    for split,total in [('train',15000),('validation',3000),('test',3000)]:
        counts=Counter();rows=[];topologies=[]
        while len(rows)<total:
            g=graph(seed);current_seed=seed;seed+=1
            edges=[(a,b) for a in g for b in g[a] if a<b]
            identity=canonical(edges)
            if identity in forbidden or identity in used:
                continue
            used.add(identity);topologies.append(identity)
            for f,label in samples(g,current_seed):
                if counts[label]>=total//5:
                    continue
                row=dict(source='SYNTHETIC_TOPOLOGY_TEACHER',seed=current_seed,topology_id=identity,
                         features=f,prompt=serialize(f),label=label)
                assert teacher(row['features'])==label
                rows.append(row);counts[label]+=1
                if len(rows)==total:
                    break
        file=dest/f'{split}.jsonl'
        file.write_text(''.join(json.dumps(r)+'\n' for r in rows))
        manifest[split]=dict(size=len(rows),classes=dict(counts),topology_ids=topologies,
                             sha256=hashlib.sha256(file.read_bytes()).hexdigest())
    sets=[set(v['topology_ids']) for v in manifest.values()]
    assert all(not sets[i]&sets[j] for i in range(3) for j in range(i+1,3))
    manifest.update(version=version,seed_start=20000,final_worlds_excluded=True,rotation_reflection_grouping=True,
                    teacher='observable features only; no target/shortest path',protocol='512-vocab unchanged')
    (dest/'manifest.json').write_text(json.dumps(manifest,indent=2))
    print(json.dumps({k:{'size':v['size'],'classes':v['classes'],'topologies':len(v['topology_ids'])} for k,v in manifest.items() if isinstance(v,dict)},indent=2))

if __name__=='__main__':main()
