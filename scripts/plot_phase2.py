"""Offline scientific figures. Maps are for human review, never for the provider."""
import json
import csv
import xml.etree.ElementTree as ET
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, Circle

ROOT=Path(__file__).resolve().parents[1]
out=ROOT/'results/phase2/figures'
out.mkdir(exist_ok=True)

def draw(name):
    config=json.loads((ROOT/f'config/mazes/{name}.json').read_text())
    fig,ax=plt.subplots(figsize=(9,7))
    ax.set_facecolor('#e2e4e7')
    for model in ET.parse(ROOT/f'worlds/{name}.sdf').getroot().findall('world/model'):
        if model.get('name','').startswith('wall_'):
            x,y,*_=map(float,model.findtext('pose').split())
            sx,sy,_=map(float,model.find('link/collision/geometry/box/size').text.split())
            ax.add_patch(Rectangle((x-sx/2,y-sy/2),sx,sy,color='#1b2638'))
    start,goal=config['start_world'],config['goal_world']
    ax.add_patch(Circle(start,.65,color='#12b45a',label='Baslangic'))
    ax.add_patch(Circle(goal,.7,color='#f4a32b',label='Hedef'))
    ax.autoscale_view()
    ax.set_aspect('equal')
    ax.set_xlabel('Dunya East / x (m)')
    ax.set_ylabel('Dunya North / y (m)')
    ax.set_title(f'{name.upper()} — SDF duvar geometrisi (Gazebo ekran goruntusu degildir)')
    ax.legend(loc='upper left')
    fig.tight_layout()
    fig.savefig(out/f'{name}_plan.png',dpi=140)
    return fig,ax

for name in ('easy','medium','hard'):
    fig,ax=draw(name)
    plt.close(fig)

completed=[]
for p in sorted((ROOT/'results/phase2').glob('*/summary.json')):
    s=json.loads(p.read_text())
    if s['mode']=='navigate' and s['result']=='COMPLETED':
        completed.append(p)
if completed:
    path=completed[-1]
    rows=list(csv.DictReader(path.with_name('telemetry.csv').open()))
    rows=[r for r in rows if r['state'] in ('OBSERVING','THINKING','EXECUTING','GOAL_REACHED')]
    fig,ax=draw('easy')
    ax.plot([float(r['east']) for r in rows],[float(r['north']) for r in rows],color='#277ad7',linewidth=1.8,label='Gercek MAVSDK izi')
    ax.set_title('Easy Maze — gercek SITL telemetri izi\n'+path.parent.name)
    ax.legend()
    fig.tight_layout()
    fig.savefig(out/'latest_successful_trajectory.png',dpi=140)
    plt.close(fig)
print(out)
