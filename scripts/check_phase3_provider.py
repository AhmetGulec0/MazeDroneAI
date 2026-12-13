"""Synthetic observable scenarios with a real selected provider; not flight results."""
import argparse
import asyncio
import json
import sys
from datetime import datetime,timezone
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from src.llm.factory import make_provider
from src.llm.navigation import NavigationObservation,DecisionValidator
from src.navigation.protocol import LABELS,LABEL_TO_ACTION,ACTION_TO_LABEL
from src.navigation.classical import teacher
ROOT=Path(__file__).resolve().parents[1]

async def main(name):
    provider=make_provider(name);await provider.verify();results=[]
    scenarios=[dict(s='100?',e='100?',v='0000',p='-',d=0,c=0,h='-',a='FLRBH'),
               dict(s='010?',e='0101',v='0001',p='B',d=0,c=0,h='F',a='LRBH'),
               dict(s='001?',e='0011',v='0001',p='B',d=0,c=0,h='F',a='LRBH'),
               dict(s='000?',e='0001',v='0001',p='B',d=1,c=0,h='F',a='LRBH'),
               dict(s='111?',e='1111',v='2221',p='F',d=0,c=1,h='F',a='FLRBH'),
               dict(s='111?',e='1111',v='2101',p='B',d=0,c=0,h='F',a='FLRBH')]
    for f in scenarios:
        sectors=dict(zip(('front_m','left_m','right_m','back_m'),[10 if v=='1' else 1.8 if v=='0' else None for v in f['s']]))
        exits={LABEL_TO_ACTION[LABELS[i]]:dict(state={'1':'OPEN','0':'BLOCKED','?':'UNKNOWN'}[f['e'][i]],traversals=int(f['v'][i]),failures=0) for i in range(4)}
        obs=NavigationObservation(sectors,90,(0,0),tuple(LABEL_TO_ACTION[a] for a in f['a']),
                                  (LABEL_TO_ACTION[f['h']],) if f['h']!='-' else (),(),{},
                                  nav_memory=dict(exits=exits,parent_action=LABEL_TO_ACTION.get(f['p']),dead_end=bool(f['d']),loop=dict(spinning=bool(f['c']))))
        raw,latency=await provider.decide(obs);decision=DecisionValidator().validate(raw,obs)
        results.append(dict(source='SYNTHETIC_SCENARIO_REAL_PROVIDER',model=name,features=f,raw=raw,
                            prompt_version=provider.prompts.version,generated=getattr(provider,'last_generation',None),
                            expected=teacher(f),actual=ACTION_TO_LABEL[decision.action],latency_s=latency))
    if hasattr(provider,'close'):await provider.close()
    path=ROOT/'results/phase3'/('provider-'+name+'-'+datetime.now(timezone.utc).strftime('%H%M%S')+'.json')
    path.write_text(json.dumps(results,indent=2));print(json.dumps(results,indent=2))
    print('Observable scenario matches:',sum(r['expected']==r['actual'] for r in results),'/',len(results))

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--model',choices=['gemma','tinystories','classical'],required=True)
    asyncio.run(main(p.parse_args().model))
