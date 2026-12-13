"""Post-selection audit only. Real flight rows are never used to train/select weights."""
import json,sys
from pathlib import Path
from types import SimpleNamespace
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from src.llm.tiny_engine import TinyEngine
from src.navigation.protocol import features,serialize
from src.navigation.classical import teacher
from scripts.train_tinystories import evaluate
ROOT=Path(__file__).resolve().parents[1]
active=json.loads((ROOT/'config/phase4/tinystories_active.json').read_text())
if active.get('protocol')=='phase4-edge-marks-parent-allowed-v4':
    from src.phase4.protocol import serialize
e=TinyEngine(ROOT/active['checkpoint'],threads=2)
test=[json.loads(l) for l in (ROOT/'data/phase3/v2/test.jsonl').read_text().splitlines()]
for r in test:r['prompt']=serialize(r['features'])
audit=dict(source='POST_SELECTION_OFFLINE_AUDIT_NOT_FLIGHT',checkpoint_sha256=e.digest,
           protocol=active.get('protocol'),v2_test=evaluate(e,test),replay=[])
for phase,mission in [('phase3','20261210T130215266539_navigate'),('phase3','20261210T133642364223_navigate'),('phase4','20261210T213744776181_navigate')]:
    rows=[]
    for line in (ROOT/f'results/{phase}/flights'/mission/'events.jsonl').read_text().splitlines():
        d=json.loads(line)
        if d['kind']!='llm_raw':continue
        f=features(SimpleNamespace(**d['observation']));target=teacher(f);raw=e.generate(serialize(f),f['a'])
        rows.append(dict(features=f,prediction=raw,observable_teacher=target))
    audit['replay'].append(dict(mission=mission,matches=sum(r['prediction']==r['observable_teacher'] for r in rows),n=len(rows),records=rows))
out=ROOT/'results/phase4/model-audits';out.mkdir(exist_ok=True)
(out/(e.digest+'.json')).write_text(json.dumps(audit,indent=2))
print(json.dumps({**audit,'replay':[{k:v for k,v in r.items() if k!='records'} for r in audit['replay']]},indent=2))
