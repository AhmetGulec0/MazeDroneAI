"""Generic finite observed-memory curriculum; no real maze/flight row is a target."""
import hashlib,itertools,json,random,sys
from collections import Counter
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from scripts.build_phase4_dataset import graph,samples
from scripts.build_navigation_dataset import canonical
from src.navigation.classical import teacher
from src.phase4.protocol import serialize,VERSION
ROOT=Path(__file__).resolve().parents[1]
def main():
    out=ROOT/'data/phase4/v5';out.mkdir(parents=True,exist_ok=True)
    if (out/'manifest.json').exists():raise FileExistsError('Preserve existing V5')
    old=json.loads((ROOT/'data/phase4/v4/manifest.json').read_text());manifest={};used=set()
    for path in list((ROOT/'data/phase3').glob('*/manifest.json'))+list((ROOT/'data/phase4').glob('*/manifest.json')):
        m=json.loads(path.read_text())
        for split in ('train','validation','test'):used.update(m[split]['topology_ids'])
    for path in (ROOT/'config/mazes').glob('*.json'):
        cells=set(map(tuple,json.loads(path.read_text())['cells']));used.add(canonical([(a,b) for a in cells for b in cells if a<b and abs(a[0]-b[0])+abs(a[1]-b[1])==1]))
    for phase in ('phase3','phase4'):
        for path in (ROOT/f'results/{phase}/synthetic-rollouts').glob('*/summary.json'):used.update(r['topology_id'] for r in json.loads(path.read_text()))
    real=[json.loads(l) for l in (ROOT/'data/phase4/v4/train.jsonl').read_text().splitlines()]
    curriculum=[]
    # Each direction is unknown/untraversed, blocked/untraversed, or observed
    # open with 0/1/2 marks. Parent must be a previously traversed open edge.
    for states in itertools.product([('?',0),('0',0),('1',0),('1',1),('1',2)],repeat=4):
        exits=''.join(s for s,v in states);marks=''.join(str(v) for s,v in states)
        parents=['-']+['FLRB'[i] for i,(s,v) in enumerate(states) if s=='1' and v>0]
        allowed=['LRBH','H']+(['FLRBH'] if exits[0]=='1' else [])
        for parent,a in itertools.product(parents,allowed):
            f=dict(e=exits,v=marks,p=parent,a=a)
            curriculum.append(dict(source='ABSTRACT_OBSERVABLE_MEMORY_CURRICULUM',topology_id=None,features=f,prompt=serialize(f),label=teacher(f)))
    rows=real+curriculum
    p=out/'train.jsonl';p.write_text(''.join(json.dumps(r)+'\n' for r in rows))
    manifest['train']=dict(size=len(rows),topology_rows=len(real),curriculum_rows=len(curriculum),classes=dict(Counter(r['label'] for r in rows)),
        topology_ids=old['train']['topology_ids'],sha256=hashlib.sha256(p.read_bytes()).hexdigest())
    seed=60000
    for split in ('validation','test'):
        rows=[];counts=Counter();ids=[]
        while len(rows)<4000:
            s=seed;seed+=1;g=graph(s);identity=canonical([(a,b) for a in g for b in g[a] if a<b])
            if identity in used:continue
            used.add(identity);ids.append(identity);pool=list(samples(g,s));random.Random(s+37).shuffle(pool);local=Counter()
            for f,label in pool:
                if counts[label]>=800 or local[label]>=8:continue
                rows.append(dict(source='SYNTHETIC_RUNTIME_MEMORY_HELDOUT',seed=s,topology_id=identity,features=f,prompt=serialize(f),label=label));counts[label]+=1;local[label]+=1
                if len(rows)==4000:break
        p=out/f'{split}.jsonl';p.write_text(''.join(json.dumps(r)+'\n' for r in rows))
        manifest[split]=dict(size=len(rows),classes=dict(counts),topology_ids=ids,sha256=hashlib.sha256(p.read_bytes()).hexdigest())
    manifest.update(version='v5',protocol=VERSION,parent_training_dataset='v4 training split only',new_holdout_seed_start=60000,
        final_worlds_excluded=True,previous_holdout_topologies_excluded=True,rotation_reflection_grouping=True,real_flight_rows=0,
        curriculum='complete generic valid exit/edge-mark/parent/admissibility combinations; no coordinates, goals, geometry or flight rows',
        teacher='supervised observable-state labels only; never runtime action fallback')
    (out/'manifest.json').write_text(json.dumps(manifest,indent=2));print(json.dumps({s:{k:v for k,v in manifest[s].items() if k in ('size','curriculum_rows','topology_rows')} for s in ('train','validation','test')}))
if __name__=='__main__':main()
