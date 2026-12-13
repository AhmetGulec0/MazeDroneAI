"""Typed Gazebo range evidence. UNKNOWN is never clearance."""
import math
from src.sensors.lidar import Scan,GazeboSensors

class EvidenceScan(Scan):
    def ray_kind(self,value):
        if self.valid(value):return 'MAX_RANGE' if value>=self.range_max-.001 else 'RETURN'
        if value==math.inf and self.range_max>0 and math.isfinite(self.range_max):return 'CENSORED_NO_HIT'
        return 'INVALID'

    def evidence(self,center,half_width=8):
        lo,hi=math.radians(center-half_width),math.radians(center+half_width)
        last=self.angle_min+self.angle_step*(len(self.ranges)-1)
        if lo<self.angle_min or hi>last:return dict(kind='OUTSIDE_FOV',lower_bound_m=None,samples=0)
        values=[v for i,v in enumerate(self.ranges) if lo<=self.angle_min+i*self.angle_step<=hi]
        if not values:return dict(kind='MISSING',lower_bound_m=None,samples=0)
        kinds=[self.ray_kind(v) for v in values]
        if 'INVALID' in kinds:return dict(kind='INVALID',lower_bound_m=None,samples=len(values))
        # Gazebo's generic Clamp() can convert a NaN to finite RangeMax. A raw
        # endpoint value therefore has insufficient provenance to certify clearance.
        if 'MAX_RANGE' in kinds:return dict(kind='AMBIGUOUS_MAX_RANGE',lower_bound_m=None,samples=len(values))
        bounds=[v if self.valid(v) else self.range_max for v in values]
        return dict(kind='RANGE_LIMIT' if any(k in ('CENSORED_NO_HIT','MAX_RANGE') for k in kinds) else 'FINITE_RETURN',
                    lower_bound_m=min(bounds),samples=len(values),censored_rays=kinds.count('CENSORED_NO_HIT'),
                    semantics='Gazebo GPU lidar no-hit lower bound; obstacle distance not measured')

    def sector(self,center,half_width=8):return self.evidence(center,half_width)['lower_bound_m']

    def swept_clear(self,distance,radius=.85):
        # Full forward angular coverage must be known finite/censored evidence.
        bound=self.sector(0)
        if bound is None or bound<=distance+radius:return False
        for i,v in enumerate(self.ranges):
            a=self.angle_min+i*self.angle_step
            if self.ray_kind(v)=='INVALID' and abs(a)<math.radians(45):return False
            if self.valid(v):
                x,y=v*math.cos(a)+.12,v*math.sin(a)
                if 0<x<distance+radius and abs(y)<radius:return False
        return True

    def all_evidence(self):return {name:self.evidence(angle) for name,angle in [('front',0),('left',90),('right',-90),('back',180)]}

class Phase4Sensors(GazeboSensors):
    def _scan(self,msg):
        super()._scan(msg)
        self.scan=EvidenceScan(**vars(self.scan))
