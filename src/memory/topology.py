"""Observation-only topological memory. No maze files, goals or route selection."""
import math
from collections import deque
from dataclasses import dataclass,field

RELATIVE=(('MOVE_FORWARD',0),('TURN_LEFT',-1),('TURN_RIGHT',1),('TURN_AROUND',2))

def cardinal(yaw,tolerance=18):
    index=round(yaw/90)%4
    error=abs((yaw-index*90+180)%360-180)
    if error>tolerance:
        raise ValueError('Heading is not stable near a cardinal direction')
    return index

@dataclass
class Exit:
    state:str='UNKNOWN'
    traversals:int=0
    target:int|None=None
    failures:int=0

@dataclass
class Place:
    id:int
    north:float
    east:float
    visits:int=1
    exits:dict=field(default_factory=lambda:{d:Exit() for d in range(4)})
    parent:int|None=None
    dead_end:bool=False

class TopologicalMemory:
    def __init__(self,position_tolerance=1.0,heading_tolerance=18):
        self.position_tolerance=position_tolerance
        self.heading_tolerance=heading_tolerance
        self.nodes=[]
        self.current=None
        self.heading=0
        self.actions=deque(maxlen=12)
        self.arrivals=deque(maxlen=12)
        self.history=deque(maxlen=24)
        self.heading_visits={}
        self.last_origin=None

    def match(self,north,east):
        options=[(math.hypot(p.north-north,p.east-east),p) for p in self.nodes]
        best=min(options,key=lambda x:x[0]) if options else None
        if best and best[0]<=self.position_tolerance:
            return best[1]
        p=Place(len(self.nodes),north,east)
        self.nodes.append(p)
        return p

    def observe(self,north,east,yaw,sectors):
        p=self.match(north,east)
        self.current=p.id
        if not self.arrivals:self.arrivals.append(p.id)
        self.heading=cardinal(yaw,self.heading_tolerance)
        for key,offset in [('front_m',0),('left_m',-1),('right_m',1),('back_m',2)]:
            value=sectors.get(key)
            if value is not None and math.isfinite(value):
                p.exits[(self.heading+offset)%4].state='OPEN' if value>4.85 else 'BLOCKED'
        known=[e.state for e in p.exits.values()]
        p.dead_end=known.count('OPEN')<=1 and 'UNKNOWN' not in known
        k=(p.id,self.heading)
        self.heading_visits[k]=self.heading_visits.get(k,0)+1
        return self.context()

    def complete(self,action,north,east,decision=None):
        origin=self.nodes[self.current]
        self.actions.append(action)
        outcome=dict(action=action,node=origin.id,result='COMPLETED',decision=decision)
        if action=='MOVE_FORWARD':
            previously_known=len(self.nodes)
            dest=self.match(north,east)
            if dest.id==origin.id:
                raise ValueError('Forward motion did not reach a different place')
            direction=self.heading
            for node,d,target in [(origin,direction,dest),(dest,(direction+2)%4,origin)]:
                edge=node.exits[d]
                edge.state='OPEN'
                edge.traversals+=1
                edge.target=target.id
            if dest.parent is None and dest.id!=0:
                dest.parent=origin.id
            if dest.id<previously_known:
                dest.visits+=1
            self.arrivals.append(dest.id)
            self.last_origin=origin.id
            self.current=dest.id
            outcome['destination']=dest.id
        self.history.append(outcome)

    def failed(self,action,error):
        if self.current is not None:
            offsets=dict(RELATIVE)
            if action in offsets:
                self.nodes[self.current].exits[(self.heading+offsets[action])%4].failures+=1
        self.history.append(dict(action=action,result='REJECTED',error=str(error),node=self.current))

    def context(self):
        p=self.nodes[self.current]
        exits={}
        parent_action=None
        for action,offset in RELATIVE:
            edge=p.exits[(self.heading+offset)%4]
            target=self.nodes[edge.target] if edge.target is not None else None
            exits[action]=dict(state=edge.state,traversals=edge.traversals,
                               failures=edge.failures,neighbor_dead_end=target.dead_end if target else False)
            if p.parent is not None and edge.target==p.parent:
                parent_action=action
        recent=list(self.actions)
        arrivals=list(self.arrivals)
        spin=len(recent)>=4 and all(a in ('TURN_LEFT','TURN_RIGHT','TURN_AROUND') for a in recent[-4:])
        pingpong=len(arrivals)>=4 and arrivals[-4]==arrivals[-2] and arrivals[-3]==arrivals[-1]
        repeats=self.heading_visits.get((p.id,self.heading),0)
        rejected=[h for h in list(self.history)[-4:] if h['result']=='REJECTED']
        unsafe_repeat=len(rejected)>=3 and len({h['action'] for h in rejected})==1
        return dict(place_id=p.id,visits=p.visits,junction=sum(e.state=='OPEN' for e in p.exits.values())>=3,
                    exits=exits,parent_action=parent_action,dead_end=p.dead_end,
                    loop=dict(repeated_heading=repeats,spinning=spin,pingpong=pingpong,unsafe_repeat=unsafe_repeat,
                              no_progress=len(recent)>=6 and 'MOVE_FORWARD' not in recent[-6:],dead_end_reentry=p.dead_end and p.visits>1),
                    recent_outcomes=list(self.history)[-4:])

    def export(self):
        from dataclasses import asdict
        return dict(source='OBSERVATIONS_AND_COMPLETED_MOVEMENTS_ONLY',nodes=[asdict(n) for n in self.nodes])
