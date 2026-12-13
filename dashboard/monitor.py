"""Read-only Gazebo viewer subscriptions, isolated from the mission process."""
import math
import sys
import time
from pathlib import Path
from dashboard.data import ROOT,read

class Monitor:
    def __init__(self):
        self.frames={};self.poses={};self.clocks={};self.error=None
        try:
            sys.path.append('/usr/lib/python3/dist-packages')
            from gz.transport13 import Node
            from gz.msgs10.laserscan_pb2 import LaserScan
            from gz.msgs10.clock_pb2 import Clock
            from gz.msgs10.pose_v_pb2 import Pose_V
            self.node=Node()
            for maze in ('easy','medium','hard'):
                self.node.subscribe(LaserScan,f'/world/{maze}/model/x500_lidar_2d_0/link/link/sensor/lidar_2d_v2/scan',lambda msg,m=maze:self.scan(m,msg))
                self.node.subscribe(Clock,f'/world/{maze}/clock',lambda msg,m=maze:self.clock(m,msg))
                self.node.subscribe(Pose_V,f'/world/{maze}/pose/info',lambda msg,m=maze:self.pose(m,msg))
        except Exception as exc:self.error=str(exc)
    def scan(self,maze,msg):
        from src.phase4.perception import EvidenceScan
        stamp=msg.header.stamp
        s=EvidenceScan(tuple(msg.ranges),msg.angle_min,msg.angle_step,msg.range_min,msg.range_max,stamp.sec+stamp.nsec*1e-9,time.monotonic())
        self.frames[maze]=s
    def clock(self,maze,msg):self.clocks[maze]=(time.monotonic(),msg.sim.sec+msg.sim.nsec*1e-9)
    def pose(self,maze,msg):
        for p in msg.pose:
            if p.name=='x500_lidar_2d_0':
                q=p.orientation;angle=math.degrees(math.atan2(2*(q.w*q.z+q.x*q.y),1-2*(q.y*q.y+q.z*q.z)))
                self.poses[maze]=dict(east=p.position.x,north=p.position.y,altitude=p.position.z,
                    yaw=(90-angle+180)%360-180,received=time.monotonic(),source='GAZEBO_VISUALIZATION_ONLY')
    def get(self,maze):
        now=time.monotonic();s=self.frames.get(maze);clock=self.clocks.get(maze,(0,0))
        fresh=s is not None and now-s.received<1 and now-clock[0]<1
        pose=self.poses.get(maze)
        if pose and now-pose['received']>1:pose=None
        return dict(gazebo_connected=now-clock[0]<1,lidar_connected=fresh,pose=pose,
                    scan=s if fresh else None,sim_time=clock[1],error=self.error)
