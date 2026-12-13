"""Cross-check raw mission records and a completed native ULog, without flight commands."""
import argparse,csv,hashlib,json,math
from pathlib import Path
from pyulog import ULog
ROOT=Path(__file__).resolve().parents[1]
parser=argparse.ArgumentParser();parser.add_argument('mission');parser.add_argument('--log',type=Path,required=True)
args=parser.parse_args();folder=ROOT/'results/phase4/flights'/args.mission
expected=Path.home()/'MazeDroneAI/PX4-Autopilot/build/px4_sitl_default/bin/px4'
for proc in Path('/proc').iterdir():
    if not proc.name.isdigit():continue
    try:
        if (proc/'exe').resolve(strict=True)!=expected.resolve():continue
        if any(fd.resolve()==args.log.resolve() for fd in (proc/'fd').iterdir()):
            raise RuntimeError('Close this SITL logger before auditing its final ULog')
    except (OSError,FileNotFoundError):continue
summary=json.loads((folder/'summary.json').read_text())
events=[json.loads(line) for line in (folder/'events.jsonl').read_text().splitlines()]
csv_rows=list(csv.DictReader((folder/'telemetry.csv').open()))
world=json.loads((ROOT/f'config/mazes/{summary["maze"]}.json').read_text())
goal=world['goal_world'];distance=lambda n,e:math.hypot(n-goal[1],e-goal[0])
goal_event=next((e for e in events if e['kind']=='state' and e.get('state')=='GOAL_REACHED'),None)
applied=[e for e in events if e['kind']=='applied']
goal_distance=distance(*applied[-1]['position']) if applied else None
native=ULog(str(args.log),['vehicle_status','vehicle_land_detected','vehicle_local_position'])
topics={d.name:d.data for d in native.data_list if d.multi_id==0}
status=topics.get('vehicle_status',{});land=topics.get('vehicle_land_detected',{});position=topics.get('vehicle_local_position',{})
arming=[int(v) for v in status.get('arming_state',[])]
landed=[bool(v) for v in land.get('landed',[])]
valid=[(float(n),float(e)) for n,e,ok in zip(position.get('x',[]),position.get('y',[]),position.get('xy_valid',[])) if ok and math.isfinite(n) and math.isfinite(e)]
result=dict(mission_id=args.mission,source='RAW_JSONL_CSV_AND_NATIVE_PX4_ULOG_READ_ONLY',runtime_signature=summary['runtime_signature'],
    checkpoint_sha256=summary.get('checkpoint_sha256'),result=summary['result'],goal_event=goal_event is not None,
    last_applied_goal_distance_m=goal_distance,goal_radius_m=world['goal_radius_m'],
    raw_llm_decisions=sum(e['kind']=='llm_raw' for e in events),summary_llm_decisions=summary['llm_decisions'],
    applied_commands=len(applied),csv_samples=len(csv_rows),csv_minimum_m=min(float(r['minimum_m']) for r in csv_rows if r['minimum_m']),
    measured_contact_topics=summary['contact_topics'],measured_collision_events=summary['collision_events'],native_mavsdk_disarm=summary['landed_disarmed'],
    ulog=str(args.log),ulog_sha256=hashlib.sha256(args.log.read_bytes()).hexdigest(),
    native_arming_states=sorted(set(arming)),native_last_arming_state=arming[-1] if arming else None,
    native_last_landed=landed[-1] if landed else None,native_closest_goal_m=min((distance(n,e) for n,e in valid),default=None),
    native_final_ne_m=list(valid[-1]) if valid else None,
    caveat='PX4 logger may stop at disarm; absent final status is not replaced by an assumed value.')
assert result['raw_llm_decisions']==summary['llm_decisions']
if summary['result']=='COMPLETED':assert goal_event and goal_distance<=world['goal_radius_m'] and summary['landed_disarmed'] is True
target=folder/('native-completion-'+result['ulog_sha256'][:12]+'.json')
if not target.exists():target.write_text(json.dumps(result,indent=2))
print(json.dumps(result,indent=2))
