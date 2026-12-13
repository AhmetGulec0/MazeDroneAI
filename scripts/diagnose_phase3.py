"""Read-only replay and sensor diagnosis. Never used by a flight/provider."""
import json
import sys
from collections import Counter
from pathlib import Path
from types import SimpleNamespace
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from src.navigation.protocol import features,serialize,ACTION_TO_LABEL
from src.navigation.classical import teacher
from src.llm.tiny_engine import TinyEngine
ROOT=Path(__file__).resolve().parents[1]

def main():
    active=json.loads((ROOT/'config/tinystories_active.json').read_text())
    engine=TinyEngine(ROOT/active['checkpoint'])
    results=[]
    for mission in ['20261210T130215266539_navigate','20261210T133642364223_navigate']:
        folder=ROOT/'results/phase3/flights'/mission
        events=[json.loads(line) for line in (folder/'events.jsonl').read_text().splitlines()]
        records=[]
        for event in events:
            if event['kind']!='llm_raw':continue
            obs=SimpleNamespace(**event['observation']);actual=features(obs)
            aligned={**actual,'c':int(obs.nav_memory['loop']['spinning'])}
            target=teacher(actual)
            predicted=engine.generate(serialize(actual),actual['a'])
            other=engine.generate(serialize(aligned),aligned['a'])
            records.append(dict(position=obs.local_position,actual_features=actual,training_c_features=aligned,
                                recorded_label=ACTION_TO_LABEL[json.loads(event['raw'])['action']],
                                replay_label=predicted,training_c_label=other,observable_teacher=target))
        results.append(dict(source='OFFLINE_REPLAY_NOT_FLIGHT',mission=mission,checkpoint_sha256=engine.digest,
                            decisions=len(records),actual_matches=sum(r['replay_label']==r['observable_teacher'] for r in records),
                            training_c_matches=sum(r['training_c_label']==r['observable_teacher'] for r in records),records=records))
    (ROOT/'results/phase3/input-replay-diagnosis.json').write_text(json.dumps(results,indent=2))
    print(json.dumps([{k:v for k,v in r.items() if k!='records'} for r in results],indent=2))

if __name__=='__main__':main()
