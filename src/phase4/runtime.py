"""Durable bounded live telemetry and immutable navigation source manifests."""
import hashlib
import json
import math
import os
import time
import zipfile
from collections import deque
from pathlib import Path
from src.telemetry.recorder import Recorder
ROOT=Path(__file__).resolve().parents[2]

def clean(value):
    if isinstance(value,float) and not math.isfinite(value):return None
    if isinstance(value,dict):return {k:clean(v) for k,v in value.items()}
    if isinstance(value,(list,tuple,deque)):return [clean(v) for v in value]
    return value

def atomic_json(path,value,defer_permission=False):
    path=Path(path);path.parent.mkdir(parents=True,exist_ok=True)
    temporary=path.with_suffix('.tmp')
    temporary.write_text(json.dumps(clean(value),ensure_ascii=False,allow_nan=False),encoding='utf-8')
    try:os.replace(temporary,path)
    except PermissionError:
        if defer_permission:return False
        raise
    return True

def source_snapshot():
    files=list((ROOT/'src').rglob('*.py'))+[ROOT/'scripts'/s for s in ('run_phase4.py','demo_phase4.sh','start_phase4_simulation.py','cleanup_phase4_gazebo.py','wait_phase4_sitl.py')]
    files+=list((ROOT/'config/mazes').glob('*.json'))+list((ROOT/'worlds').glob('*.sdf'))
    contents={p.relative_to(ROOT).as_posix():p.read_bytes() for p in files if p.exists()}
    hashes={name:hashlib.sha256(b).hexdigest() for name,b in sorted(contents.items())}
    signature=hashlib.sha256(json.dumps(hashes,sort_keys=True).encode()).hexdigest()
    folder=ROOT/'results/phase4/frozen'/signature;folder.mkdir(parents=True,exist_ok=True)
    if not (folder/'source.zip').exists():
        with zipfile.ZipFile(folder/'source.zip','x',zipfile.ZIP_DEFLATED) as z:
            for name,b in contents.items():z.writestr(name,b)
        atomic_json(folder/'manifest.json',dict(signature=signature,files=hashes))
    return signature

class LiveRecorder(Recorder):
    def __init__(self,maze,mode,model,*,output=None,live_path=None,live_source='LIVE_PX4_GAZEBO',source='REAL_SITL'):
        self.decisions=deque(maxlen=24);self.notices=deque(maxlen=12);self.mission=None
        super().__init__(output or ROOT/'results/phase4/flights',maze,mode,source=source)
        self.live_path=live_path or ROOT/'logs/phase4-live.json';self.live_source=live_source
        self.decision_source=model;self.model_mode=model;self.sequence=0;self.last_live=0
    def event(self,kind,**data):
        super().event(kind,**data)
        if kind in ('llm_raw','baseline_raw'):
            generated=data.get('generated') or {}
            raw=generated.get('raw_text') or data['raw']
            self.decisions.append(dict(id=len(self.latencies),kind='CLASSICAL' if kind=='baseline_raw' else 'LLM',
                model=getattr(getattr(self,'mission',None),'provider',None).model if self.mission else self.model_mode,
                input=data.get('prompt'),raw=raw,normalized=data['raw'],latency_s=data['latency_s'],
                selected=None,applied=None,safety='BEKLENİYOR',model_explanation=None,
                system_explanation='TinyStories etiketi sabit komut adına çevrildi.' if self.model_mode=='tinystories' else None))
            if self.model_mode=='gemma':
                try:self.decisions[-1]['model_explanation']=json.loads(raw).get('reason')
                except (ValueError,TypeError):pass
        elif self.decisions and kind=='validated':self.decisions[-1].update(selected=data['decision']['action'],safety='ONAY')
        elif self.decisions and kind=='applied':self.decisions[-1]['applied']=data['action']
        elif self.decisions and kind=='rejected':self.decisions[-1].update(safety='VETO',system_explanation=data['error'])
        if kind in ('preflight_gate','error','state','prearm_verified','safe_hover_verified','rejected','controlled_hold_started','controlled_hold_complete','controlled_hold_error'):
            self.notices.append(dict(kind=kind,at=time.time(),**data))
    def sample(self,flight,sensors,state):
        super().sample(flight,sensors,state)
        if time.monotonic()-self.last_live<.2:return
        self.last_live=time.monotonic();self.sequence+=1;scan=sensors.scan
        fresh=scan is not None and scan.fresh(sensors.sim_now)
        valid=flight.updated>0 and time.monotonic()-flight.updated<1
        packet=dict(source=self.live_source,written_at=time.time(),sequence=self.sequence,mission_id=self.id,
                    model=self.model_mode,maze=self.maze,state=state,elapsed_s=time.monotonic()-self.start,
                    position=dict(north=flight.north,east=flight.east,altitude=flight.altitude,yaw=flight.yaw) if valid else None,
                    telemetry_fresh=valid,lidar_fresh=fresh,armed=flight.armed if flight.armed_updated else None,
                    speed_m_s=flight.speed if valid else None,distance_m=self.distance,
                    collision_events=sensors.collision_events if sensors.contact_topics else None,
                    minimum_m=scan.minimum() if fresh else None,safety_vetoes=self.rejected+(self.mission.safety_violations if self.mission else 0),
                    decisions=list(self.decisions),notices=list(self.notices),
                    preflight_verified=flight.preflight_verified,startup_verified=flight.startup_verified)
        if scan:
            packet['lidar']=dict(ranges=scan.ranges,kinds=[scan.ray_kind(v) for v in scan.ranges],
                                angle_min=scan.angle_min,angle_step=scan.angle_step,range_max=scan.range_max,
                                sim_time=scan.sim_time,evidence=scan.all_evidence())
        if self.mission:packet['memory']=self.mission.memory.export()
        if not atomic_json(self.live_path,packet,defer_permission=True):
            if not hasattr(self,'last_deferred') or time.monotonic()-self.last_deferred>10:
                self.last_deferred=time.monotonic();self.event('live_write_deferred',reason='Windows reader held destination; next sample retries; raw CSV remains active')
