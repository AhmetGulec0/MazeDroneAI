"""Read-only presentation data. Full world geometry stays in this module/UI."""
import csv
import hashlib
import json
import math
import statistics
import xml.etree.ElementTree as ET
from collections import defaultdict
from datetime import datetime,timezone
from pathlib import Path
from zoneinfo import ZoneInfo
from src.mazes import MAZE_NAMES
ROOT=Path(__file__).resolve().parents[1]

def read(path,default=None):
    try:return json.loads(Path(path).read_text(encoding='utf-8-sig'))
    except (OSError,ValueError):return default

def geometry(maze):
    if maze not in MAZE_NAMES:raise ValueError('Unknown maze')
    config=read(ROOT/f'config/mazes/{maze}.json')
    walls=[]
    for model in ET.parse(ROOT/f'worlds/{maze}.sdf').findall('.//world/model'):
        if not model.get('name','').startswith('wall_'):continue
        pose=list(map(float,(model.findtext('pose') or '0 0 0 0 0 0').split()))
        size=model.findtext('.//geometry/box/size')
        if size:
            sx,sy,_=map(float,size.split());walls.append(dict(x=pose[0],y=pose[1],width=sx,height=sy,yaw=pose[5]))
    cells=config['cells'];step=config['cell_m']
    return dict(source='VISUALIZATION_ONLY_NOT_NAVIGATION',maze=maze,walls=walls,start=config['start_world'],goal=config['goal_world'],
                goal_radius=config['goal_radius_m'],bounds=[min(x for x,y in cells)*step-3,min(y for x,y in cells)*step-3,
                max(x for x,y in cells)*step+3,max(y for x,y in cells)*step+3])

def experiments():
    rows=[]
    for phase in ('phase3','phase4'):
        for path in (ROOT/f'results/{phase}/flights').glob('*/summary.json'):
            row=read(path)
            if not row:continue
            signature=row.get('runtime_signature')
            row={**row,'phase':phase,'source_id':signature or 'unrecorded:'+row['mission_id'],
                 'startup_version':row.get('startup_version','legacy-heading-only-v1'),
                 'checkpoint_sha256':row.get('checkpoint_sha256'),'path':path.parent.relative_to(ROOT).as_posix()}
            try:
                stamp=datetime.strptime(row['mission_id'][:15],'%Y%m%dT%H%M%S').replace(tzinfo=timezone.utc)
                row['date_local']=stamp.astimezone(ZoneInfo('Europe/Istanbul')).strftime('%Y-%m-%d')
                row['timestamp']=stamp.isoformat()
            except ValueError:row['date_local']='';row['timestamp']=''
            row['group_id']='|'.join(str(row.get(k) or 'UNKNOWN') for k in ('phase','source_id','startup_version','sensor_policy','checkpoint_sha256','prompt_version'))
            if row.get('control_config_signature'):row['group_id']+='|'+row['control_config_signature']
            rows.append(row)
    return sorted(rows,key=lambda r:r['mission_id'],reverse=True)

def locate(phase,mission_id):
    row=next((r for r in experiments() if r['phase']==phase and r['mission_id']==mission_id),None)
    if row is None:raise FileNotFoundError(mission_id)
    return ROOT/row['path']

def detail(phase,mission_id):
    folder=locate(phase,mission_id);summary=read(folder/'summary.json')
    events=[]
    for line in (folder/'events.jsonl').read_text(encoding='utf-8').splitlines():
        try:events.append(json.loads(line))
        except ValueError:continue
    telemetry=list(csv.DictReader((folder/'telemetry.csv').open(encoding='utf-8')))
    stride=max(1,len(telemetry)//1500)
    trajectory=[dict(north=float(r['north']),east=float(r['east']),altitude=float(r['altitude']),yaw=float(r['yaw']),state=r['state']) for r in telemetry[::stride]]
    return dict(source='RECORDED_EXPERIMENT_NOT_LIVE',summary=summary,trajectory=trajectory,memory=read(folder/'memory.json',{}),
                decisions=[e for e in events if e['kind'] in ('llm_raw','baseline_raw','validated','applied','rejected','error')][-120:],
                events=[e for e in events if e['kind'] in ('error','state','preflight_gate','prearm_verified','safe_hover_verified')][-60:])

def comparison():
    groups=defaultdict(list)
    for r in experiments():
        if r['mode']!='navigate':continue
        groups[(r['group_id'],r['model_mode'],r['maze'])].append(r)
    output=[]
    for (group,model,maze),items in groups.items():
        times=[]
        for row in items:
            for line in (ROOT/row['path']/'events.jsonl').read_text(encoding='utf-8').splitlines():
                try:e=json.loads(line)
                except ValueError:continue
                if e['kind'] in ('llm_raw','baseline_raw'):times.append(e['latency_s'])
        ordered=sorted(times)
        output.append(dict(group_id=group,comparison_source_id='|'.join(str(items[0].get(k) or 'UNKNOWN') for k in ('phase','source_id','startup_version','sensor_policy')),source_id=items[0]['source_id'],phase=items[0]['phase'],startup_version=items[0]['startup_version'],
            checkpoint_sha256=items[0].get('checkpoint_sha256'),model=model,maze=maze,n=len(items),
            timeout_s=items[0].get('control_configuration',{}).get('timeout'),control_config_signature=items[0].get('control_config_signature'),
            success=sum(r['result']=='COMPLETED' for r in items),mean_latency_s=statistics.mean(times) if times else None,
            p95_latency_s=ordered[math.ceil(.95*len(ordered))-1] if ordered else None,
            duration_s=statistics.mean(r['duration_s'] for r in items) if all(isinstance(r.get('duration_s'),(int,float)) for r in items) else None,
            distance_m=statistics.mean(r['distance_m'] for r in items) if all(isinstance(r.get('distance_m'),(int,float)) for r in items) else None,
            decisions=sum(r.get('decision_count',r.get('llm_decisions',0)) for r in items),
            collisions=sum(r['collision_events'] for r in items) if all(r.get('collision_events') is not None for r in items) else None,
            vetoes=sum(r.get('rejected_decisions',0)+r.get('safety_violations',0) for r in items)))
    inspection=read(ROOT/'results/phase3/checkpoint-inspection.json',{})
    model_files=read(ROOT/'results/phase3/resources-model-files.json',{}).get('models',[{}])[0]
    active=read(ROOT/'config/phase4/tinystories_active.json') or read(ROOT/'config/tinystories_active.json',{})
    metrics=training()['runs']
    current=next((m for m in metrics if m.get('checkpoint_sha256')==active.get('sha256') and m.get('test')), {})
    original=next((m for m in metrics if m.get('stage')=='baseline' and m.get('phase')=='phase3' and m.get('dataset_version')=='v2'), {})
    rollouts=sorted((ROOT/'results/phase3/synthetic-rollouts').glob('*/summary.csv'))
    roll=read(rollouts[-1].with_name('summary.json'),[]) if rollouts else []
    current_rollouts=sorted((ROOT/'results/phase4/synthetic-rollouts').glob('*/summary.csv'))
    matching=[p for p in current_rollouts if any(r.get('model')=='finetuned' and r.get('checkpoint_sha256')==active.get('sha256') for r in read(p.with_name('summary.json'),[]))]
    if matching:roll=read(matching[-1].with_name('summary.json'),[])
    elif active.get('dataset_version') not in (None,'v2'):roll=[]
    synthetic=[dict(model=m,success=sum(r['result']=='GOAL' for r in roll if r['model']==m),n=sum(r['model']==m for r in roll),
        checkpoint_sha256=next((r.get('checkpoint_sha256') for r in roll if r['model']==m),None)) for m in ('original','finetuned','classical')]
    return dict(source='RECORDED_DATA_GROUPS_NOT_MERGED',groups=output,synthetic_closed_loop=synthetic,
        models=[dict(id='gemma',name='Gemma 3 4B',parameters=3880101888,bytes=model_files.get('size')),
            dict(id='tinystories',name='Fine-tuned TinyStories 260K',parameters=inspection.get('parameters'),bytes=(ROOT/active['checkpoint']).stat().st_size if active else None,
                 accuracy=current.get('test',{}).get('accuracy'),macro_f1=current.get('test',{}).get('macro_f1'),dataset=current.get('dataset_version'),checkpoint_sha256=active.get('sha256')),
            dict(id='original',name='Orijinal TinyStories',parameters=inspection.get('parameters'),bytes=inspection.get('files',{}).get('stories260K.pt',{}).get('bytes'),
                 accuracy=original.get('test',{}).get('accuracy'),macro_f1=original.get('test',{}).get('macro_f1'),dataset=original.get('dataset_version')),
            dict(id='classical',name='Classical Baseline',parameters=None,bytes=None)])

def training():
    runs=[]
    for phase in ('phase3','phase4'):
        for path in sorted((ROOT/f'results/{phase}/training').glob('*/metrics.json')):
            m=read(path)
            if not m:continue
            history=path.with_name('history.csv')
            runs.append({**m,'phase':phase,'run_id':m.get('run_id',path.parent.name),
                         'history':list(csv.DictReader(history.open())) if history.exists() else []})
    return dict(source='RECORDED_TRAINING_NOT_FLIGHT',runs=runs,
                datasets={v:read(ROOT/f'data/{phase}/{v}/manifest.json',{}) for phase,v in [('phase3','v1'),('phase3','v2'),('phase4','v3'),('phase4','v4'),('phase4','v5')]},
                architecture=read(ROOT/'results/phase3/checkpoint-inspection.json',{}),
                dataset=read(ROOT/'data/phase3/v2/manifest.json',{}),
                active=read(ROOT/'config/phase4/tinystories_active.json') or read(ROOT/'config/tinystories_active.json',{}))
