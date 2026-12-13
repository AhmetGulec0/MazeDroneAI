import inspect
import sys
sys.path.append('/usr/lib/python3/dist-packages')
from mavsdk.asyncio.plugins.offboard import OffboardAsync, PositionNedYaw, VelocityNedYaw
from mavsdk.asyncio.plugins.telemetry import TelemetryAsync
from mavsdk.asyncio.plugins.action import ActionAsync
for obj in (PositionNedYaw, VelocityNedYaw, OffboardAsync.set_position_ned, OffboardAsync.set_velocity_ned, OffboardAsync.start, ActionAsync.set_takeoff_altitude):
    print(obj, inspect.signature(obj))
print([x for x in dir(TelemetryAsync) if 'position' in x or 'attitude' in x or 'health' in x or 'armed' in x or 'landed' in x])
from gz.transport13 import Node
from gz.msgs10.laserscan_pb2 import LaserScan
from gz.msgs10.contacts_pb2 import Contacts
print('GZ_IMPORT_OK', LaserScan.DESCRIPTOR.full_name, Contacts.DESCRIPTOR.full_name)
from mavsdk.asyncio import Configuration, Mavsdk
print('CONFIG', [x for x in dir(Configuration) if not x.startswith('_')])
print('SDK', [x for x in dir(Mavsdk) if 'timeout' in x or 'heartbeat' in x])
