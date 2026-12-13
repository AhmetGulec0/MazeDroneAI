"""Compact tokenizer-compatible observation serialization; no action selection."""
from src.memory.topology import RELATIVE
LABELS=('F','L','R','B','H')
ACTION_TO_LABEL=dict(zip([a for a,_ in RELATIVE]+['HOVER'],LABELS))
LABEL_TO_ACTION={v:k for k,v in ACTION_TO_LABEL.items()}

def features(observation):
    def state(v):
        return '?' if v is None else ('1' if v>4.85 else '0')
    sensor=''.join(state(observation.sectors.get(k)) for k in ('front_m','left_m','right_m','back_m'))
    memory=observation.nav_memory
    exits=memory.get('exits',{})
    states=''.join({'OPEN':'1','BLOCKED':'0','UNKNOWN':'?'}.get(exits.get(a,{}).get('state'),'?' ) for a,_ in RELATIVE)
    marks=''.join(str(min(2,exits.get(a,{}).get('traversals',observation.candidate_visits.get(a,0)))) for a,_ in RELATIVE)
    if not exits:
        states=sensor
    loop=memory.get('loop',{})
    parent=ACTION_TO_LABEL.get(memory.get('parent_action'),'-')
    previous=ACTION_TO_LABEL.get(observation.recent_actions[-1],'-') if observation.recent_actions else '-'
    return dict(s=sensor,e=states,v=marks,p=parent,d=int(memory.get('dead_end',False)),
                c=int(loop.get('spinning',False) or loop.get('pingpong',False) or loop.get('repeated_heading',0)>2),
                h=previous,a=''.join(label for label in LABELS if LABEL_TO_ACTION[label] in observation.allowed_actions))

def serialize(f):
    return 's'+f['s']+' e'+f['e']+' v'+f['v']+' p'+f['p']+' d'+str(f['d'])+' c'+str(f['c'])+' h'+f['h']+' a'+f['a']+' ='

def encode(observation):
    return serialize(features(observation))
