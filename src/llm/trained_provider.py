"""Real checkpoint-backed LM provider; isolated from flight dependency versions."""
import asyncio
import hashlib
import json
import subprocess
import time
from pathlib import Path
from src.llm.navigation import LLMProvider
from src.navigation.protocol import encode,features,LABEL_TO_ACTION
ROOT=Path(__file__).resolve().parents[2]

class TinyStoriesProvider(LLMProvider):
    kind='tinystories'
    model='Fine-tuned TinyStories 260032'
    class Prompts:
        version='compact-v1-original-512-tokenizer'
        def build(self,observation):return encode(observation)
    def __init__(self,checkpoint=None):
        manifest=ROOT/'config/tinystories_active.json'
        if checkpoint is None:
            if not manifest.is_file():
                raise FileNotFoundError('No trained checkpoint selected. Run training and select_tinystories.py; no Gemma fallback.')
            selected=json.loads(manifest.read_text())
            checkpoint=ROOT/selected['checkpoint']
            self.expected=selected['sha256']
        else:self.expected=None
        self.checkpoint=Path(checkpoint)
        self.prompts=self.Prompts()
        self.process=None
        self.digest=None
        self.stderr=None
        self.last_generation=None

    async def verify(self):
        if not self.checkpoint.is_file():raise FileNotFoundError(str(self.checkpoint))
        self.digest=hashlib.sha256(self.checkpoint.read_bytes()).hexdigest()
        if self.expected and self.digest!=self.expected:raise ValueError('Trained checkpoint hash mismatch')
        python=Path.home()/'MazeDroneAI/training-venv/bin/python'
        self.stderr=(ROOT/'logs/tiny-worker.log').open('a')
        self.process=subprocess.Popen([str(python),str(ROOT/'scripts/tiny_worker.py'),str(self.checkpoint)],
                                      stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=self.stderr,text=True,bufsize=1)
        line=await asyncio.wait_for(asyncio.to_thread(self.process.stdout.readline),20)
        info=json.loads(line)
        if not info.get('ready') or info['sha256']!=self.digest:raise ValueError('Worker checkpoint mismatch')
        self.info=info

    async def decide(self,observation):
        if self.process is None or self.process.poll() is not None:raise RuntimeError('TinyStories worker unavailable; no fallback')
        start=time.perf_counter()
        self.process.stdin.write(json.dumps(dict(prompt=encode(observation),allowed=features(observation)['a']))+'\n')
        self.process.stdin.flush()
        response=json.loads(await asyncio.wait_for(asyncio.to_thread(self.process.stdout.readline),10))
        self.last_generation=response.get('generation')
        if 'error' in response:raise ValueError(response['error'])
        label=response['label']
        if label not in features(observation)['a'] or label not in LABEL_TO_ACTION:raise ValueError('Invalid generated label')
        self.last_generation=response['generation']
        return json.dumps(dict(action=LABEL_TO_ACTION[label],reason='Autoregressive TinyStories output: '+label)),time.perf_counter()-start

    async def close(self):
        if self.process:
            self.process.stdin.close()
            try:await asyncio.wait_for(asyncio.to_thread(self.process.wait),3)
            except asyncio.TimeoutError:
                self.process.terminate()
                try:await asyncio.wait_for(asyncio.to_thread(self.process.wait),3)
                except asyncio.TimeoutError:self.process.kill()
        if self.stderr:self.stderr.close()
