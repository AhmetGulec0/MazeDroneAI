import asyncio
import json
import math
import sys
import time
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
sys.path.append('/usr/lib/python3/dist-packages')
from src.drone.flight import Flight
from src.safety.guard import SafetyConfig
from gz.transport13 import Node
from gz.msgs10.imu_pb2 import IMU
from gz.msgs10.laserscan_pb2 import LaserScan

async def main():
    node=Node()
    received={}
    def imu(msg):
        q=msg.orientation
        received['gyro']=[msg.angular_velocity.x,msg.angular_velocity.y,msg.angular_velocity.z]
        received['imu_yaw']=math.degrees(math.atan2(2*(q.w*q.z+q.x*q.y),1-2*(q.y*q.y+q.z*q.z)))
    node.subscribe(IMU,'/world/easy/model/x500_lidar_2d_0/link/base_link/sensor/imu_sensor/imu',imu)
    flight=Flight(SafetyConfig())
    await flight.connect()
    data=[]
    for _ in range(6):
        data.append(dict(time=time.monotonic(),yaw=flight.yaw,north=flight.north,east=flight.east,altitude=flight.altitude,**received))
        await asyncio.sleep(1)
    await flight.close()
    root=Path(__file__).resolve().parents[1]
    (root/'results/phase2/sensor-diagnostics.json').write_text(json.dumps(data,indent=2))
    print(json.dumps(data,indent=2))

asyncio.run(main())
