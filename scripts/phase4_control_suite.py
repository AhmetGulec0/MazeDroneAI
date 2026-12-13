"""Three independent real starts, one per unchanged maze, one frozen source/config."""
import json,subprocess,sys
from datetime import datetime,timezone
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from src.phase4.runtime import source_snapshot
signature=source_snapshot();stamp=datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%f')
out=ROOT/'results/phase4/control-suites'/stamp;out.mkdir(parents=True)
rows=[]
for maze in ('easy','medium','hard'):
    before=set((ROOT/'results/phase4/flights').glob('*/summary.json'))
    with (out/(maze+'.log')).open('x') as log:
        print('START',maze,flush=True)
        code=subprocess.run(['bash',str(ROOT/'scripts/demo_phase4.sh'),maze,'tinystories','takeoff-test','300'],stdout=log,stderr=subprocess.STDOUT).returncode
    paths=set((ROOT/'results/phase4/flights').glob('*/summary.json'))-before
    records=[json.loads(p.read_text()) for p in paths]
    rows.append(dict(maze=maze,exit_code=code,records=[p.parent.name for p in paths],source_signature=signature,
                     pass_=len(records)==1 and records[0]['runtime_signature']==signature and records[0]['result']=='COMPLETED' and records[0].get('collision_events')==0 and records[0].get('landed_disarmed') is True))
    (out/'suite.json').write_text(json.dumps(rows,indent=2));print(json.dumps(rows[-1]),flush=True)
    if not records or any(r.get('landed_disarmed') is not True for r in records):raise RuntimeError('Disarm not verified; suite stopped')
print(json.dumps(dict(passed=sum(r['pass_'] for r in rows),n=len(rows),source_signature=signature)),flush=True)
