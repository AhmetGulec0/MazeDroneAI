import json
import asyncio
import time
from src.llm.navigation import OllamaProvider
from src.navigation.protocol import encode
from src.llm.client import api

DIRECTION_TO_ACTION=dict(FRONT='MOVE_FORWARD',LEFT='TURN_LEFT',RIGHT='TURN_RIGHT',BACK='TURN_AROUND',STAY='HOVER')

class MemoryPrompt:
    version='phase3-relative-exit-label-v6'
    def build(self,observation):
        from src.navigation.protocol import features,LABELS,LABEL_TO_ACTION
        f=features(observation)
        names=('FRONT','LEFT','RIGHT','BACK')
        states={'1':'OPEN','0':'BLOCKED','?':'UNKNOWN'}
        sets={key:[names[i] for i in range(4) if f['e'][i]=='1' and f['v'][i]==mark]
              for key,mark in [('UNTRIED_OPEN_EXITS','0'),('ONCE_USED_OPEN_EXITS','1'),('ALREADY_EXPLORED_OPEN_EXITS','2')]}
        parent=names[LABELS.index(f['p'])] if f['p'] in LABELS[:4] else 'NONE'
        actual={**sets,'OBSERVED_PARENT_EXIT':parent,'DEAD_END':bool(f['d']),'LOOP':bool(f['c']),
                'SENSORS':{names[i]:states[f['s'][i]] for i in range(4)},'ALLOWED':list(observation.allowed_actions)}
        return ('You choose navigation for a drone in an unknown maze from real local sensors and observed exit history. '
                'No global map, goal route, or recommended action is provided. '
                'Choose an UNTRIED_OPEN_EXITS direction first. If there are several, FRONT is preferred. '
                'If none, choose ONCE_USED_OPEN_EXITS; prefer OBSERVED_PARENT_EXIT only when it is in that once-used list. '
                'Do not choose an already-explored direction while an untried or once-used open exit exists. '
                'Return the relative exit label itself: FRONT, LEFT, RIGHT, BACK, or STAY. '
                'LEFT and RIGHT remain those labels even when backtracking to a parent. '
                'BACK means the exit physically behind the drone, never a synonym for backtracking. '
                'After turning toward an exit, it becomes FRONT; advance with FRONT when it remains the selected open exit. '
                'BACK may be UNKNOWN to the current sensor but remembered as open from the completed incoming movement; '
                'Selecting BACK only rotates to scan it, never moves blindly backward. '
                'Examples (not current): Untried=[RIGHT], Once=[BACK], Explored=[FRONT,LEFT] => RIGHT. '
                'Untried=[], Once=[BACK], Parent=FRONT => BACK. '
                'Untried=[], Once=[LEFT], Parent=LEFT => LEFT. '
                'Untried=[], Once=[RIGHT], Parent=RIGHT => RIGHT. '
                'Untried=[FRONT,LEFT], Once=[BACK] => FRONT. '
                'Return JSON with a brief factual reason FIRST and direction SECOND.\nACTUAL OBSERVATION:\n'+
                'UNTRIED OPEN EXIT COUNT: '+str(len(sets['UNTRIED_OPEN_EXITS']))+'\n'+
                'UNTRIED OPEN EXITS: '+(','.join(sets['UNTRIED_OPEN_EXITS']) or 'NONE')+'\n'+
                'ONCE USED OPEN EXITS: '+(','.join(sets['ONCE_USED_OPEN_EXITS']) or 'NONE')+'\n'+
                'ALREADY EXPLORED OPEN EXITS: '+(','.join(sets['ALREADY_EXPLORED_OPEN_EXITS']) or 'NONE')+'\n'+
                'OBSERVED PARENT EXIT: '+parent+'\n'+
                'ALLOWED EXIT LABELS: '+','.join(d for d,a in DIRECTION_TO_ACTION.items() if a in observation.allowed_actions)+'\n'+
                'CURRENT SENSORS: '+json.dumps(actual['SENSORS'])+'\n'+
                'MEMORY SIGNALS: '+json.dumps(observation.nav_memory.get('loop',{}))+'\n'+
                'DEAD END: '+str(actual['DEAD_END'])+'\n'+
                'RECENT OUTCOMES: '+json.dumps([{k:v for k,v in outcome.items() if k!='decision'} for outcome in observation.nav_memory.get('recent_outcomes',[])]))

class MemoryOllamaProvider(OllamaProvider):
    kind='gemma'
    def __init__(self):
        super().__init__()
        self.prompts=MemoryPrompt()
        self.reason_first=True
        self.last_generation=None

    async def decide(self,observation):
        allowed=[d for d,a in DIRECTION_TO_ACTION.items() if a in observation.allowed_actions]
        schema=dict(type='object',properties=dict(reason=dict(type='string',minLength=1,maxLength=240),
                    direction=dict(type='string',enum=allowed)),required=['reason','direction'],additionalProperties=False)
        payload=dict(model=self.model,stream=False,format=schema,prompt=self.prompts.build(observation),
                     options=dict(temperature=0,seed=42,num_ctx=4096,num_predict=140),keep_alive='10m')
        start=time.perf_counter()
        result=await asyncio.wait_for(asyncio.to_thread(api,self.url,'/api/generate',payload,self.timeout),self.timeout+1)
        raw=result.get('response','')
        self.last_generation=dict(raw_text=raw,decoding='real Gemma relative exit label; fixed actuator-name translation only')
        if not result.get('done') or result.get('done_reason')=='length':raise ValueError('Incomplete LLM output')
        value=json.loads(raw)
        if set(value)!={'reason','direction'} or value['direction'] not in allowed:raise ValueError('Invalid model exit label')
        action=DIRECTION_TO_ACTION[value['direction']]
        return json.dumps(dict(action=action,reason=value['reason'])),time.perf_counter()-start
