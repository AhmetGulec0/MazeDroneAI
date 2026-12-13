"""Finite independent takeoff repetitions followed by one real Gemma Hard attempt."""
import json
import subprocess
import sys
from datetime import datetime,timezone
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from src.phase4.runtime import source_snapshot
signature=source_snapshot();dest=ROOT/'results/phase4/experiments';dest.mkdir(parents=True,exist_ok=True)
stamp=datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S')
existing=[json.loads(p.read_text()) for p in (ROOT/'results/phase4/flights').glob('*/summary.json')]
completed=[r for r in existing if r['mode']=='takeoff-test' and r['runtime_signature']==signature and r['result']=='COMPLETED' and r['collision_events']==0 and r['landed_disarmed']]
plan=[('easy','gemma','takeoff-test',300)]*max(0,3-len(completed))+[('hard','gemma','navigate',1200)]
with (dest/f'{stamp}.jsonl').open('x') as manifest:
    for index,(maze,model,mode,limit) in enumerate(plan):
        before=set((ROOT/'results/phase4/flights').glob('*/summary.json'))
        with (dest/f'{stamp}_{index}_{maze}_{mode}.stdout.log').open('x') as log:
            print('START',maze,mode,flush=True)
            code=subprocess.run(['bash',str(ROOT/'scripts/demo_phase4.sh'),maze,model,mode,str(limit)],stdout=log,stderr=subprocess.STDOUT).returncode
        new=set((ROOT/'results/phase4/flights').glob('*/summary.json'))-before
        result=dict(maze=maze,model=model,mode=mode,exit_code=code,summaries=[str(p.relative_to(ROOT)) for p in new])
        manifest.write(json.dumps(result)+'\n');manifest.flush();print(json.dumps(result),flush=True)
        if not new or any(not json.loads(p.read_text())['landed_disarmed'] for p in new):raise RuntimeError('No safe completed record; queue stopped')
