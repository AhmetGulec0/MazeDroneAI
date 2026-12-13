"""Bind a live mission to the ULog actually opened by the exact project PX4 binary."""
import json,sys
from datetime import datetime,timezone
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
mission=sys.argv[1]
folder=ROOT/'results/phase4/flights'/mission
assert folder.is_dir() and folder.parent==ROOT/'results/phase4/flights'
expected=Path.home()/'MazeDroneAI/PX4-Autopilot/build/px4_sitl_default/bin/px4'
bindings=[]
for proc in Path('/proc').iterdir():
    if not proc.name.isdigit():continue
    try:
        if (proc/'exe').resolve(strict=True)!=expected.resolve():continue
        for fd in (proc/'fd').iterdir():
            try:target=fd.resolve(strict=True)
            except OSError:continue
            if target.suffix=='.ulg':bindings.append(dict(pid=int(proc.name),fd=fd.name,ulog=str(target)))
    except (OSError,RuntimeError):continue
assert len(bindings)==1,bindings
result=dict(source='EXACT_PROJECT_PX4_PROC_FD_READ_ONLY',mission_id=mission,at=datetime.now(timezone.utc).isoformat(),**bindings[0])
out=folder/'native-log-binding.json'
if not out.exists():out.write_text(json.dumps(result,indent=2))
else:assert json.loads(out.read_text())['ulog']==result['ulog']
print(json.dumps(result))
