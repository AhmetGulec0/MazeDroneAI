import hashlib
import json
import struct
import sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'vendor/llama2c'))
import torch
import sentencepiece as spm
from model import ModelArgs,Transformer

folder=ROOT/'models/tinystories/original'
checkpoint=torch.load(folder/'stories260K.pt',map_location='cpu',weights_only=True)
print('CHECKPOINT KEYS',list(checkpoint))
print('MODEL ARGS',checkpoint['model_args'])
state={k.removeprefix('_orig_mod.'):v for k,v in checkpoint['model'].items()}
model=Transformer(ModelArgs(**checkpoint['model_args']))
model.load_state_dict(state,strict=True)
tokenizer=spm.SentencePieceProcessor(model_file=str(folder/'tok512.model'))
metadata=json.loads((ROOT/'results/phase3/huggingface-metadata.json').read_text(encoding='utf-8-sig'))
files={}
for p in folder.iterdir():
    actual=hashlib.sha256(p.read_bytes()).hexdigest()
    entry=next((x for x in metadata['siblings'] if x['rfilename']=='stories260K/'+p.name),{})
    expected=entry.get('lfs',{}).get('sha256')
    if expected and expected!=actual:
        raise ValueError('Registry checksum mismatch '+p.name)
    files[p.name]=dict(sha256=actual,registry_sha256=expected,bytes=p.stat().st_size)
result=dict(model_args=checkpoint['model_args'],parameters=sum(p.numel() for p in model.parameters()),
            vocab=tokenizer.vocab_size(),bos=tokenizer.bos_id(),eos=tokenizer.eos_id(),
            files=files,torch=torch.__version__,cuda_available=torch.cuda.is_available(),
            bin_header=struct.unpack('7i',(folder/'stories260K.bin').read_bytes()[:28]),
            tokenization={s:tokenizer.encode(s) for s in ['FRONT=BLOCKED LEFT=OPEN RIGHT=OPEN BACK=UNKNOWN','f0l1r1b? F0L1R0 P3 D0 C0 A=','FORWARD','LEFT','RIGHT','BACK','HOVER']})
(ROOT/'results/phase3/checkpoint-inspection.json').write_text(json.dumps(result,indent=2))
print(json.dumps(result,indent=2))
