"""Generate and verify the three V2 Gazebo worlds without launching SITL."""
from collections import defaultdict, deque
from copy import deepcopy
from itertools import groupby
import json
import math
from pathlib import Path
import random
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
LEVELS = {'easy_v2': (5, 19, 0), 'medium_v2': (7, 37, 4), 'hard_v2': (10, 83, 9)}
CELL, THICKNESS, HEIGHT = 4.0, 0.25, 4.0
START = (0, 0)


def neighbors(cells):
    for x, y in sorted(cells):
        for b in ((x + 1, y), (x, y + 1)):
            if b in cells:
                yield ((x, y), b)


def adjacency(cells, passages):
    graph = {cell: set() for cell in cells}
    for a, b in passages:
        graph[a].add(b)
        graph[b].add(a)
    return graph


def reachable(graph, blocked=None):
    parent = {START: None}
    queue = deque([START])
    while queue:
        a = queue.popleft()
        for b in sorted(graph[a]):
            if b not in parent and tuple(sorted((a, b))) != blocked:
                parent[b] = a
                queue.append(b)
    return parent


def route_edges(graph, goal):
    parent = reachable(graph)
    while parent[goal] is not None:
        previous = parent[goal]
        yield tuple(sorted((goal, previous)))
        goal = previous


def layout(cells, goal, seed, loops):
    rng = random.Random(seed)
    entrance = (START, (1, 0))
    candidates = [edge for edge in neighbors(cells) if START not in edge]
    rng.shuffle(candidates)
    components = {cell: {cell} for cell in cells}
    passages = set()
    for a, b in [entrance, *candidates]:
        if components[a] is not components[b]:
            merged = components[a] | components[b]
            for cell in merged:
                components[cell] = merged
            passages.add((a, b))
    closed = [edge for edge in candidates if edge not in passages]
    if loops:
        # First open an edge that makes at least one step of the original
        # start-to-goal route optional. Remaining openings add local cycles.
        graph = adjacency(cells, passages)
        main_route = list(route_edges(graph, goal))
        for a, b in closed:
            graph[a].add(b)
            graph[b].add(a)
            if any(goal in reachable(graph, edge) for edge in main_route):
                passages.add((a, b))
                closed.remove((a, b))
                break
            graph[a].remove(b)
            graph[b].remove(a)
        else:
            raise ValueError('No alternative route could be built')
        passages.update(closed[:loops - 1])
    return passages


def wall_slots(cells, passages):
    closed = set()
    for x, y in sorted(cells):
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            a, b = (x, y), (x + dx, y + dy)
            if tuple(sorted((a, b))) not in passages:
                closed.add((0, 2*x + dx, y) if dx else (1, 2*y + dy, x))
    return closed


def wall_runs(slots):
    for (axis, boundary), items in groupby(sorted(slots), key=lambda w: w[:2]):
        positions = [w[2] for w in items]
        for _, run in groupby(enumerate(positions), key=lambda e: e[1] - e[0]):
            along = [value for _, value in run]
            yield axis, boundary, along[0], along[-1]


def write_world(name, size, seed, loops):
    cells = {(x, y) for x in range(size) for y in range(size)}
    goal = (size - 1, size - 1)
    passages = layout(cells, goal, seed, loops)
    source = ET.parse(ROOT / 'worlds/easy.sdf')
    world = source.find('world')
    world.set('name', name)
    # Standalone Gazebo uses generic local coordinates. The ArduPilot adapter
    # attaches its existing Iris, flight physics and geographic home settings.
    world.remove(world.find('spherical_coordinates'))
    template = world.find("model[@name='wall_0']")
    for model in world.findall('model'):
        if model.get('name').startswith('wall_'):
            world.remove(model)
    for plugin in world.findall('plugin'):
        if plugin.get('filename') in ('libOpticalFlowSystem.so', 'libGstCameraSystem.so'):
            world.remove(plugin)
    world.find('scene/shadows').text = 'false'
    world.find('light/cast_shadows').text = 'false'
    for index, (axis, boundary, start, end) in enumerate(wall_runs(wall_slots(cells, passages))):
        model = deepcopy(template)
        model.set('name', f'wall_{index}')
        length = (end - start + 1) * CELL + THICKNESS
        center = [0.0, 0.0]
        center[axis] = boundary * CELL / 2
        center[1 - axis] = (start + end) * CELL / 2
        model.find('pose').text = f'{center[0]} {center[1]} {HEIGHT / 2} 0 0 0'
        widths = [length, length]
        widths[axis] = THICKNESS
        for box in model.findall('.//box/size'):
            box.text = f'{widths[0]} {widths[1]} {HEIGHT}'
        world.append(model)
    for marker, point in (('start', START), ('goal', goal)):
        node = world.find(f"model[@name='{marker}']")
        node.find('pose').text = f'{point[0]*CELL} {point[1]*CELL} 0.008 0 0 0'
        node.find('.//geometry/box/size').text = '2.8 2.8 0.012'
    center = (size - 1) * CELL / 2
    top = [center, center, size * CELL * 1.47, 0, math.pi/2, 0]
    perspective = [center + size*CELL*.62, center - size*CELL*.72, size*CELL*1.16,
                   0, math.atan2(1.16, math.hypot(.62, .72)), math.atan2(.72, -.62)]
    world.find('.//camera_pose').text = ' '.join(map(str, top))
    config = dict(name=name, seed=seed, grid=[size, size], cell_m=CELL, wall_m=THICKNESS,
                  wall_height_m=HEIGHT, flight_altitude_m=1.5, max_altitude_m=2.2,
                  start_cell=START, goal_cell=goal, start_world=[0.0, 0.0],
                  goal_world=[v*CELL for v in goal], goal_radius_m=.7, cells=sorted(cells),
                  cameras=dict(perspective=perspective, top=top))
    source.write(ROOT/f'worlds/{name}.sdf', encoding='utf-8', xml_declaration=True)
    (ROOT/f'config/mazes/{name}.json').write_text(json.dumps(config, indent=2)+'\n', encoding='utf-8')
    return passages


def verify(name, size, loops, intended):
    cells = {(x, y) for x in range(size) for y in range(size)}
    goal = (size - 1, size - 1)
    world = ET.parse(ROOT/f'worlds/{name}.sdf').find('world')
    walls = [m for m in world.findall('model') if m.get('name').startswith('wall_')]
    slots = set()
    for model in walls:
        position = list(map(float, model.findtext('pose').split()))
        shape = list(map(float, model.findtext('.//collision/geometry/box/size').split()))
        assert model.findtext('.//visual/geometry/box/size') == model.findtext('.//collision/geometry/box/size')
        assert model.find(".//sensor[@type='contact']").findtext('contact/collision') == 'collision'
        assert shape[2] == HEIGHT and position[2] == HEIGHT/2
        axis = shape[:2].index(THICKNESS)
        count = round((shape[1-axis] - THICKNESS) / CELL)
        start = round(position[1-axis] / CELL - (count - 1) / 2)
        for along in range(start, start + count):
            key = axis, round(2 * position[axis] / CELL), along
            assert key not in slots
            slots.add(key)
    assert slots == wall_slots(cells, intended)
    passages = set()
    for (x, y), (a, b) in neighbors(cells):
        slot = (0, x+a, y) if x != a else (1, y+b, x)
        if slot not in slots:
            passages.add(((x,y),(a,b)))
    graph = adjacency(cells, passages)
    assert len(reachable(graph)) == size*size
    t_junctions = sum(len(options)==3 for options in graph.values())
    crossroads = sum(len(options)==4 for options in graph.values())
    dead_ends = sum(len(options)==1 for cell,options in graph.items() if cell not in (START,goal))
    turns = sum(len(options)==2 and sum(x==cell[0] for x,_ in options)==1 for cell,options in graph.items())
    cycles = len(passages) - len(cells) + 1
    alternative = any(goal in reachable(graph, edge) for edge in route_edges(graph, goal))
    assert t_junctions and dead_ends and turns and cycles == loops and alternative == bool(loops)
    return dict(grid=[size,size], t_junctions=t_junctions, crossroads=crossroads,
                dead_ends_excluding_start_goal=dead_ends, turns=turns, independent_cycles=cycles,
                alternative_start_goal_route=alternative, reachable_cells=len(cells),
                goal_reachable=True, wall_contact_sensors=len(walls))


if __name__ == '__main__':
    results = {}
    for name, (size, seed, loops) in LEVELS.items():
        results[name] = verify(name, size, loops, write_world(name, size, seed, loops))
    print(json.dumps(results, indent=2))
