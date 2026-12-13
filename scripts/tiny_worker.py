"""Persistent isolated inference worker. Stdout is JSON lines only."""
import json
import sys
import time
import resource
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from src.llm.tiny_engine import TinyEngine
engine=TinyEngine(sys.argv[1],threads=1)
print(json.dumps(dict(ready=True,checkpoint=str(engine.path),sha256=engine.digest,
                      parameters=sum(p.numel() for p in engine.model.parameters()),device='cpu',
                      process_peak_rss_mib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024,vram_bytes=0)),flush=True)
for line in sys.stdin:
    engine.last_generation=None
    try:
        request=json.loads(line)
        start=time.perf_counter()
        label=engine.generate(request['prompt'],request['allowed'])
        engine.last_generation['process_peak_rss_mib']=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024
        print(json.dumps(dict(label=label,latency_s=time.perf_counter()-start,generation=engine.last_generation)),flush=True)
    except Exception as exc:
        print(json.dumps(dict(error=str(exc),error_type=type(exc).__name__,generation=engine.last_generation)),flush=True)
