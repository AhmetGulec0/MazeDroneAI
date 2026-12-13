"""Copy completed relevant native PX4 ULogs; refuse while SITL logger is active."""
import hashlib,json,shutil,sys
from datetime import datetime,timezone
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from scripts.check_telemetry import require_sitl
ROOT=Path(__file__).resolve().parents[1]
def sha(p):
    h=hashlib.sha256()
    with p.open('rb') as stream:
        while chunk:=stream.read(1024*1024):h.update(chunk)
    return h.hexdigest()
def main():
    try:require_sitl()
    except RuntimeError:pass
    else:raise RuntimeError('Land and close project simulation before copying native logs')
    native=Path.home()/'MazeDroneAI/PX4-Autopilot/build/px4_sitl_default/rootfs/log'
    candidates=[]
    for p in native.rglob('*.ulg'):
        try:stamp=datetime.strptime(p.parent.name+' '+p.stem,'%Y-%m-%d %H_%M_%S').replace(tzinfo=timezone.utc)
        except ValueError:continue
        candidates.append((stamp,p))
    wanted=['20261210T170537799841_navigate']
    for p in (ROOT/'results/phase4/flights').glob('*/summary.json'):
        r=json.loads(p.read_text())
        if r['result']=='COMPLETED' or r.get('decision_count',0)>0 or (p.parent/'native-log-binding.json').exists():wanted.append(r['mission_id'])
    out=ROOT/'results/phase4/px4-logs';out.mkdir(exist_ok=True);index=[]
    for mission in wanted:
        stamp=datetime.strptime(mission[:15],'%Y%m%dT%H%M%S').replace(tzinfo=timezone.utc)
        binding=ROOT/'results/phase4/flights'/mission/'native-log-binding.json'
        if binding.exists():
            data=json.loads(binding.read_text());p=Path(data['ulog'])
            assert p.is_file() and native.resolve() in p.resolve().parents
            when=datetime.strptime(p.parent.name+' '+p.stem,'%Y-%m-%d %H_%M_%S').replace(tzinfo=timezone.utc)
            association='Exact project PX4 open ULog fd observed during mission; see native-log-binding.json'
        else:
            if not candidates:index.append(dict(mission=mission,error='No native log available'));continue
            when,p=min(candidates,key=lambda pair:abs((pair[0]-stamp).total_seconds()))
            if abs((when-stamp).total_seconds())>90:index.append(dict(mission=mission,error='No unambiguous nearby log; same-SITL reuse may share an older file'));continue
            association='nearest logger start within 90s; original timestamps preserved'
        delta=(when-stamp).total_seconds()
        target=out/(p.parent.name+'_'+p.name)
        if not target.exists():shutil.copy2(p,target)
        digest=sha(p)
        assert sha(target)==digest
        index.append(dict(mission=mission,source=str(p),copy=target.relative_to(ROOT).as_posix(),bytes=target.stat().st_size,
                          sha256=digest,logger_start_delta_s=delta,association=association))
    for audit in sorted((ROOT/'results/phase4/estimator').glob('*.json')):
        record=json.loads(audit.read_text());p=Path(record.get('file',''))
        if not p.is_file() or p.suffix!='.ulg' or native.resolve() not in p.resolve().parents:continue
        target=out/(p.parent.name+'_'+p.name)
        if not target.exists():shutil.copy2(p,target)
        digest=sha(p);assert sha(target)==digest
        index.append(dict(diagnostic=audit.relative_to(ROOT).as_posix(),source=str(p),copy=target.relative_to(ROOT).as_posix(),
                          bytes=target.stat().st_size,sha256=digest,association='Exact ULog path recorded by read-only estimator diagnostic'))
    (ROOT/'results/phase4/px4-log-index.json').write_text(json.dumps(index,indent=2));print(json.dumps(dict(associations=len(index),files=len(list(out.glob('*.ulg'))),bytes=sum(p.stat().st_size for p in out.glob('*.ulg')))))
if __name__=='__main__':main()
