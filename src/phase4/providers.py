"""Explicit providers only; no runtime teacher fallback."""
import json
import asyncio
import time
from pathlib import Path
from src.llm.factory import make_provider as original_factory
from src.llm.trained_provider import TinyStoriesProvider
from src.llm.advanced import MemoryPrompt
from src.navigation.protocol import features,LABEL_TO_ACTION
from src.phase4.protocol import encode,VERSION
ROOT=Path(__file__).resolve().parents[2]

class EvidencePrompt(MemoryPrompt):
    version='phase4-observed-exits-and-range-evidence-v1'
    def build(self,observation):
        return super().build(observation)+'\nLOCAL SENSOR EVIDENCE (not a map): '+json.dumps(observation.nav_memory.get('sensor_evidence',{}))+\
            '\nRANGE_LIMIT is a known lower bound from the calibrated Gazebo no-hit signal. Only the next bounded 4 m move is certified. UNKNOWN/INVALID/OUTSIDE_FOV never means clear. Select the relative exit yourself.'

class Phase4Tiny(TinyStoriesProvider):
    class Prompts:
        version=VERSION
        def build(self,observation):return encode(observation)
    async def decide(self,observation):
        if self.process is None or self.process.poll() is not None:raise RuntimeError('TinyStories worker unavailable; no fallback')
        start=time.perf_counter();allowed=features(observation)['a']
        self.process.stdin.write(json.dumps(dict(prompt=self.prompts.build(observation),allowed=allowed))+'\n');self.process.stdin.flush()
        response=json.loads(await asyncio.wait_for(asyncio.to_thread(self.process.stdout.readline),10))
        self.last_generation=response.get('generation')
        if 'error' in response:raise ValueError(response['error'])
        label=response['label']
        if label not in allowed or label not in LABEL_TO_ACTION:raise ValueError('Invalid generated label')
        return json.dumps(dict(action=LABEL_TO_ACTION[label],reason='Autoregressive TinyStories output: '+label)),time.perf_counter()-start

def make_provider(model,checkpoint=None):
    if model=='tinystories':
        manifest=ROOT/'config/phase4/tinystories_active.json'
        selected=json.loads(manifest.read_text()) if manifest.exists() else json.loads((ROOT/'config/tinystories_active.json').read_text())
        known=checkpoint is None
        if checkpoint is not None:
            for file in [manifest,ROOT/'config/tinystories_active.json',*sorted((ROOT/'config/phase4').glob('tinystories_v*.json'))]:
                if file.exists():
                    candidate=json.loads(file.read_text())
                    if Path(checkpoint).resolve()==(ROOT/candidate['checkpoint']).resolve():selected=candidate;known=True;break
        cls=Phase4Tiny if known and selected.get('protocol')==VERSION else TinyStoriesProvider
        provider=cls(checkpoint or ROOT/selected['checkpoint'])
        if known:provider.expected=selected['sha256']
        return provider
    provider=original_factory(model)
    if model=='gemma':provider.prompts=EvidencePrompt()
    return provider
