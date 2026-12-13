"""Actual Gemma calls with explicitly SYNTHETIC unit scenarios; no flight evidence."""
import asyncio
import json
import sys
from dataclasses import asdict
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from src.llm.navigation import NavigationObservation,OllamaProvider,DecisionValidator

async def main():
    provider=OllamaProvider()
    await provider.verify()
    results=[]
    for f,l,r,expected in [(2,10,2,'TURN_LEFT'),(2,2,10,'TURN_RIGHT'),(10,2,2,'MOVE_FORWARD'),(2,2,2,'TURN_AROUND')]:
        actions=('HOVER','MOVE_FORWARD','TURN_LEFT','TURN_RIGHT','TURN_AROUND') if f>4.85 else ('HOVER','TURN_LEFT','TURN_RIGHT','TURN_AROUND')
        observation=NavigationObservation(dict(front_m=f,left_m=l,right_m=r,back_m=None),90,(0,0),actions,(),(),{})
        raw,latency=await provider.decide(observation)
        decision=DecisionValidator().validate(raw,observation)
        results.append(dict(source='SYNTHETIC_SCENARIO_REAL_LLM',observation=asdict(observation),raw=raw,
                            expected=expected,pass_test=decision.action==expected,latency_s=latency))
    root=Path(__file__).resolve().parents[1]
    (root/'results/phase2/llm-contract.json').write_text(json.dumps(results,indent=2))
    print(json.dumps(results,indent=2))
    return 0 if all(r['pass_test'] for r in results) else 1

raise SystemExit(asyncio.run(main()))
