"""Explicit classical comparator and observable-state dataset teacher. Never a fallback."""
import json
import time
from src.llm.navigation import LLMProvider
from src.navigation.protocol import LABELS,LABEL_TO_ACTION,features

def teacher_v1(f):
    allowed=set(f['a'])
    opened=[(i,int(f['v'][i])) for i in range(4) if f['e'][i]=='1' and LABELS[i] in allowed]
    # A rear corridor can only be scanned through a turn, not translated into blindly.
    if not opened:
        return 'B' if 'B' in allowed else 'H'
    fresh=[i for i,mark in opened if mark==0]
    if fresh:
        return LABELS[fresh[0]]
    parent=f['p']
    if parent in allowed and parent in LABELS[:4]:
        i=LABELS.index(parent)
        if f['e'][i]=='1':
            return parent
    return LABELS[min(opened,key=lambda pair:(pair[1],pair[0]))[0]]

def teacher(f):
    """Trémaux marks: close a once-used edge before reusing a twice-used parent."""
    allowed=set(f['a'])
    opened=[i for i in range(4) if f['e'][i]=='1' and LABELS[i] in allowed]
    fresh=[i for i in opened if f['v'][i]=='0']
    if fresh:return LABELS[fresh[0]]
    once=[i for i in opened if f['v'][i]=='1']
    parent=f['p']
    if parent in LABELS[:4] and LABELS.index(parent) in once:return parent
    if once:return LABELS[once[0]]
    unknown=[i for i in range(1,4) if f['e'][i]=='?' and LABELS[i] in allowed]
    if unknown:return LABELS[unknown[0]]
    if opened:return LABELS[min(opened,key=lambda i:(int(f['v'][i]),i))]
    return 'B' if 'B' in allowed else 'H'

class ClassicalProvider(LLMProvider):
    model='Classical Baseline (observable Tremaux/DFS)'
    digest=None
    kind='classical'
    class Prompts:
        version='classical-observable-v2'
        def build(self,observation):
            return json.dumps(features(observation))
    def __init__(self):
        self.prompts=self.Prompts()
    async def verify(self):
        return
    async def decide(self,observation):
        start=time.perf_counter()
        label=teacher(features(observation))
        return json.dumps(dict(action=LABEL_TO_ACTION[label],reason='Explicit classical comparator, not an LLM.')),time.perf_counter()-start
