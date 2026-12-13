"""Real scan reduction; FLU sensor frame, timestamp and UNKNOWN handling."""
import math
import time
from dataclasses import dataclass


@dataclass
class Scan:
    ranges: tuple
    angle_min: float
    angle_step: float
    range_min: float
    range_max: float
    sim_time: float
    received: float

    def valid(self, value):
        return math.isfinite(value) and self.range_min <= value <= self.range_max

    def sector(self, center, half_width=8):
        lo,hi = math.radians(center-half_width), math.radians(center+half_width)
        max_angle = self.angle_min + self.angle_step * (len(self.ranges)-1)
        if lo < self.angle_min or hi > max_angle:
            return None
        values = [v for i,v in enumerate(self.ranges)
                  if lo <= self.angle_min+i*self.angle_step <= hi]
        if not values or any(not self.valid(v) for v in values):
            return None
        return min(values)

    def sectors(self):
        return {k:self.sector(a) for k,a in [('front_m',0),('left_m',90),('right_m',-90),('back_m',180)]}

    def fresh(self, sim_now, max_age=0.5):
        return (0 <= sim_now-self.sim_time <= max_age
                and 0 <= time.monotonic()-self.received <= 1.0)

    def minimum(self):
        values = [v for v in self.ranges if self.valid(v)]
        return min(values) if values else None

    def swept_clear(self, distance, radius=0.85):
        """Reject any real return in the inflated forward swept corridor."""
        if self.sector(0) is None:
            return False
        for i,v in enumerate(self.ranges):
            a = self.angle_min+i*self.angle_step
            if self.valid(v):
                x,y = v*math.cos(a)+0.12, v*math.sin(a)
                if 0 < x < distance+radius and abs(y) < radius:
                    return False
        return self.sector(0) > distance+radius


class GazeboSensors:
    def __init__(self, world):
        import sys
        sys.path.append('/usr/lib/python3/dist-packages')
        from gz.transport13 import Node
        from gz.msgs10.laserscan_pb2 import LaserScan
        from gz.msgs10.clock_pb2 import Clock
        from gz.msgs10.contacts_pb2 import Contacts
        self.node = Node()
        self.scan = None
        self.sim_now = 0.0
        self.contact_messages = 0
        self.collision_events = 0
        self.last_contact = -100.0
        self.contact_topics = []
        self.contact_pairs = set()
        self.topic = f'/world/{world}/model/x500_lidar_2d_0/link/link/sensor/lidar_2d_v2/scan'
        for typ,topic,callback in [(LaserScan,self.topic,self._scan),
                                   (Clock,f'/world/{world}/clock',self._clock),
                                   (Contacts,'/maze/wall_contacts',self._contacts)]:
            if not self.node.subscribe(typ, topic, callback):
                raise RuntimeError('Gazebo subscription failed: '+topic)
        # Contact system uses scoped default topics even when SDF specifies a topic.
        for topic in self.node.topic_list():
            if '/model/wall_' in topic and topic.endswith('/sensor/contact/contact'):
                if self.node.subscribe(Contacts,topic,self._contacts):
                    self.contact_topics.append(topic)

    def _scan(self, msg):
        stamp = msg.header.stamp
        self.scan = Scan(tuple(msg.ranges),msg.angle_min,msg.angle_step,msg.range_min,msg.range_max,
                         stamp.sec+stamp.nsec*1e-9,time.monotonic())

    def _clock(self, msg):
        self.sim_now = msg.sim.sec+msg.sim.nsec*1e-9

    def _contacts(self, msg):
        self.contact_messages += 1
        pairs=[(getattr(c.collision1,'name',str(c.collision1)),getattr(c.collision2,'name',str(c.collision2))) for c in msg.contact]
        self.contact_pairs.update(pairs)
        if any('x500' in a or 'x500' in b for a,b in pairs):
            if self.sim_now-self.last_contact > 0.5:
                self.collision_events += 1
            self.last_contact = self.sim_now
