"""Offline world generation. This module is never imported by the LLM provider."""
import json
import copy
import math
import random
import xml.etree.ElementTree as ET
from collections import deque
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CELL = 4.0
WALL = 0.25
HEIGHT = 4.0


def specifications():
    easy = {(0, 0), (1, 0), (2, 0), (2, 1), (2, 2), (3, 2), (4, 2), (0, 1), (0, 2)}
    def generated(w, h, seed, loops):
        rng = random.Random(seed)
        visited, edges, stack = {(0, 0)}, [], [(0, 0)]
        while stack:
            x, y = stack[-1]
            options = [(x+dx, y+dy) for dx, dy in ((1,0),(-1,0),(0,1),(0,-1))
                       if 0 <= x+dx < w and 0 <= y+dy < h and (x+dx,y+dy) not in visited]
            if not options:
                stack.pop()
                continue
            nxt = rng.choice(options)
            edges.append(((x, y), nxt))
            visited.add(nxt)
            stack.append(nxt)
        remaining = [((x,y),(x+dx,y+dy)) for x in range(w) for y in range(h)
                     for dx,dy in ((1,0),(0,1)) if x+dx < w and y+dy < h
                     and ((x,y),(x+dx,y+dy)) not in edges and ((x+dx,y+dy),(x,y)) not in edges]
        rng.shuffle(remaining)
        edges += remaining[:loops]
        cells = {(2*x, 2*y) for x,y in visited}
        cells.update((a[0]+b[0], a[1]+b[1]) for a,b in edges)
        return cells
    medium = generated(4,3,2402,3) | {(-1,0),(-2,0),(6,-1),(6,-2)}
    hard = generated(6,5,2403,10) | {(-1,0),(-2,0),(-1,4),(-2,4)}
    return [('easy', easy, (4,2), None), ('medium',medium,(6,4),2402), ('hard',hard,(10,8),2403)]


def reachable(cells, start, goal):
    """Independent BFS acceptance check, never used for flight decisions."""
    cells = set(map(tuple, cells))
    seen, queue = {tuple(start)}, deque([tuple(start)])
    while queue:
        p = queue.popleft()
        for dx,dy in ((1,0),(-1,0),(0,1),(0,-1)):
            q = (p[0]+dx, p[1]+dy)
            if q in cells and q not in seen:
                seen.add(q)
                queue.append(q)
    return tuple(goal) in seen, len(seen)


def box(world, name, pose, size, color, collision=True):
    model = ET.SubElement(world, 'model', name=name)
    ET.SubElement(model, 'static').text = 'true'
    ET.SubElement(model, 'pose').text = ' '.join(map(str, pose))
    link = ET.SubElement(model, 'link', name='link')
    for tag in (('collision', 'visual') if collision else ('visual',)):
        part = ET.SubElement(link, tag, name=tag)
        ET.SubElement(ET.SubElement(ET.SubElement(part, 'geometry'), 'box'), 'size').text = ' '.join(map(str, size))
        if tag == 'visual':
            material = ET.SubElement(part, 'material')
            ET.SubElement(material, 'ambient').text = color
            ET.SubElement(material, 'diffuse').text = color
    if name.startswith('wall_'):
        sensor = ET.SubElement(link, 'sensor', name='contact', type='contact')
        ET.SubElement(sensor, 'always_on').text = 'true'
        ET.SubElement(sensor, 'update_rate').text = '20'
        ET.SubElement(sensor, 'topic').text = '/maze/wall_contacts'
        ET.SubElement(ET.SubElement(sensor, 'contact'), 'collision').text = 'collision'


def generate():
    (ROOT / 'config/mazes').mkdir(exist_ok=True)
    for name,cells,goal,seed in specifications():
        xs,ys=zip(*cells)
        cx,cy=(min(xs)+max(xs))*CELL/2,(min(ys)+max(ys))*CELL/2
        span=max(max(xs)-min(xs)+1,max(ys)-min(ys)+1)*CELL
        cameras=dict(perspective=[cx+.8*span,cy-.9*span,1.2*span,0,
                                  math.atan2(1.2,math.hypot(.8,.9)),math.atan2(.9,-.8)],
                     top=[cx,cy,1.4*span,0,math.pi/2,0])
        sdf = ET.Element('sdf', version='1.9')
        world = ET.SubElement(sdf, 'world', name=name)
        ET.SubElement(world, 'gravity').text = '0 0 -9.80665'
        ET.SubElement(world, 'magnetic_field').text = '6e-06 2.3e-05 -4.2e-05'
        ET.SubElement(world, 'atmosphere', type='adiabatic')
        spherical = ET.SubElement(world, 'spherical_coordinates')
        for tag,value in [('surface_model','EARTH_WGS84'),('world_frame_orientation','ENU'),
                          ('latitude_deg','47.397971057728974'),('longitude_deg','8.546163739800146'),('elevation','0')]:
            ET.SubElement(spherical,tag).text = value
        physics = ET.SubElement(world, 'physics', name='physics', type='ignored')
        ET.SubElement(physics, 'max_step_size').text = '0.004'
        ET.SubElement(physics, 'real_time_factor').text = '1'
        for filename, plugin in [('physics','Physics'), ('user-commands','UserCommands'),
                                  ('scene-broadcaster','SceneBroadcaster'), ('sensors','Sensors'),
                                  ('imu','Imu'), ('air-pressure','AirPressure'), ('navsat','NavSat'), ('contact','Contact'),
                                  ('magnetometer','Magnetometer')]:
            p = ET.SubElement(world, 'plugin', filename=f'gz-sim-{filename}-system', name=f'gz::sim::systems::{plugin}')
            if plugin == 'Sensors':
                ET.SubElement(p, 'render_engine').text = 'ogre2'
        scene = ET.SubElement(world, 'scene')
        ET.SubElement(scene, 'ambient').text = '0.55 0.55 0.55 1'
        ET.SubElement(scene, 'background').text = '0.85 0.88 0.92 1'
        light = ET.SubElement(world, 'light', name='sun', type='directional')
        ET.SubElement(light, 'cast_shadows').text = 'true'
        ET.SubElement(light, 'direction').text = '-0.3 0.2 -1'
        ET.SubElement(light, 'diffuse').text = '0.9 0.9 0.9 1'
        box(world, 'floor', (20,16,-0.1,0,0,0), (100,100,0.2), '0.72 0.74 0.76 1')
        walls = set()
        for x,y in cells:
            for dx,dy in ((1,0),(-1,0),(0,1),(0,-1)):
                if (x+dx,y+dy) not in cells:
                    walls.add((2*x+dx,2*y+dy, bool(dx)))
        for i,(x,y,vertical) in enumerate(sorted(walls)):
            size = (WALL,CELL+WALL,HEIGHT) if vertical else (CELL+WALL,WALL,HEIGHT)
            box(world, f'wall_{i}', (x*CELL/2,y*CELL/2,HEIGHT/2,0,0,0), size, '0.10 0.14 0.20 1')
        for label,cell,color in [('start',(0,0),'0.1 0.8 0.3 1'),('goal',goal,'1 0.6 0.05 1')]:
            box(world, label, (cell[0]*CELL,cell[1]*CELL,0.008,0,0,0), (2.5,2.5,0.01), color, False)
        gui = ET.SubElement(world,'gui', fullscreen='false')
        view = ET.SubElement(gui,'plugin', filename='MinimalScene', name='3D View')
        ET.SubElement(view,'engine').text = 'ogre2'
        ET.SubElement(view,'scene').text = 'scene'
        ET.SubElement(view,'camera_pose').text = '22 -22 30 0 0.75 2.25'
        ET.SubElement(view,'camera_clip').text = '0.1 200'
        # MinimalScene alone cannot consume a Gazebo server scene and stays black.
        # Retain the installed Harmonic scene manager and camera/control bindings.
        gui.remove(view)
        template=(ROOT/'assets/gz_harmonic_gui.config').read_text().replace('<?xml version="1.0"?>','')
        default_gui=ET.fromstring('<gui>'+template+'</gui>')
        for plugin in default_gui.findall('plugin'):
            if plugin.get('filename') in ('MinimalScene','GzSceneManager','InteractiveViewControl','CameraTracking','WorldControl','WorldStats'):
                p=copy.deepcopy(plugin)
                if p.get('filename')=='MinimalScene':
                    p.find('camera_pose').text=' '.join(map(str,cameras['perspective']))
                if p.get('filename')=='WorldControl':
                    p.find('start_paused').text='false'
                gui.append(p)
        # Retain the verified PX4 world physics, atmosphere, ground and sensor plugins.
        # Only project geometry, lighting and GUI are added; no pinned PX4 source edits.
        base = ET.parse(ROOT/'assets/px4_default_world.sdf').getroot()
        baseworld = base.find('world')
        baseworld.set('name',name)
        for element in list(world):
            if element.tag=='model' and element.get('name')!='floor' or element.tag=='gui':
                baseworld.append(copy.deepcopy(element))
        plugins = ET.parse(ROOT/'assets/px4_server.config').getroot().find('plugins')
        for plugin in plugins:
            p=copy.deepcopy(plugin)
            p.attrib.pop('entity_name',None); p.attrib.pop('entity_type',None)
            baseworld.append(p)
        sdf=base
        ET.indent(sdf)
        ET.ElementTree(sdf).write(ROOT / f'worlds/{name}.sdf', encoding='utf-8', xml_declaration=True)
        config = dict(name=name, seed=seed, cell_m=CELL, wall_m=WALL, wall_height_m=HEIGHT,
                      flight_altitude_m=1.5, max_altitude_m=2.2, start_world=[0,0],
                      goal_world=[goal[0]*CELL,goal[1]*CELL], goal_radius_m=0.7,
                      cells=sorted(cells), start_cell=[0,0], goal_cell=goal,
                      cameras=cameras)
        (ROOT / f'config/mazes/{name}.json').write_text(json.dumps(config,indent=2)+'\n')


if __name__ == '__main__':
    generate()
