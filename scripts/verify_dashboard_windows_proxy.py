"""Real Windows-to-WSL HTTP/SSE/download verification; never starts a flight."""
import hashlib,json,time,urllib.request,urllib.error
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
BASE='http://127.0.0.1:8765/api/'
headers={'Content-Type':'application/json','X-MazeDrone-Local':'1','Origin':'http://127.0.0.1:8765'}
results=[]
def request(path,body=None,origin=None):
    h={**headers}
    if origin:h['Origin']=origin
    req=urllib.request.Request(BASE+path,data=json.dumps(body).encode() if body is not None else None,headers=h)
    try:
        with urllib.request.urlopen(req,timeout=30) as response:return response.status,response.read()
    except urllib.error.HTTPError as exc:return exc.code,exc.read()
status,raw=request('health');assert status==200 and json.loads(raw)['app']=='MazeDrone AI'
results.append(dict(check='real-proxy-health',status=status))
for origin,expected in [('https://example.invalid',403),('http://127.0.0.1:8765',200)]:
    status,_=request('selection',dict(maze='easy',model='tinystories'),origin)
    assert status==expected;results.append(dict(check='origin-enforced-through-byte-proxy',origin=origin,status=status))
status,_=request('selection',dict(maze='easy',model='tinystories',geometry=[]));assert status==422
results.append(dict(check='geometry-injection-rejected',status=status))
mission='20261210T224945993250_navigate'
for ext,name in [('csv','telemetry.csv'),('jsonl','events.jsonl')]:
    status,raw=request(f'export/phase4/{mission}/{ext}');assert status==200
    original=(ROOT/'results/phase4/flights'/mission/name).read_bytes();assert raw==original
    results.append(dict(check='binary-identical-real-download',format=ext,bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest()))
with urllib.request.urlopen(BASE+'events',timeout=10) as response:
    frames=[];received=[]
    while len(frames)<2:
        line=response.readline()
        if line.startswith(b'data: '):frames.append(json.loads(line[6:]));received.append(time.monotonic())
assert frames[1]['server_time']>frames[0]['server_time']
assert frames[1]['simulation_running'] is False and frames[1]['connections']['px4'] is False
results.append(dict(check='two-real-streamed-sse-frames',interval_s=received[1]-received[0],simulation_running=False,px4=False))
(ROOT/'results/phase4/windows-proxy-verification.json').write_text(json.dumps(results,indent=2))
print(json.dumps(results,indent=2))
