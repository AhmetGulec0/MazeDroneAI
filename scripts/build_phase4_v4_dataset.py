"""Broad topology coverage plus minimal, identical training/runtime observation protocol."""
import hashlib,json,random,sys
from collections import Counter
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from scripts.build_phase4_dataset import graph,samples
from scripts.build_navigation_dataset import canonical
from src.phase4.protocol import serialize,VERSION
ROOT=Path(__file__).resolve().parents[1]
def main():
    out=ROOT/'data/phase4/v4';out.mkdir(parents=True,exist_ok=True)
    if (out/'manifest.json').exists():raise FileExistsError('Preserve V4 dataset')
    used=set()
    for p in list((ROOT/'data/phase3').glob('*/manifest.json'))+list((ROOT/'data/phase4').glob('*/manifest.json')):
        m=json.loads(p.read_text())
        for s in ('train','validation','test'):used.update(m[s]['topology_ids'])
    for p in (ROOT/'config/mazes').glob('*.json'):
        cells=set(map(tuple,json.loads(p.read_text())['cells']));used.add(canonical([(a,b) for a in cells for b in cells if a<b and abs(a[0]-b[0])+abs(a[1]-b[1])==1]))
    for p in (ROOT/'results/phase3/synthetic-rollouts').glob('*/summary.json'):
        used.update(r['topology_id'] for r in json.loads(p.read_text()))
    seed=40000;manifest={}
    for split,total in [('train',20000),('validation',4000),('test',4000)]:
        rows=[];counts=Counter();ids=[]
        while len(rows)<total:
            s=seed;seed+=1;g=graph(s);identity=canonical([(a,b) for a in g for b in g[a] if a<b])
            if identity in used:continue
            used.add(identity);ids.append(identity);pool=list(samples(g,s));random.Random(s+31).shuffle(pool);local=Counter()
            for f,label in pool:
                if counts[label]>=total//5 or local[label]>=8:continue
                rows.append(dict(source='SYNTHETIC_RUNTIME_MEMORY_MINIMAL_PROTOCOL',seed=s,topology_id=identity,features=f,prompt=serialize(f),label=label))
                counts[label]+=1;local[label]+=1
                if len(rows)==total:break
            if len(ids)%100==0:print(split,len(ids),len(rows),dict(counts),flush=True)
        p=out/f'{split}.jsonl';p.write_text(''.join(json.dumps(r)+'\n' for r in rows))
        manifest[split]=dict(size=len(rows),classes=dict(counts),topology_ids=ids,sha256=hashlib.sha256(p.read_bytes()).hexdigest())
    manifest.update(version='v4',seed_start=40000,final_worlds_excluded=True,all_prior_topologies_excluded=True,phase3_synthetic_topologies_excluded=True,
        rotation_reflection_grouping=True,protocol=VERSION,fields=['e','v','p','a'],real_flight_rows=0,graph_dimensions='3..12',loop_density=[0,.05,.15,.3,.5],
        max_rows_per_class_per_topology=8,teacher='Observable-state teacher for supervised training only; not a runtime fallback')
    (out/'manifest.json').write_text(json.dumps(manifest,indent=2));print(json.dumps({s:len(manifest[s]['topology_ids']) for s in ('train','validation','test')}),flush=True)
if __name__=='__main__':main()
