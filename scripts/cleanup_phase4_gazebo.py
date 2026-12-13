"""Reap only exact project world servers, after PX4 is absent. Never global pkill."""
import json,os,re,signal,time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def matches(pid):
    try:
        text=Path(f'/proc/{pid}/cmdline').read_bytes().replace(b'\0',b' ').decode().strip()
        return bool(re.fullmatch('gz sim -r -s '+re.escape(str(ROOT))+'/worlds/(easy|medium|hard)\.sdf',text))
    except (OSError,UnicodeError):return False
def cleanup():
    expected=(Path.home()/'MazeDroneAI/PX4-Autopilot/build/px4_sitl_default/bin/px4').resolve()
    for proc in Path('/proc').iterdir():
        if not proc.name.isdigit():continue
        try:
            if (proc/'exe').resolve(strict=True)==expected:return dict(reaped=[],refused='Project PX4 still running')
        except (OSError,RuntimeError):pass
    pids=[int(p.name) for p in Path('/proc').iterdir() if p.name.isdigit() and matches(p.name)]
    for sig in (signal.SIGINT,signal.SIGTERM,signal.SIGKILL):
        for pid in pids:
            if matches(pid):
                try:os.kill(pid,sig)
                except ProcessLookupError:pass
        for _ in range(20):
            if not any(matches(p) for p in pids):break
            time.sleep(.1)
    return dict(reaped=pids,remaining=[p for p in pids if matches(p)])
if __name__=='__main__':print(json.dumps(cleanup()))
