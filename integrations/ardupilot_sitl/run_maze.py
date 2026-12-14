"""Run one isolated Iris/ArduCopter V5 mission using the existing maze SDF."""

import argparse
import asyncio
from contextlib import ExitStack
from copy import deepcopy
from datetime import datetime, timezone
import os
from pathlib import Path
import signal
import socket
import sys
import time
import xml.etree.ElementTree as ET

PROJECT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(PROJECT))

from integrations.ardupilot_sitl.flight_check import (
    ROOT, FDM_PORT, MAVLINK_PORT, SIM_RATE_HZ, SIM_SPEEDUP, SITL_SYSTEM_ID,
    START_LATITUDE, START_LONGITUDE, check_child, launch, note, read_log, wait_for,
)
from integrations.ardupilot_sitl.guided import GuidedFlight
from src.mazes import MAZE_NAMES
from src.phase4.mission import Phase4Mission
from src.phase4.perception import Phase4Sensors
from src.phase4.runtime import LiveRecorder

LIDAR_TOPIC = '/mazedrone/ardupilot/scan'
IRIS = 'iris_navigation'


def prepare_world(maze, run):
    plugins = ROOT / 'ardupilot_gazebo'
    runway = ET.parse(plugins / 'worlds/iris_runway.sdf').find('world')
    world_xml = ET.parse(PROJECT / f'worlds/{maze}.sdf')
    world = world_xml.find('world')
    world.remove(world.find('physics'))
    world.insert(0, deepcopy(runway.find('physics')))
    world.append(deepcopy(runway.find('spherical_coordinates')))
    for plugin in world.findall('plugin'):
        if plugin.get('filename') in ('libOpticalFlowSystem.so', 'libGstCameraSystem.so'):
            world.remove(plugin)

    model = ET.parse(plugins / 'models/iris_with_gimbal/model.sdf').find('model')
    model.set('name', IRIS)
    model.insert(0, ET.fromstring('<pose>0 0 0.195 0 0 0</pose>'))
    for include in model.findall('include'):
        if include.findtext('uri') == 'model://gimbal_small_3d':
            model.remove(include)
    for joint in model.findall('joint'):
        if joint.get('name') == 'gimbal_joint':
            model.remove(joint)
    for plugin in model.findall('plugin'):
        if (plugin.findtext('joint_name') or '').startswith('gimbal::'):
            model.remove(plugin)
        if plugin.get('name') == 'ArduPilotPlugin':
            for control in plugin.findall('control'):
                if (control.findtext('jointName') or '').startswith('gimbal::'):
                    plugin.remove(control)

    # Reuse the PX4 experiment's optical scan specification and keep the ray
    # origin 12 cm forward, as expected by the existing swept-clearance check.
    px4_lidar = Path.home() / 'MazeDroneAI/PX4-Autopilot/Tools/simulation/gz/models/lidar_2d_v2/model.sdf'
    sensor = ET.parse(px4_lidar).find('.//sensor[@type="gpu_lidar"]')
    sensor.find('pose').text = '0 0 0 0 0 0'
    sensor.find('always_on').text = '1'
    ET.SubElement(sensor, 'topic').text = LIDAR_TOPIC
    link = ET.fromstring('''<link name="navigation_lidar"><pose>0.12 0 0.16 0 0 0</pose>
        <inertial><mass>0.001</mass><inertia><ixx>0.00001</ixx><iyy>0.00001</iyy><izz>0.00001</izz>
        </inertia></inertial></link>''')
    link.append(sensor)
    model.append(link)
    model.append(ET.fromstring('''<joint name="navigation_lidar_joint" type="fixed">
        <parent>iris_with_standoffs::base_link</parent><child>navigation_lidar</child></joint>'''))
    world.append(model)
    walls = len([m for m in world.findall('model') if m.get('name', '').startswith('wall_')])
    path = run / f'{maze}.sdf'
    world_xml.write(path, encoding='utf-8', xml_declaration=True)
    return path, walls


class IrisSensors(Phase4Sensors):
    def __init__(self, maze, wall_count):
        sys.path.append('/usr/lib/python3/dist-packages')
        from gz.msgs10.clock_pb2 import Clock
        from gz.msgs10.contacts_pb2 import Contacts
        from gz.msgs10.laserscan_pb2 import LaserScan
        from gz.transport13 import Node

        self.node = Node()
        self.clock_topic = f'/world/{maze}/clock'
        self.scan = None
        self.sim_now = 0.0
        self.contact_messages = self.collision_events = 0
        self.last_contact = -100.0
        self.contact_topics = []
        self.contact_pairs = set()
        self.wall_count = wall_count
        self.contacts_type = Contacts
        self.topic = LIDAR_TOPIC
        if not self.node.subscribe(LaserScan, self.topic, self._scan):
            raise RuntimeError('Failed to subscribe to Gazebo Iris LiDAR')
        if not self.node.subscribe(Clock, self.clock_topic, self._clock):
            raise RuntimeError('Failed to subscribe to Gazebo simulation clock')

    def contact_ready(self):
        if len(self.contact_topics) < self.wall_count:
            for topic in self.node.topic_list():
                if ('/model/wall_' in topic and topic.endswith('/sensor/contact/contact')
                        and topic not in self.contact_topics
                        and self.node.subscribe(self.contacts_type, topic, self._contacts)):
                    self.contact_topics.append(topic)
        return len(self.contact_topics) == self.wall_count

    def _contacts(self, msg):
        self.contact_messages += 1
        for contact in msg.contact:
            pair = (contact.collision1.name, contact.collision2.name)
            self.contact_pairs.add(pair)
            if any(IRIS in name or 'iris_with_standoffs' in name for name in pair):
                if self.sim_now - self.last_contact > .5:
                    self.collision_events += 1
                self.last_contact = self.sim_now
                break


async def run_mission(maze, timeout, operator_file=None, max_decisions=None, telemetry_settle=False, gui=False):
    stopped = asyncio.Event()
    loop = asyncio.get_running_loop()
    for sig in (signal.SIGINT, signal.SIGTERM):
        loop.add_signal_handler(sig, stopped.set)
    for port in (FDM_PORT, MAVLINK_PORT):
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as probe:
            probe.bind(('127.0.0.1', port))
    run = ROOT / 'runs' / datetime.now(timezone.utc).strftime('maze-%Y%m%dT%H%M%S.%fZ')
    run.mkdir(parents=True)
    note(f'LOG_DIR={run}')
    world, walls = prepare_world(maze, run)
    plugin_source = ROOT / 'ardupilot_gazebo'
    env = {**os.environ, 'GZ_IP': '127.0.0.1', 'GZ_PARTITION': f'mazedrone-ardu-maze-{os.getpid()}',
           'GZ_SIM_SYSTEM_PLUGIN_PATH': str(ROOT / 'build'),
           'GZ_SIM_RESOURCE_PATH': f'{plugin_source / "models"}:{plugin_source / "worlds"}'}
    os.environ['GZ_IP'] = env['GZ_IP']
    os.environ['GZ_PARTITION'] = env['GZ_PARTITION']
    gz_log, ap_log = run / 'gazebo.log', run / 'arducopter.log'
    gz_command = ['stdbuf', '-oL', '-eL', 'gz', 'sim', '-s', '-r', '--headless-rendering', '-v4', str(world)]
    ap_command = ['stdbuf', '-oL', '-eL', str(ROOT / 'arducopter'), '--model', 'JSON',
                  '--rate', str(SIM_RATE_HZ), '--speedup', str(SIM_SPEEDUP),
                  '--sim-address', '127.0.0.1', '--sim-port-out', str(FDM_PORT),
                  '--defaults', f'{ROOT / "copter.parm"},{ROOT / "gazebo-iris.parm"}',
                  '--home', f'{START_LATITUDE},{START_LONGITUDE},584,90', '--sysid', str(SITL_SYSTEM_ID),
                  '--serial0', f'udpclient:127.0.0.1:{MAVLINK_PORT}', '--serial1', 'none', '--serial2', 'none']
    with launch(gz_command, run, env, gz_log) as gz, ExitStack() as viewers:
        with launch(ap_command, run, env, ap_log) as ap:
            sensors = IrisSensors(maze, walls)

            async def linked():
                if stopped.is_set():
                    raise RuntimeError('ArduPilot startup stopped before arm')
                check_child(gz, gz_log)
                check_child(ap, ap_log)
                return 'JSON received:' in read_log(ap_log) and sensors.scan is not None

            await wait_for('ArduCopter JSON and real Iris Gazebo LiDAR', linked, 35)
            if gui:
                gui_log = run / 'gazebo-gui.log'
                # A GUI-only client joins the running Gazebo server using its environment.
                viewers.enter_context(launch(['gz', 'sim', '-g'], run, env, gui_log))
                note(f'GAZEBO_GUI_LOG={gui_log}')
            note(f'LIDAR {len(sensors.scan.ranges)} rays, range={sensors.scan.range_max} m, walls={walls}')
            recorder = LiveRecorder(maze, 'navigate', 'tinystories', output=PROJECT / 'results/ardupilot/flights',
                                    live_path=PROJECT / 'logs/ardupilot-live.json', source='REAL_ARDUCOPTER_SITL',
                                    live_source='LIVE_ARDUCOPTER_GAZEBO')
            mission = Phase4Mission(maze, timeout=timeout, flight_factory=GuidedFlight,
                                    sensors=sensors, recorder=recorder,
                                    max_decisions=max_decisions,
                                    telemetry_settle=telemetry_settle,
                                    operator_hold=(lambda: operator_file.read_text().strip() != 'run')
                                    if operator_file else None)
            extra = dict(gazebo_dir=str(run), compiled_version='ArduCopter 4.7.3',
                         adapter=GuidedFlight.VERSION, lidar_topic=LIDAR_TOPIC)
            recorder.event('ardupilot_environment', **extra)
            mission.flight.contact_ready = sensors.contact_ready
            if stopped.is_set():
                raise RuntimeError('ArduPilot startup stopped before arm')
            code = await mission.run()
            return code if code else int(sensors.collision_events != 0 or not sensors.contact_ready())


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--maze', choices=MAZE_NAMES, default='easy')
    parser.add_argument('--timeout', type=float, default=900)
    parser.add_argument('--operator-file', type=Path)
    parser.add_argument('--max-decisions', type=int)
    parser.add_argument('--telemetry-settle', action='store_true')
    parser.add_argument('--gui', action='store_true', help='Open a 3D client for the current Gazebo server')
    args = parser.parse_args()
    if args.max_decisions is not None and args.max_decisions < 1:
        parser.error('--max-decisions must be positive')
    raise SystemExit(asyncio.run(run_mission(args.maze, args.timeout, args.operator_file,
                                            args.max_decisions, args.telemetry_settle, args.gui)))
