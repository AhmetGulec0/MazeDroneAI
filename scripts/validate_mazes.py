"""Offline acceptance: SDF parser plus geometry-derived connectivity; no flight use."""
import json
import subprocess
import sys
import xml.etree.ElementTree as ET
from collections import deque
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]

def validate(name, native=True):
    config=json.loads((ROOT/f'config/mazes/{name}.json').read_text())
    path=ROOT/f'worlds/{name}.sdf'
    if native:
        p=subprocess.run(['gz','sdf','-k',str(path)],text=True,capture_output=True,timeout=30)
        if p.returncode:
            raise ValueError(p.stdout+p.stderr)
    world=ET.parse(path).getroot().find('world')
    gui_plugins={p.get('filename') for p in world.findall('gui/plugin')}
    assert {'MinimalScene','GzSceneManager','CameraTracking'} <= gui_plugins, 'Required Gazebo scene/camera GUI bindings missing'
    walls=[]
    for model in world.findall('model'):
        if not model.get('name').startswith('wall_'):
            continue
        x,y,z,*_=map(float,model.findtext('pose').split())
        collision=model.find('link/collision/geometry/box/size').text
        visual=model.find('link/visual/geometry/box/size').text
        assert collision==visual, 'Visual/collision geometry mismatch'
        sx,sy,sz=map(float,collision.split())
        assert sz>config['max_altitude_m']+.5
        walls.append((x-sx/2,y-sy/2,x+sx/2,y+sy/2))
    # Sample full swept inflated center line using physical wall boxes.
    def clear(a,b):
        for k in range(81):
            x=(a[0]+(b[0]-a[0])*k/80)*4
            y=(a[1]+(b[1]-a[1])*k/80)*4
            if any(x0-.7<x<x1+.7 and y0-.7<y<y1+.7 for x0,y0,x1,y1 in walls):
                return False
        return True
    cells=set(map(tuple,config['cells']))
    adjacency={a:[b for b in cells if abs(a[0]-b[0])+abs(a[1]-b[1])==1 and clear(a,b)] for a in cells}
    seen,queue={tuple(config['start_cell'])},deque([tuple(config['start_cell'])])
    while queue:
        for b in adjacency[queue.popleft()]:
            if b not in seen:
                seen.add(b); queue.append(b)
    edges=sum(map(len,adjacency.values()))//2
    result=dict(maze=name,sdf='PASS' if native else 'XML_ONLY',solvable=tuple(config['goal_cell']) in seen,
                cells=len(cells),reachable=len(seen),dead_ends=sum(len(v)==1 for v in adjacency.values()),
                junctions=sum(len(v)>=3 for v in adjacency.values()),cycles=edges-len(cells)+1,walls=len(walls))
    assert result['solvable'] and result['dead_ends']>0, str(result)
    return result

if __name__=='__main__':
    results=[validate(n) for n in ('easy','medium','hard')]
    (ROOT/'results/phase2').mkdir(exist_ok=True)
    (ROOT/'results/phase2/mazes-validation.json').write_text(json.dumps(results,indent=2))
    print(json.dumps(results,indent=2))
