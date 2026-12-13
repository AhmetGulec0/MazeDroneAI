"""Sequential REAL SITL suite. Failures remain in the denominator; never parallel flights."""
import argparse
import fcntl
import json
import subprocess
import time
import sys
from datetime import datetime,timezone
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from src.llm.factory import make_provider
from src.navigation.phase3 import MemoryMission

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--repetitions',type=int,default=3)
    parser.add_argument('--timeout',type=int,default=600)
    parser.add_argument('--models',nargs='+',choices=['gemma','tinystories','classical'])
    parser.add_argument('--mazes',nargs='+',choices=['easy','medium','hard'])
    parser.add_argument('--pairs',nargs='+',choices=[f'{model}:{maze}' for model in ('gemma','tinystories','classical') for maze in ('easy','medium','hard')])
    args=parser.parse_args()
    suite_lock=(ROOT/'logs/phase3-suite.lock').open('a')
    fcntl.flock(suite_lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
    output=ROOT/'results/phase3/experiments'
    output.mkdir(parents=True,exist_ok=True)
    run=datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S')
    # Wait for a manually launched mission to land before restarting its simulator.
    with (ROOT/'logs/mission.lock').open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX)
    with (ROOT/'logs/demo.lock').open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX)
    plan=[('gemma','hard'),('gemma','medium'),('tinystories','easy'),('tinystories','medium'),('tinystories','hard'),
          ('classical','easy'),('classical','medium'),('classical','hard'),('gemma','easy')]
    with (output/f'{run}.jsonl').open('x') as manifest:
        for model,maze in plan:
            if args.pairs and f'{model}:{maze}' not in args.pairs:continue
            if args.models and model not in args.models:continue
            if args.mazes and maze not in args.mazes:continue
            target=args.repetitions
            provider=make_provider(model)
            # Resumable: include all previous completed AND failed Phase 3 attempts.
            existing=[]
            for path in (ROOT/'results/phase3/flights').glob('*/summary.json'):
                item=json.loads(path.read_text())
                if item.get('model_mode')!=model or item['maze']!=maze:continue
                events=[json.loads(line) for line in path.with_name('events.jsonl').read_text().splitlines()]
                versions={e['prompt_version'] for e in events if e['kind']=='model'}
                if versions!={provider.prompts.version}:continue
                if item.get('startup_version')!=MemoryMission.STARTUP_VERSION:continue
                if not any(e['kind']=='startup_hold_verified' for e in events):continue
                if model=='tinystories':
                    if item.get('checkpoint_sha256')!=provider.expected:continue
                    if any(' aH' in e.get('prompt','') for e in events if e['kind']=='llm_raw'):continue
                existing.append(item)
            manifest.write(json.dumps(dict(kind='cohort_plan',model=model,maze=maze,target=target,
                                           startup_version=MemoryMission.STARTUP_VERSION,
                                           comparable_existing=[r['mission_id'] for r in existing],prompt_version=provider.prompts.version))+'\n');manifest.flush()
            for repetition in range(len(existing),target):
                ident=f'{run}_{model}_{maze}_{repetition+1}'
                before=set((ROOT/'results/phase3/flights').glob('*/summary.json'))
                start=time.monotonic()
                print('START',ident,flush=True)
                with (output/f'{ident}.stdout.log').open('x') as log:
                    process=subprocess.run(['bash',str(ROOT/'scripts/demo.sh'),maze,'navigate','headless',model,str(args.timeout)],
                                           cwd=ROOT,stdout=log,stderr=subprocess.STDOUT)
                new=set((ROOT/'results/phase3/flights').glob('*/summary.json'))-before
                item=dict(experiment=ident,source='REAL_SITL',model=model,maze=maze,repetition=repetition+1,
                          timeout_s=args.timeout,exit_code=process.returncode,wall_seconds=time.monotonic()-start,
                          summaries=[str(p.relative_to(ROOT)) for p in sorted(new)])
                manifest.write(json.dumps(item)+'\n');manifest.flush()
                print('FINISH',json.dumps(item),flush=True)
                if not new:
                    raise RuntimeError('Launch produced no flight summary; queue stopped, no further trial slots consumed')
                if any(not json.loads(p.read_text()).get('landed_disarmed',False) for p in new):
                    raise RuntimeError('A mission did not confirm disarming; inspect before simulator restart')

if __name__=='__main__':main()
