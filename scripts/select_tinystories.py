"""Select on validation only. Test metrics are not consulted for selection."""
import json
import sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from src.llm.selection import select_validation
runs=[]
for p in (ROOT/'results/phase3/training').glob('*/metrics.json'):
    r=json.loads(p.read_text())
    if r.get('stage')=='full' and r.get('dataset_version')=='v2':runs.append(r)
if not runs:raise SystemExit('No completed full training run')
selected=select_validation(runs)
manifest=dict(checkpoint=selected['checkpoint'],sha256=selected['checkpoint_sha256'],seed=selected['seed'],
              selection='validation accuracy then validation macro-F1, then smaller seed; test not used',
              validation_accuracy=selected['validation']['accuracy'],protocol='compact-v1-original-512-tokenizer')
manifest['dataset_version']='v2'
(ROOT/'config/tinystories_active.json').write_text(json.dumps(manifest,indent=2))
print(json.dumps(manifest,indent=2))
