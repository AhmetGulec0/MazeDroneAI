"""OFFLINE world/sensor feasibility diagnosis, strictly excluded from runtime routing."""
import json
import math
from collections import deque
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]

def main():
    results=[]
    for maze in ('easy','medium','hard'):
        config=json.loads((ROOT/f'config/mazes/{maze}.json').read_text())
        cells=set(map(tuple,config['cells']));start=(0,0);goal=tuple(config['goal_cell'])
        seen={start};queue=deque([start]);censored=[]
        while queue:
            cell=queue.popleft()
            for dx,dy in ((0,1),(1,0),(0,-1),(-1,0)):
                neighbor=(cell[0]+dx,cell[1]+dy)
                if neighbor not in cells:continue
                count=0;position=cell
                while (position[0]+dx,position[1]+dy) in cells:
                    position=(position[0]+dx,position[1]+dy);count+=1
                distance=4*count+2-config['wall_m']/2-.12
                if distance>30:
                    censored.append(dict(cell=cell,direction=(dx,dy),center_ray_wall_m=distance,range_limit_m=30))
                    continue
                if neighbor not in seen:seen.add(neighbor);queue.append(neighbor)
        results.append(dict(source='OFFLINE_OPTIMISTIC_CELL_CENTER_SENSOR_REACHABILITY_NOT_FLIGHT_OR_ROUTE',maze=maze,
                            assumptions='Cardinal 4 m cell centers; central rays only. Other sector/swept constraints are optimistically ignored; this is an upper bound, not a flight planner.',
                            reachable_cells=len(seen),goal_in_optimistic_reachable_component=goal in seen,censored_exits=censored))
    evidence=[]
    for path in (ROOT/'results/phase3/flights').glob('*/events.jsonl'):
        for line in path.read_text().splitlines():
            e=json.loads(line)
            if e['kind'] not in ('llm_raw','baseline_raw'):continue
            summary=json.loads(path.with_name('summary.json').read_text()) if path.with_name('summary.json').exists() else {}
            if summary.get('maze')!='hard':continue
            obs=e['observation'];north,east=obs['local_position'];yaw=obs['heading_deg']
            root_north=math.hypot(north,east)<1 and abs((yaw+180)%360-180)<5
            junction_east=math.hypot(north-8,east-8)<1 and abs((yaw-90+180)%360-180)<5
            if root_north or junction_east:
                evidence.append(dict(mission=path.parent.name,timestamp=e['timestamp'],position=obs['local_position'],
                                     heading=yaw,front_m=obs['sectors']['front_m'],allowed=obs['allowed_actions']))
    output=dict(offline_analysis=results,real_observation_evidence=evidence,
                interpretation='Hard reachable upper bound excludes goal under unchanged 30 m range and strict UNKNOWN veto. This diagnostic never enters a provider or safety decision.')
    (ROOT/'results/phase3/sensor-limit-analysis.json').write_text(json.dumps(output,indent=2))
    print(json.dumps(results,indent=2));print('Real censored-view observations:',len(evidence))

if __name__=='__main__':main()
