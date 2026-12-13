"""Read-only HTTP timings and SSE freshness from the running local application."""
import json,time,urllib.request
from datetime import datetime,timezone
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
measurements=[]
for endpoint in ('state','history','comparison','training','system'):
    start=time.monotonic()
    with urllib.request.urlopen('http://127.0.0.1:8765/api/'+endpoint,timeout=60) as response:
        body=response.read();status=response.status
    measurements.append(dict(endpoint=endpoint,status=status,seconds=time.monotonic()-start,bytes=len(body)))
start=time.monotonic()
with urllib.request.urlopen('http://127.0.0.1:8765/api/events',timeout=10) as response:
    first=response.readline().decode('utf-8')
packet=json.loads(first.removeprefix('data: '))
measurements.append(dict(endpoint='events-first-frame',status=200,seconds=time.monotonic()-start,
    mission_id=packet.get('live',{}).get('mission_id'),sequence=packet.get('live',{}).get('sequence'),
    age_s=time.time()-packet.get('live',{}).get('written_at',time.time()),connections=packet['connections']))
stamp=datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%f')
folder=ROOT/'results/phase4/http-measurements';folder.mkdir(exist_ok=True)
(folder/(stamp+'.json')).write_text(json.dumps(measurements,indent=2),encoding='utf-8')
print(json.dumps(measurements,indent=2))
