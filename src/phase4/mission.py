"""Phase 4 sensor-only mission. UI geometry cannot enter this interface."""
import asyncio
import fcntl
import json
import hashlib
import math
import signal
import time
from collections import deque
from dataclasses import asdict
from src.navigation.mission import GoalEvaluator
from src.llm.navigation import NavigationObservation,DecisionValidator
from src.memory.topology import TopologicalMemory
from src.safety.guard import SafetyConfig,SafetyGuard,SafetyViolation
from src.phase4.perception import Phase4Sensors
from src.phase4.flight import SafeFlight
from src.phase4.providers import make_provider
from src.phase4.runtime import ROOT,LiveRecorder,source_snapshot

class Phase4Mission:
    def __init__(self,maze,model='tinystories',mode='navigate',timeout=900,checkpoint=None,
                 *,flight_factory=SafeFlight,sensors=None,recorder=None,operator_hold=None,max_decisions=None,
                 telemetry_settle=False):
        config=json.loads((ROOT/f'config/mazes/{maze}.json').read_text())
        self.goal=GoalEvaluator(config['goal_world'],config['goal_radius_m'])
        self.config=SafetyConfig(altitude=config['flight_altitude_m'],max_altitude=config['max_altitude_m'],timeout=timeout)
        self.control_config_signature=hashlib.sha256(json.dumps(asdict(self.config),sort_keys=True).encode()).hexdigest()
        self.guard=SafetyGuard(self.config);self.sensors=Phase4Sensors(maze) if sensors is None else sensors
        self.model_name=model;self.mode=mode;self.state='CONNECTING';self.stopped=False
        self.history=deque(maxlen=10);self.memory=TopologicalMemory();self.safety_violations=0;self.last_violation=None
        self.current_action=None;self.sampling=True
        self.recorder=recorder if recorder is not None else LiveRecorder(maze,mode,'control-test' if mode=='takeoff-test' else model)
        self.recorder.mission=self
        self.operator_hold=operator_hold
        self.max_decisions=max_decisions
        self.telemetry_settle=telemetry_settle
        self.flight=flight_factory(self.config,lambda:self.sensors.scan,self.recorder.event)
        self.flight.stop_requested=lambda:self.stopped or (ROOT/'logs/mission.stop').exists()
        self.provider=make_provider(model,checkpoint)
        self.signature=source_snapshot()
        self.recorder.event('runtime_manifest',signature=self.signature,startup_version=self.flight.VERSION,sensor_policy='gazebo-censored-local-bound-v1',
            control_configuration=asdict(self.config),control_config_signature=self.control_config_signature)

    def transition(self,state):
        self.state=state;self.recorder.event('state',state=state)
        print(self.recorder.id,state,flush=True)

    def safety(self):
        try:
            self.guard.check(self.sensors.scan,self.sensors.sim_now,self.flight.altitude,
                max(time.monotonic()-self.flight.updated,time.monotonic()-self.flight.attitude_updated),
                time.monotonic()-self.recorder.start,self.flight.stop_requested())
            self.flight.motion_check()
            if self.current_action=='MOVE_FORWARD' and not self.sensors.scan.swept_clear(.3):
                raise SafetyViolation('Local forward certificate no longer valid')
        except Exception as exc:
            if str(exc)!=self.last_violation:self.safety_violations+=1;self.last_violation=str(exc)
            raise

    async def sample(self):
        while self.sampling:
            try:
                if self.flight.updated:self.recorder.sample(self.flight,self.sensors,self.state)
            except Exception as exc:
                self.flight.fault='Telemetry recorder failed: '+str(exc);self.flight.hold()
                self.recorder.event('telemetry_error',error=self.flight.fault);self.sampling=False
            await asyncio.sleep(.1)

    def observation(self):
        f,scan=self.flight,self.sensors.scan
        memory=self.memory.observe(f.north,f.east,f.yaw,scan.sectors())
        if memory['loop']['repeated_heading']>12:raise RuntimeError('Observed place/heading loop limit')
        memory['sensor_evidence']=scan.all_evidence()
        self.recorder.event('memory',context=memory,known_places=len(self.memory.nodes))
        return NavigationObservation(scan.sectors(),round(f.yaw,1),(round(f.north,2),round(f.east,2)),
            self.guard.allowed(scan),tuple(self.history),(),{a:e['traversals'] for a,e in memory['exits'].items()},nav_memory=memory)

    async def decision(self,obs):
        task=asyncio.create_task(self.provider.decide(obs))
        while not task.done():
            if self.flight.stop_requested() or self.flight.fault:
                task.cancel();await asyncio.gather(task,return_exceptions=True)
                self.flight.hold();raise SafetyViolation('Decision cancelled for safe hold/landing')
            await asyncio.sleep(.05)
        return await task

    async def wait_for_operator(self):
        if self.operator_hold is None or not self.operator_hold():
            return
        self.flight.hold()
        self.transition('OPERATOR_HOLD')
        while self.operator_hold():
            self.safety()
            await asyncio.sleep(.1)

    async def settle_after_action(self, completed_at):
        if not self.telemetry_settle:
            await asyncio.sleep(.3)
            return
        deadline=completed_at+.3
        fresh=False
        while time.monotonic()<deadline:
            self.safety()
            scan=self.sensors.scan
            if min(self.flight.updated,self.flight.attitude_updated,scan.received)>completed_at:
                fresh=True
                break
            await asyncio.sleep(.02)
        self.recorder.event('post_action_settle',seconds=time.monotonic()-completed_at,
                            fresh_post_action_samples=fresh)

    async def run(self):
        lock=(ROOT/'logs/mission.lock').open('a');fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        (ROOT/'logs/mission.stop').unlink(missing_ok=True)
        loop=asyncio.get_running_loop()
        for sig in (signal.SIGINT,signal.SIGTERM):loop.add_signal_handler(sig,lambda:setattr(self,'stopped',True))
        result,error,landed='FAILED',None,False
        sampling=asyncio.create_task(self.sample())
        try:
            await self.flight.connect()
            await self.flight.wait(lambda:self.sensors.scan is not None and self.sensors.scan.fresh(self.sensors.sim_now),30)
            if self.mode!='takeoff-test':
                await self.provider.verify()
                self.recorder.event('model',model=self.provider.model,digest=self.provider.digest,prompt_version=self.provider.prompts.version)
            self.flight.guard_callback=self.safety
            self.transition('PREFLIGHT');await self.flight.takeoff()
            if self.mode=='takeoff-test':
                self.transition('HOVER_TEST')
                for _ in range(50):self.safety();await asyncio.sleep(.1)
                result='COMPLETED'
            else:
                rejected=0
                while not self.goal.reached(self.flight.north,self.flight.east):
                    await self.wait_for_operator()
                    if self.max_decisions is not None and len(self.recorder.latencies)>=self.max_decisions:
                        raise SafetyViolation(f'Navigation decision limit reached ({self.max_decisions})')
                    self.safety();self.transition('OBSERVING');obs=self.observation()
                    self.transition('THINKING');before=self.flight.setpoint_count
                    try:raw,latency=await self.decision(obs)
                    except Exception as exc:
                        self.flight.hold();self.recorder.event('llm_error',error=str(exc));raise
                    self.recorder.latencies.append(latency)
                    self.recorder.event('baseline_raw' if self.model_name=='classical' else 'llm_raw',raw=raw,latency_s=latency,
                        observation=asdict(obs),prompt=self.provider.prompts.build(obs),generated=getattr(self.provider,'last_generation',None),
                        setpoints_during_llm=self.flight.setpoint_count-before)
                    self.safety();decision=None
                    try:
                        decision=DecisionValidator().validate(raw,obs);self.guard.validate(decision.action,self.sensors.scan)
                    except (ValueError,SafetyViolation) as exc:
                        rejected+=1;self.recorder.rejected+=1;self.flight.hold()
                        self.memory.failed(decision.action if decision else 'INVALID',str(exc))
                        self.recorder.event('rejected',error=str(exc),error_type=type(exc).__name__,raw=raw,applied='HOVER')
                        if rejected>=4:raise RuntimeError('Repeated invalid decisions') from exc
                        continue
                    self.recorder.event('validated',decision=asdict(decision),safety='ALLOW')
                    self.transition('EXECUTING');self.current_action=decision.action
                    self.recorder.event('command_started',action=decision.action)
                    await self.flight.execute(decision.action)
                    completed_at=time.monotonic()
                    self.current_action=None;self.history.append(decision.action)
                    self.memory.complete(decision.action,self.flight.north,self.flight.east,decision.reason)
                    self.recorder.event('applied',action=decision.action,position=[self.flight.north,self.flight.east],yaw=self.flight.yaw)
                    await self.settle_after_action(completed_at)
                self.transition('GOAL_REACHED');result='COMPLETED'
        except Exception as exc:
            error=f'{type(exc).__name__}: {exc}';self.flight.hold();self.recorder.event('error',error=error)
            self.transition('STOPPED' if self.flight.stop_requested() else 'FAILED')
        finally:
            self.transition('LANDING')
            try:
                if self.flight.armed:await self.flight.land()
                landed=not self.flight.armed if self.flight.armed_updated else None
                if landed is not True:
                    result='FAILED';error=(error or '')+'; disarm telemetry not verified'
            except Exception as exc:error=(error or '')+'; landing: '+str(exc);result='FAILED'
            self.sampling=False
            sample_result=await asyncio.gather(sampling,return_exceptions=True)
            if isinstance(sample_result[0],Exception):error=(error or '')+'; telemetry: '+str(sample_result[0]);result='FAILED'
            await self.flight.close()
            if hasattr(self.provider,'close'):await self.provider.close()
            self.transition('COMPLETED' if result=='COMPLETED' and landed else 'FAILED')
            self.recorder.last_live=0
            try:self.recorder.sample(self.flight,self.sensors,self.state)
            except Exception as exc:
                error=(error or '')+'; final telemetry: '+str(exc);result='FAILED'
                self.recorder.event('telemetry_error',error=error)
            (self.recorder.path/'memory.json').write_text(json.dumps(self.memory.export(),indent=2))
            summary=self.recorder.finish(result,self.sensors,error=error,landed_disarmed=landed,
                model_mode='control-test' if self.mode=='takeoff-test' else self.model_name,model=self.provider.model,
                checkpoint_sha256=getattr(self.provider,'digest',None),checkpoint=str(getattr(self.provider,'checkpoint','Ollama')) if self.model_name!='classical' else None,
                prompt_version=self.provider.prompts.version,runtime_signature=self.signature,startup_version=self.flight.VERSION,
                preflight_verified=self.flight.preflight_verified,startup_verified=self.flight.startup_verified,
                sensor_policy='gazebo-censored-local-bound-v1',safety_violations=self.safety_violations,
                control_configuration=asdict(self.config),control_config_signature=self.control_config_signature,
                known_places=len(self.memory.nodes),revisits=sum(max(0,n.visits-1) for n in self.memory.nodes),setpoints=self.flight.setpoint_count)
            print(json.dumps(summary,indent=2),flush=True);lock.close()
        return 0 if result=='COMPLETED' and landed else 1
