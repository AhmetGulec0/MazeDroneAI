"""Sensor-only LLM mission state machine; goal evaluator never selects routes."""
import asyncio
import fcntl
import json
import math
import signal
import time
from collections import Counter, deque
from dataclasses import asdict
from pathlib import Path
from src.drone.flight import Flight
from src.llm.navigation import NavigationObservation, OllamaProvider, DecisionValidator
from src.sensors.lidar import GazeboSensors
from src.safety.guard import SafetyGuard,SafetyConfig,SafetyViolation
from src.telemetry.recorder import Recorder

ROOT = Path(__file__).resolve().parents[2]

class GoalEvaluator:
    def __init__(self, goal, radius):
        self.goal,self.radius = goal,radius
    def reached(self, north,east):
        return math.dist((east,north),self.goal) <= self.radius

class Mission:
    def __init__(self, maze, mode, timeout=600, provider=None, output_root=None):
        config = json.loads((ROOT/f'config/mazes/{maze}.json').read_text())
        # Do not retain the occupancy grid anywhere in the flight/LLM object.
        self.goal = GoalEvaluator(config['goal_world'],config['goal_radius_m'])
        self.config = SafetyConfig(altitude=config['flight_altitude_m'],max_altitude=config['max_altitude_m'],timeout=timeout)
        self.guard = SafetyGuard(self.config)
        self.sensors = GazeboSensors(maze)
        self.flight = Flight(self.config)
        self.provider = provider if provider is not None else OllamaProvider()
        self.recorder = Recorder(output_root if output_root is not None else ROOT/'results/phase2',maze,mode)
        self.mode,self.state = mode,'INITIALIZING'
        self.history,self.visits = deque(maxlen=10),Counter()
        self.stopped = False
        self.sampling = True
        self.safety_violations = 0
        self.last_violation = None
        self.current_action = None

    def transition(self, state):
        self.state = state
        self.recorder.event('state',state=state)
        print(self.recorder.id,state,flush=True)

    def completed_action(self,action,decision):pass
    def rejected_action(self,action,error):pass
    def extra_summary(self):return {}
    async def ready_for_navigation(self):pass
    def prepare_takeoff(self):pass

    def safety(self):
        self.stopped = self.stopped or (ROOT/'logs/mission.stop').exists()
        try:
            self.guard.check(self.sensors.scan,self.sensors.sim_now,self.flight.altitude,
                             max(time.monotonic()-self.flight.updated,time.monotonic()-self.flight.attitude_updated),
                             time.monotonic()-self.recorder.start,self.stopped)
            if self.current_action=='MOVE_FORWARD' and self.sensors.scan.sector(0) is None:
                raise SafetyViolation('Forward sector became UNKNOWN during translation')
        except Exception as exc:
            if str(exc)!=self.last_violation:
                self.safety_violations += 1
                self.last_violation=str(exc)
            raise

    async def sample(self):
        while self.sampling:
            if self.flight.updated:
                self.recorder.sample(self.flight,self.sensors,self.state)
            await asyncio.sleep(.1)

    def observation(self):
        f,s = self.flight,self.sensors.scan
        key = (round(f.east/4),round(f.north/4))
        self.visits[(key[0],key[1],round(f.yaw/90)%4)] += 1
        if self.visits[(key[0],key[1],round(f.yaw/90)%4)] >= 4:
            raise RuntimeError('Repeated location/heading loop detected; no fabricated recovery route')
        candidates = {}
        for action,offset in [('MOVE_FORWARD',0),('TURN_LEFT',-90),('TURN_RIGHT',90),('TURN_AROUND',180)]:
            yaw = math.radians(f.yaw+offset)
            cell = (round(key[0]+math.sin(yaw)),round(key[1]+math.cos(yaw)))
            candidates[action] = sum(count for (x,y,_),count in self.visits.items() if (x,y)==cell)
        nearby = tuple((x,y,h,c) for (x,y,h),c in self.visits.items() if abs(x-key[0])<=2 and abs(y-key[1])<=2)
        return NavigationObservation(s.sectors(),round(f.yaw,1),(round(f.north,2),round(f.east,2)),
                                     self.guard.allowed(s),tuple(self.history),nearby,candidates)

    async def run(self):
        lock = (ROOT/'logs/mission.lock').open('w')
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        stopfile = ROOT/'logs/mission.stop'
        stopfile.unlink(missing_ok=True)
        self.flight.stop_requested = lambda:self.stopped or stopfile.exists()
        loop = asyncio.get_running_loop()
        for sig in (signal.SIGINT,signal.SIGTERM):
            loop.add_signal_handler(sig,lambda:setattr(self,'stopped',True))
        sampling = asyncio.create_task(self.sample())
        result,error,landing = 'FAILED',None,False
        try:
            await self.flight.connect()
            await self.flight.wait(lambda:self.sensors.scan is not None and self.sensors.scan.fresh(self.sensors.sim_now),20)
            if self.mode!='flight-test':
                await self.provider.verify()
                self.recorder.event('model',model=self.provider.model,digest=self.provider.digest,prompt_version=self.provider.prompts.version)
            self.transition('TAKEOFF')
            self.prepare_takeoff()
            await self.flight.takeoff()
            self.flight.guard_callback = self.safety
            await self.ready_for_navigation()
            if self.mode=='llm-failure-test':
                self.provider.url='http://127.0.0.1:11436'
            if self.mode=='flight-test':
                for action,step in [('HOVER',None),('MOVE_FORWARD',.5),('TURN_LEFT',None),
                                    ('TURN_RIGHT',None),('TURN_AROUND',None),('HOVER',None)]:
                    self.safety()
                    self.recorder.event('flight_test_start',action=action,position=[self.flight.north,self.flight.east],yaw=self.flight.yaw)
                    self.transition('EXECUTING')
                    await self.flight.execute(action,step)
                    self.recorder.event('flight_test_pass',action=action,position=[self.flight.north,self.flight.east],yaw=self.flight.yaw)
                result = 'COMPLETED'
            else:
                rejected = 0
                while not self.goal.reached(self.flight.north,self.flight.east):
                    self.stopped = self.stopped or stopfile.exists()
                    self.safety()
                    self.transition('OBSERVING')
                    observation = self.observation()
                    self.transition('THINKING')
                    before = self.flight.setpoint_count
                    try:
                        raw,latency = await self.provider.decide(observation)
                    except Exception as exc:
                        self.flight.hold()
                        self.transition('HOVERING')
                        self.recorder.event('llm_error',error=str(exc),error_type=type(exc).__name__,
                                            generated=getattr(self.provider,'last_generation',None),observation=asdict(observation))
                        await self.flight.execute('HOVER')
                        self.recorder.event('error_hover_verified',position=[self.flight.north,self.flight.east],altitude=self.flight.altitude)
                        raise
                    self.recorder.latencies.append(latency)
                    self.recorder.event('baseline_raw' if getattr(self.provider,'kind','')=='classical' else 'llm_raw',observation=asdict(observation),raw=raw,latency_s=latency,
                                        prompt=self.provider.prompts.build(observation),
                                        generated=getattr(self.provider,'last_generation',None),
                                        setpoints_during_llm=self.flight.setpoint_count-before)
                    self.safety()
                    decision=None
                    try:
                        decision = DecisionValidator().validate(raw,observation)
                        self.guard.validate(decision.action,self.sensors.scan)
                    except (ValueError,SafetyViolation) as exc:
                        self.rejected_action(decision.action if decision is not None else 'INVALID_RESPONSE',str(exc))
                        rejected += 1
                        self.recorder.rejected += 1
                        self.flight.hold()
                        self.transition('HOVERING')
                        self.recorder.event('rejected',raw=raw,error=str(exc),error_type=type(exc).__name__,applied='HOVER')
                        if rejected>=5:
                            raise RuntimeError('Repeated invalid LLM decisions') from exc
                        continue
                    self.recorder.event('validated',decision=asdict(decision),safety='ALLOW')
                    self.transition('EXECUTING')
                    self.current_action=decision.action
                    await self.flight.execute(decision.action)
                    self.current_action=None
                    self.history.append(decision.action)
                    self.completed_action(decision.action,decision.reason)
                    self.recorder.event('applied',action=decision.action,position=[self.flight.north,self.flight.east],yaw=self.flight.yaw)
                    # Await a real post-turn scan; no pose teleport or mock scan.
                    await asyncio.sleep(.3)
                self.transition('GOAL_REACHED')
                result = 'COMPLETED'
        except Exception as exc:
            error = f'{type(exc).__name__}: {exc}'
            self.rejected_action(self.current_action or 'HOVER',error)
            self.flight.hold()
            self.transition('FAILED')
            self.recorder.event('error',error=error)
        finally:
            self.transition('LANDING')
            try:
                if self.flight.armed:
                    await self.flight.land()
                landing = not self.flight.armed
            except Exception as exc:
                error = (error or '')+'; landing: '+str(exc)
                result = 'FAILED'
            self.sampling = False
            await sampling
            await self.flight.close()
            if hasattr(self.provider,'close'):
                await self.provider.close()
            self.transition('COMPLETED' if result=='COMPLETED' and landing else 'FAILED')
            summary = self.recorder.finish(result,self.sensors,error=error,landed_disarmed=landing,
                                           safety_violations=self.safety_violations,setpoints=self.flight.setpoint_count,**self.extra_summary())
            print(json.dumps(summary,indent=2),flush=True)
            lock.close()
        return 0 if result=='COMPLETED' and landing else 1
