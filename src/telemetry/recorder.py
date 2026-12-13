import csv
import json
import math
import time
from datetime import datetime, timezone
from pathlib import Path

class Recorder:
    def __init__(self, root, maze, mode, source='REAL_SITL'):
        self.source=source
        self.id = datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%f')+'_'+mode
        self.path = Path(root)/self.id
        self.path.mkdir(parents=True)
        self.jsonl = (self.path/'events.jsonl').open('w',encoding='utf-8')
        self.csvfile = (self.path/'telemetry.csv').open('w',newline='',encoding='utf-8')
        self.csv = csv.DictWriter(self.csvfile,fieldnames=['time','sim_time','north','east','altitude','yaw','speed_m_s','front_m','left_m','right_m','back_m','minimum_m','state'])
        self.csv.writeheader()
        self.start = time.monotonic()
        self.maze, self.mode = maze,mode
        self.distance = 0.0
        self.last = None
        self.minimum = None
        self.latencies = []
        self.rejected = 0
        self.event('mission_created', source=self.source, maze=maze,mode=mode)

    def event(self, kind, **data):
        item = dict(timestamp=datetime.now(timezone.utc).isoformat(), elapsed_s=time.monotonic()-self.start,
                    mission_id=self.id, kind=kind)
        item.update(data)
        self.jsonl.write(json.dumps(item,allow_nan=False)+'\n')
        self.jsonl.flush()

    def sample(self, flight, sensors, state):
        scan = sensors.scan
        minimum = scan.minimum() if scan else None
        if minimum is not None:
            self.minimum = minimum if self.minimum is None else min(self.minimum,minimum)
        p = (flight.north,flight.east,flight.altitude)
        if self.last is not None and flight.armed:
            self.distance += math.dist(self.last,p)
        self.last = p
        self.csv.writerow(dict(time=time.monotonic()-self.start,sim_time=sensors.sim_now,
                               north=p[0],east=p[1],altitude=p[2],yaw=flight.yaw,speed_m_s=getattr(flight,'speed',None),minimum_m=minimum,state=state,
                               **(scan.sectors() if scan else dict.fromkeys(['front_m','left_m','right_m','back_m']))))
        self.csvfile.flush()

    def finish(self, result, sensors, **extra):
        latencies = sorted(self.latencies)
        summary = dict(mission_id=self.id,source=self.source,maze=self.maze,mode=self.mode,result=result,
                       duration_s=time.monotonic()-self.start,distance_m=self.distance,
                       minimum_obstacle_m=self.minimum,llm_decisions=0 if getattr(self,'decision_source','')=='classical' else len(latencies),rejected_decisions=self.rejected,
                       llm_mean_s=sum(latencies)/len(latencies) if latencies else None,
                       llm_p95_s=latencies[max(0,math.ceil(.95*len(latencies))-1)] if latencies else None,
                       collision_events=sensors.collision_events if (sensors.contact_messages or getattr(sensors,'contact_topics',[])) else None,
                       contact_messages=sensors.contact_messages,
                       contact_topics=len(getattr(sensors,'contact_topics',[])), **extra)
        if hasattr(self,'decision_source'):
            summary.update(decision_source=self.decision_source,decision_count=len(latencies))
            summary.update(decision_mean_s=summary['llm_mean_s'],decision_p95_s=summary['llm_p95_s'])
            if self.decision_source=='classical':summary.update(llm_mean_s=None,llm_p95_s=None)
        self.event('mission_result',**summary)
        (self.path/'summary.json').write_text(json.dumps(summary,indent=2,allow_nan=False))
        self.jsonl.close()
        self.csvfile.close()
        return summary
