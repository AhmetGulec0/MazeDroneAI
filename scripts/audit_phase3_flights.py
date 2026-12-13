"""Audit actual recorded sensor/control coordinates, not planned routes."""
import csv
import json
import math
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
BASE=ROOT/'results/phase3'

def angle(value):return (value+180)%360-180
def main():
    motions=[];audits=[]
    for folder in sorted((BASE/'flights').iterdir()):
        if not (folder/'summary.json').exists():continue
        summary=json.loads((folder/'summary.json').read_text())
        events=[json.loads(x) for x in (folder/'events.jsonl').read_text().splitlines()]
        observation=None;local=[]
        translation_errors=0;token_errors=0
        paths=json.loads((BASE/'tokenization-stats.json').read_text())['action_token_ids_with_eos']
        for event in events:
            if event['kind'] in ('llm_raw','baseline_raw'):
                observation=event['observation']
                generated=event.get('generated') or {}
                normalized=json.loads(event['raw'])['action']
                if 'relative exit label' in generated.get('decoding',''):
                    value=json.loads(generated['raw_text'])
                    mapping=dict(FRONT='MOVE_FORWARD',LEFT='TURN_LEFT',RIGHT='TURN_RIGHT',BACK='TURN_AROUND',STAY='HOVER')
                    translation_errors+=mapping.get(value.get('direction'))!=normalized
                if 'token_ids' in generated:
                    token_errors+=generated['token_ids']!=paths.get(generated['raw_text'])
            if event['kind']=='applied' and observation:
                start=observation['local_position'];end=event['position'];action=event['action']
                heading=observation['heading_deg'];delta=angle(event['yaw']-heading)
                expected=dict(TURN_LEFT=-90,TURN_RIGHT=90,TURN_AROUND=180).get(action,0)
                motion=dict(mission_id=folder.name,maze=summary['maze'],model=summary['model_mode'],action=action,
                            start_north=start[0],start_east=start[1],end_north=end[0],end_east=end[1],
                            yaw_delta_deg=delta,yaw_delta_error_deg=abs(angle(delta-expected)),
                            translation_m=math.dist(start,end),allowed_by_observed_safety=action in observation['allowed_actions'],
                            forward_sector_m=observation['sectors']['front_m'])
                motions.append(motion);local.append(motion)
        data=list(csv.DictReader((folder/'telemetry.csv').open()))
        wall_span=float(data[-1]['time'])-float(data[0]['time']) if len(data)>1 else 0
        sim_span=float(data[-1]['sim_time'])-float(data[0]['sim_time']) if len(data)>1 else 0
        audits.append(dict(mission_id=folder.name,source='REAL_SITL_TELEMETRY_AUDIT',model=summary['model_mode'],maze=summary['maze'],
                           telemetry_wall_span_s=wall_span,telemetry_sim_span_s=sim_span,
                           observed_sim_to_wall_ratio=sim_span/wall_span if wall_span>0 else None,
                           max_altitude_m=max([float(r['altitude']) for r in data] or [0]),
                           max_horizontal_speed_m_s=max([float(r['speed_m_s']) for r in data if r['speed_m_s']] or [0]),
                           max_completed_turn_delta_error_deg=max([r['yaw_delta_error_deg'] for r in local if r['action'].startswith('TURN')] or [0]),
                           max_completed_step_error_m=max([abs(r['translation_m']-4) for r in local if r['action']=='MOVE_FORWARD'] or [0]),
                           applied_unallowed_actions=sum(not r['allowed_by_observed_safety'] for r in local),
                           actual_model_direction_translation_errors=translation_errors,
                           original_tokenizer_action_path_errors=token_errors,
                           min_setpoints_during_gemma_call=min([e['setpoints_during_llm'] for e in events if e['kind']=='llm_raw'] or [0]),
                           final_result=summary['result']))
    (BASE/'coordinate-control-audit.json').write_text(json.dumps(audits,indent=2))
    if motions:
        with (BASE/'applied-motion-audit.csv').open('w',newline='') as file:
            writer=csv.DictWriter(file,fieldnames=list(motions[0]));writer.writeheader();writer.writerows(motions)
    print(json.dumps(dict(missions=len(audits),motions=len(motions),unallowed=sum(r['applied_unallowed_actions'] for r in audits))))

if __name__=='__main__':main()
