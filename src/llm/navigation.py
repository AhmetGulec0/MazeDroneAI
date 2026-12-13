"""Model-independent decision interface. No maze map or evaluator inputs."""
import asyncio
import json
import time
from abc import ABC, abstractmethod
from dataclasses import asdict, dataclass, field
from src.llm.client import api
from src.safety.decision import SCHEMA, parse_decision

NAV_ACTIONS = ('MOVE_FORWARD','TURN_LEFT','TURN_RIGHT','TURN_AROUND','HOVER')

@dataclass(frozen=True)
class NavigationObservation:
    sectors: dict
    heading_deg: float
    local_position: tuple
    allowed_actions: tuple
    recent_actions: tuple
    nearby_visits: tuple
    candidate_visits: dict
    target_visible: object = None
    nav_memory: dict = field(default_factory=dict)

@dataclass(frozen=True)
class NavigationDecision:
    action: str
    reason: str

class PromptBuilder:
    version = 'phase2-compact-sensors-v4'
    def build(self, observation):
        states = {key.removesuffix('_m').upper():('UNKNOWN' if value is None else ('OPEN' if value>4.85 else 'BLOCKED'))
                  for key,value in observation.sectors.items()}
        return ('You choose a drone navigation action in an UNKNOWN maze using local sensors. No map exists. '
                'OPEN means a measured clear next corridor cell. BLOCKED means a wall. UNKNOWN is not clear. '
                'If FRONT is OPEN and forward candidate visits are zero, MOVE_FORWARD. '
                'Otherwise explore an OPEN corridor with the fewest visits. '
                'Never turn toward a BLOCKED left/right corridor. Turn around at a dead end. '
                'After rotating toward an open corridor, advance; do not spin in place. '
                'Examples (not the current observation):\n'
                'FRONT=OPEN LEFT=BLOCKED RIGHT=BLOCKED -> {"action":"MOVE_FORWARD","reason":"Front corridor is open."}\n'
                'FRONT=BLOCKED LEFT=OPEN RIGHT=BLOCKED -> {"action":"TURN_LEFT","reason":"Only the left corridor is open."}\n'
                'FRONT=BLOCKED LEFT=BLOCKED RIGHT=OPEN -> {"action":"TURN_RIGHT","reason":"Only the right corridor is open."}\n'
                'FRONT=BLOCKED LEFT=BLOCKED RIGHT=BLOCKED -> {"action":"TURN_AROUND","reason":"Dead end; scan behind."}\n'
                'ACTUAL OBSERVATION (not the examples):\n'+
                ' '.join(k+'='+v for k,v in states.items())+'\n'+
                'FORWARD_VISITS='+str(observation.candidate_visits.get('MOVE_FORWARD',0))+' '+
                'LEFT_VISITS='+str(observation.candidate_visits.get('TURN_LEFT',0))+' '+
                'RIGHT_VISITS='+str(observation.candidate_visits.get('TURN_RIGHT',0))+'\n'+
                'ALLOWED='+','.join(observation.allowed_actions)+'\n'+
                'Choose the action from ACTUAL sensor states. Return JSON action and brief reason.')

class DecisionValidator:
    def validate(self, raw, observation):
        decision = parse_decision(raw)
        if decision.action not in NAV_ACTIONS or decision.action not in observation.allowed_actions:
            raise ValueError('Decision is not an allowed navigation action')
        return NavigationDecision(decision.action, decision.reason)

class LLMProvider(ABC):
    @abstractmethod
    async def decide(self, observation):
        """Return raw output and latency; exceptions must never become fabricated decisions."""

class OllamaProvider(LLMProvider):
    def __init__(self, url='http://127.0.0.1:11435', model='gemma3:4b', timeout=20):
        self.url, self.model, self.timeout = url,model,timeout
        self.prompts = PromptBuilder()
        self.digest = None

    async def verify(self):
        from pathlib import Path
        expected = json.loads((Path(__file__).resolve().parents[2]/'config/versions.json').read_text())['model_digest']
        models = await asyncio.to_thread(api,self.url,'/api/tags',None,5)
        match = next((m for m in models['models'] if m['name']==self.model),None)
        if match is None or match['digest'].removeprefix('sha256:') != expected:
            raise RuntimeError('Main model missing or digest differs from pinned Gemma 3 4B')
        self.digest = match['digest']

    async def decide(self, observation):
        schema = dict(SCHEMA)
        schema['properties'] = dict(SCHEMA['properties'])
        schema['properties']['action'] = {'type':'string','enum':list(observation.allowed_actions)}
        if getattr(self,'reason_first',False):
            schema['properties']={'reason':schema['properties']['reason'],'action':schema['properties']['action']}
            schema['required']=['reason','action']
        payload = dict(model=self.model, stream=False, format=schema, prompt=self.prompts.build(observation),
                       options=dict(temperature=0, seed=42, num_ctx=4096, num_predict=140), keep_alive='10m')
        start = time.perf_counter()
        result = await asyncio.wait_for(asyncio.to_thread(api,self.url,'/api/generate',payload,self.timeout),self.timeout+1)
        if not result.get('done') or result.get('done_reason')=='length':
            raise ValueError('Incomplete LLM output')
        return result['response'], time.perf_counter()-start
