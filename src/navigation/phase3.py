"""Phase 3 extensions; Phase 2 observation policy remains independently runnable."""
from dataclasses import replace
from src.navigation.mission import Mission,ROOT
from src.memory.topology import TopologicalMemory
from src.llm.factory import make_provider

class MemoryMission(Mission):
    STARTUP_VERSION='onboard-reference-hold-v2'
    def __init__(self,maze,mode,timeout=900,model='gemma'):
        self.memory=TopologicalMemory()
        super().__init__(maze,mode,timeout,provider=make_provider(model),output_root=ROOT/'results/phase3/flights')
        self.recorder.decision_source=model
        self.model_name=model
        self.launch_reference=None
        self.launch_reference_verified=False
        from src.telemetry.provenance import snapshot
        self.runtime_signature,manifest=snapshot(ROOT)
        self.recorder.event('runtime_manifest',signature=self.runtime_signature,path=str(manifest))

    def prepare_takeoff(self):
        self.launch_reference=(self.flight.north,self.flight.east)
        self.recorder.event('launch_reference',position=self.launch_reference,source='ONBOARD_PRE_TAKEOFF_TELEMETRY')

    async def ready_for_navigation(self):
        # A physical hold settles the existing rounded takeoff yaw before cardinal memory is used.
        # It neither translates to another cell nor chooses a navigation direction.
        import math
        from src.safety.guard import SafetyViolation
        drift=math.dist((self.flight.north,self.flight.east),self.launch_reference)
        if drift>1.25:
            raise SafetyViolation('Startup position drift exceeds bounded 1.25 m hold recovery envelope')
        _,_,altitude,yaw=self.flight.target
        self.flight.target=(*self.launch_reference,altitude,yaw)
        self.recorder.event('startup_hold',yaw=self.flight.yaw,target=self.flight.target,drift_m=drift,
                            reference_source='ONBOARD_PRE_TAKEOFF_TELEMETRY')
        await self.flight.execute('HOVER')
        self.launch_reference_verified=True
        self.recorder.event('startup_hold_verified',yaw=self.flight.yaw,position=[self.flight.north,self.flight.east],
                            reference=self.launch_reference,position_error_m=math.dist((self.flight.north,self.flight.east),self.launch_reference))

    def observation(self):
        f,s=self.flight,self.sensors.scan
        memory=self.memory.observe(f.north,f.east,f.yaw,s.sectors())
        if memory['loop']['repeated_heading']>14:
            raise RuntimeError('Loop: repeated observed place and heading without resolution')
        from src.llm.navigation import NavigationObservation
        candidates={a:v['traversals'] for a,v in memory['exits'].items()}
        obs=NavigationObservation(s.sectors(),round(f.yaw,1),(round(f.north,2),round(f.east,2)),
                                  self.guard.allowed(s),tuple(self.history),(),candidates,nav_memory=memory)
        self.recorder.event('memory',context=memory,known_places=len(self.memory.nodes))
        return obs

    def completed_action(self,action,decision):
        self.memory.complete(action,self.flight.north,self.flight.east,decision)

    def rejected_action(self,action,error):self.memory.failed(action,error)

    def extra_summary(self):
        import json
        (self.recorder.path/'memory.json').write_text(json.dumps(self.memory.export(),indent=2))
        return dict(model_mode=self.model_name,model=self.provider.model,checkpoint_sha256=self.provider.digest,
                    startup_version=self.STARTUP_VERSION,launch_reference_verified=self.launch_reference_verified,
                    runtime_signature=self.runtime_signature,
                    checkpoint=None if self.model_name=='classical' else str(getattr(self.provider,'checkpoint','Ollama gemma3:4b')),
                    prompt_version=self.provider.prompts.version,
                    provider_info=getattr(self.provider,'info',None),
                    known_places=len(self.memory.nodes),revisits=sum(max(0,p.visits-1) for p in self.memory.nodes))
