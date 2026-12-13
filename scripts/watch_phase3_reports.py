"""Keep durable reports current while the finite local flight suite runs."""
import fcntl
import json
import time
from datetime import datetime,timezone
from pathlib import Path
from report_phase3 import main as report
from audit_phase3_flights import main as audit
ROOT=Path(__file__).resolve().parents[1]

def active():
    for path in Path('/proc').glob('[0-9]*/cmdline'):
        try:args=path.read_bytes().split(b'\0')
        except (FileNotFoundError,PermissionError):continue
        if any(arg.endswith((b'/run_mission.py',b'/run_phase3_experiments.py')) for arg in args):return True
    return False

def main():
    lock=(ROOT/'logs/phase3-report.lock').open('a');fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
    last=None;idle=0;start=time.monotonic()
    stamp=datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S')
    with (ROOT/f'results/phase3/report-updates-{stamp}.jsonl').open('x') as log:
        while time.monotonic()-start<3600:
            paths=list((ROOT/'results/phase3/flights').glob('*/summary.json'))
            state=tuple(sorted((str(p),p.stat().st_mtime_ns) for p in paths))
            if state!=last:
                audit();report();last=state
                log.write(json.dumps(dict(timestamp=datetime.now(timezone.utc).isoformat(),completed_flights=len(paths)))+'\n');log.flush()
            idle=0 if active() else idle+1
            if idle>=2:break
            time.sleep(10)
    print('Durable Phase 3 reports refreshed; watcher finished.',flush=True)

if __name__=='__main__':main()
