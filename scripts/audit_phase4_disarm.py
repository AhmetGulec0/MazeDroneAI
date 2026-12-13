"""Read-only native disarm evidence. Can label an interrupted recorder honestly."""
import asyncio,json,re,sys
from datetime import datetime,timezone
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from scripts.check_telemetry import require_sitl
ROOT=Path(__file__).resolve().parents[1]
async def probe():
    require_sitl()
    from mavsdk.asyncio import Mavsdk,Configuration,ComponentType
    from mavsdk.asyncio.plugins.telemetry import TelemetryAsync
    sdk=Mavsdk(Configuration.create_with_component_type(ComponentType.GROUND_STATION))
    await sdk.add_any_connection('udpin://127.0.0.1:14540');system=await sdk.first_autopilot(15)
    if system is None:raise RuntimeError('No project SITL')
    telemetry=TelemetryAsync(system)
    async for armed in telemetry.subscribe_armed():return dict(armed=armed,landed_disarmed=not armed)
def main():
    mission=sys.argv[1]
    if not re.fullmatch(r'\d{8}T\d+_navigate',mission):raise ValueError('Expected known mission ID')
    folder=ROOT/'results/phase4/flights'/mission
    audit=dict(source='READ_ONLY_NATIVE_MAVSDK',timestamp=datetime.now(timezone.utc).isoformat(),flight_commands_sent=False,
               **asyncio.run(asyncio.wait_for(probe(),20)))
    (folder/'disarm-audit.json').write_text(json.dumps(audit,indent=2));print(json.dumps(audit),flush=True)
    if len(sys.argv)>2 and sys.argv[2]=='--recover-incomplete' and not (folder/'summary.json').exists():
        events=[json.loads(l) for l in (folder/'events.jsonl').read_text().splitlines()]
        model=next(e for e in events if e['kind']=='model');manifest=next(e for e in events if e['kind']=='runtime_manifest')
        raw=[e for e in events if e['kind']=='llm_raw'];created=events[0];lat=sorted(e['latency_s'] for e in raw)
        summary=dict(mission_id=mission,source='RECOVERED_INCOMPLETE_REAL_SITL',maze=created['maze'],mode='navigate',result='FAILED',
            duration_s=None,distance_m=None,minimum_obstacle_m=None,llm_decisions=len(raw),decision_count=len(raw),rejected_decisions=0,
            collision_events=None,contact_messages=None,contact_topics=None,landed_disarmed=audit['landed_disarmed'],
            error='Live rename PermissionError stopped CSV sampler; controlled stop and real native disarm audited; final collision/distance/duration not measured',
            model_mode='gemma',model=model['model'],checkpoint_sha256=model['digest'],checkpoint='Ollama',prompt_version=model['prompt_version'],
            runtime_signature=manifest['signature'],startup_version=manifest['startup_version'],sensor_policy=manifest['sensor_policy'],
            preflight_verified=any(e['kind']=='prearm_verified' for e in events),startup_verified=any(e['kind']=='safe_hover_verified' for e in events),
            llm_mean_s=sum(lat)/len(lat) if lat else None,llm_p95_s=lat[-1] if lat else None,
            record_recovery='Raw events preserved; unavailable final metrics explicitly null; disarm-audit.json is later direct telemetry')
        (folder/'summary.json').write_text(json.dumps(summary,indent=2))
if __name__=='__main__':main()
