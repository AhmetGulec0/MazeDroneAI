"""Measure the actual original tokenizer on the synthetic compact protocol."""
import json
import statistics
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from src.llm.tiny_engine import TinyEngine
ROOT=Path(__file__).resolve().parents[1]
engine=TinyEngine(ROOT/'models/tinystories/original/stories260K.pt')
rows=[json.loads(line) for line in (ROOT/'data/phase3/v2/train.jsonl').read_text().splitlines()]
lengths=[len(engine.prefix(r['prompt'])) for r in rows]
result=dict(source='SYNTHETIC_PROTOCOL_TOKENIZATION_NOT_FLIGHT',tokenizer='original tok512.model',vocabulary=512,
            prompt_tokens_including_bos=dict(min=min(lengths),mean=statistics.mean(lengths),p95=sorted(lengths)[int(.95*len(lengths))-1],max=max(lengths)),
            action_token_ids_with_eos=engine.paths,representative_prompt=rows[0]['prompt'],representative_ids=engine.prefix(rows[0]['prompt']),
            full_action_tokens={s:engine.tokenizer.encode(s) for s in ['FORWARD','LEFT','RIGHT','BACK','HOVER']})
(ROOT/'results/phase3/tokenization-stats.json').write_text(json.dumps(result,indent=2))
print(json.dumps(result))
