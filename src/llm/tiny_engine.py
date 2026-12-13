"""Original llama2.c PyTorch architecture + original SentencePiece tokenizer."""
import hashlib
import sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'vendor/llama2c'))
import torch
import sentencepiece as spm
from model import ModelArgs,Transformer
from src.navigation.protocol import LABELS

class TinyEngine:
    def __init__(self,checkpoint,threads=1):
        torch.set_num_threads(threads)
        self.path=Path(checkpoint)
        if not self.path.is_file():
            raise FileNotFoundError('TinyStories checkpoint missing: '+str(self.path))
        self.digest=hashlib.sha256(self.path.read_bytes()).hexdigest()
        ckpt=torch.load(self.path,map_location='cpu',weights_only=True)
        self.args=ckpt['model_args']
        self.model=Transformer(ModelArgs(**self.args))
        self.model.load_state_dict({k.removeprefix('_orig_mod.'):v for k,v in ckpt['model'].items()},strict=True)
        self.model.eval()
        self.tokenizer=spm.SentencePieceProcessor(model_file=str(ROOT/'models/tinystories/original/tok512.model'))
        assert self.tokenizer.vocab_size()==self.args['vocab_size']==512
        self.paths={s:self.tokenizer.encode(s)+[self.tokenizer.eos_id()] for s in LABELS}
        self.last_generation=None

    def prefix(self,prompt):
        ids=[self.tokenizer.bos_id()]+self.tokenizer.encode(prompt)
        if len(ids)+8>self.args['max_seq_len']:
            raise ValueError('Compact prompt exceeds checkpoint context')
        return ids

    @torch.inference_mode()
    def generate_batch(self,prompts,allowed,constrained=True,max_new=8):
        prefixes=[self.prefix(p) for p in prompts]
        lengths=[len(p) for p in prefixes]
        x=torch.zeros((len(prompts),max(lengths)+max_new),dtype=torch.long)
        for i,p in enumerate(prefixes):
            x[i,:len(p)]=torch.tensor(p)
        generated=[[] for _ in prefixes]
        done=[False]*len(prompts)
        for step in range(max_new):
            width=max(lengths)
            logits=self.model(x[:,:width],torch.full_like(x[:,:width],-1))
            for i in range(len(prompts)):
                if done[i]:
                    continue
                scores=logits[i,lengths[i]-1]
                if constrained:
                    valid={path[len(generated[i])] for label,path in self.paths.items()
                           if label in allowed[i] and path[:len(generated[i])]==generated[i] and len(path)>len(generated[i])}
                    if not valid:
                        raise ValueError('No valid autoregressive action continuation')
                    token=max(sorted(valid),key=lambda t:scores[t].item())
                else:
                    token=int(scores.argmax())
                x[i,lengths[i]]=token
                lengths[i]+=1
                generated[i].append(token)
                done[i]=token==self.tokenizer.eos_id()
            if all(done):
                break
        outputs=[self.tokenizer.decode([t for t in ids if t!=self.tokenizer.eos_id()]).strip() for ids in generated]
        return outputs,generated

    def generate(self,prompt,allowed):
        outputs,tokens=self.generate_batch([prompt],[allowed])
        raw=outputs[0]
        self.last_generation=dict(raw_text=raw,token_ids=tokens[0],decoding='autoregressive trie constrained by allowed action token sequences; choice uses LM logits')
        if raw not in allowed:
            raise ValueError('Invalid generated action '+raw)
        return raw
