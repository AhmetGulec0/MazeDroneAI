"""No flight commands. Authorize project simulation close only after real disarm."""
import asyncio,json,sys
from datetime import datetime,timezone
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from scripts.check_telemetry import require_sitl
from scripts.audit_phase4_disarm import probe
ROOT=Path(__file__).resolve().parents[1]
def main():
    result=dict(timestamp=datetime.now(timezone.utc).isoformat(),flight_commands_sent=False)
    try:require_sitl()
    except RuntimeError:result.update(source='NO_PROJECT_PX4_PROCESS',armed=None,safe_to_close=True)
    else:
        try:result.update(source='NATIVE_MAVSDK_DISARM',**asyncio.run(asyncio.wait_for(probe(),20)));result['safe_to_close']=result['armed'] is False
        except Exception as exc:result.update(source='UNVERIFIED',safe_to_close=False,error=str(exc))
    folder=ROOT/'results/phase4/shutdown-audits';folder.mkdir(parents=True,exist_ok=True)
    (folder/(datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%f')+'.json')).write_text(json.dumps(result,indent=2))
    print(json.dumps(result),flush=True);return 0 if result['safe_to_close'] else 1
if __name__=='__main__':raise SystemExit(main())
