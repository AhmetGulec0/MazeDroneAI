"""Aggregate every finished real run, retaining failures and unknown measurements."""
import csv
import json
import math
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]

def summarize():
    runs=[]
    latencies=[]
    for path in sorted((ROOT/'results/phase2').glob('*/summary.json')):
        run=json.loads(path.read_text())
        events=[json.loads(x) for x in path.with_name('events.jsonl').read_text().splitlines()]
        raw=[e for e in events if e['kind']=='llm_raw']
        applied=[e for e in events if e['kind']=='applied']
        assert len(raw)==run['llm_decisions'],path
        pending=None
        for e in events:
            if e['kind']=='llm_raw':
                pending=None
            elif e['kind']=='validated':
                pending=e['decision']['action']
            elif e['kind']=='applied':
                assert pending==e['action'],path
                pending=None
        rows=list(csv.DictReader(path.with_name('telemetry.csv').open()))
        run['maximum_altitude_m']=max((float(r['altitude']) for r in rows),default=None)
        run['minimum_wall_violating_samples']=sum(bool(r['minimum_m']) and float(r['minimum_m'])<.65 for r in rows)
        run['applied_actions']=len(applied)
        run['setpoints_during_llm']=[e['setpoints_during_llm'] for e in raw]
        run['flight_tests_passed']=[e['action'] for e in events if e['kind']=='flight_test_pass']
        run['prompt_versions']=[e.get('prompt_version','unversioned-initial') for e in events if e['kind']=='model']
        run['record_consistency']='PASS'
        if run['mode']=='navigate':
            latencies += [r['latency_s'] for r in raw]
        runs.append(run)
    ordered=sorted(latencies)
    result=dict(runs=runs, total_navigation_decisions=len(latencies),
                navigation_mean_s=sum(latencies)/len(latencies) if latencies else None,
                navigation_p95_s=ordered[math.ceil(.95*len(ordered))-1] if ordered else None,
                airborne_navigation_runs=sum(r['mode']=='navigate' and r['setpoints']>0 for r in runs),
                successful_navigation_runs=sum(r['mode']=='navigate' and r['result']=='COMPLETED' for r in runs))
    (ROOT/'results/phase2/aggregate.json').write_text(json.dumps(result,indent=2))
    print(json.dumps(result,indent=2))
    return result

if __name__=='__main__':
    summarize()
