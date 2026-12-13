"""Actual autoregressive full-parameter fine-tuning of the original 260032-parameter LM."""
import argparse
import csv
import hashlib
import json
import math
import random
import resource
import sys
import time
from datetime import datetime,timezone
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import torch
from src.llm.tiny_engine import TinyEngine
from src.navigation.protocol import LABELS
ROOT=Path(__file__).resolve().parents[1]

def load(split):
    return [json.loads(x) for x in (ROOT/f'data/phase3/v2/{split}.jsonl').read_text().splitlines()]

def classification(labels,predictions):
    matrix=[[0]*5 for _ in LABELS]
    invalid=0
    invalid_by_class=[0]*5
    for a,b in zip(labels,predictions):
        if b not in LABELS:
            invalid+=1
            invalid_by_class[LABELS.index(a)]+=1
        else:
            matrix[LABELS.index(a)][LABELS.index(b)]+=1
    f1=[]
    for k in range(5):
        tp=matrix[k][k];fp=sum(matrix[i][k] for i in range(5) if i!=k)
        fn=sum(matrix[k][j] for j in range(5) if j!=k)+invalid_by_class[k]
        f1.append(2*tp/(2*tp+fp+fn) if 2*tp+fp+fn else 0)
    # Invalid outputs count as wrong; confusion matrix receives an explicit invalid column separately.
    return dict(accuracy=sum(a==b for a,b in zip(labels,predictions))/len(labels),macro_f1=sum(f1)/5,
                confusion_matrix=matrix,invalid_by_class=invalid_by_class,labels=list(LABELS),invalid_rate=invalid/len(labels),samples=len(labels))

def evaluate(engine,rows,unconstrained=False):
    engine.model.eval();pred=[];start=time.perf_counter()
    for i in range(0,len(rows),64):
        batch=rows[i:i+64]
        raw,_=engine.generate_batch([r['prompt'] for r in batch],[set(r['features']['a']) for r in batch],not unconstrained)
        pred+=raw
    result=classification([r['label'] for r in rows],pred)
    result['seconds']=time.perf_counter()-start
    return result

def tensors(engine,rows):
    x=[];y=[]
    for r in rows:
        prefix=engine.prefix(r['prompt'])
        sequence=prefix+engine.paths[r['label']]
        xx=sequence[:-1];yy=sequence[1:]
        yy[:len(prefix)-1]=[-1]*(len(prefix)-1)
        x.append(xx);y.append(yy)
    width=max(map(len,x))
    X=torch.zeros((len(rows),width),dtype=torch.long)
    Y=torch.full((len(rows),width),-1,dtype=torch.long)
    for i,(xx,yy) in enumerate(zip(x,y)):
        X[i,:len(xx)]=torch.tensor(xx);Y[i,:len(yy)]=torch.tensor(yy)
    return X,Y

def main():
    p=argparse.ArgumentParser();p.add_argument('--steps',type=int,default=1200);p.add_argument('--seed',type=int,default=42)
    p.add_argument('--stage',choices=['baseline','pilot','full'],default='pilot');p.add_argument('--batch',type=int,default=64)
    args=p.parse_args();torch.manual_seed(args.seed);random.seed(args.seed)
    engine=TinyEngine(ROOT/'models/tinystories/original/stories260K.pt',threads=4)
    train,val,test=load('train'),load('validation'),load('test')
    run=datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S')+f'_{args.stage}_seed{args.seed}'
    output=ROOT/'results/phase3/training'/run;output.mkdir(parents=True)
    weights=ROOT/'models/tinystories/runs'/run;weights.mkdir(parents=True)
    start=time.perf_counter()
    print('RUN',run,flush=True)
    if args.stage=='baseline':
        result=dict(stage='baseline',dataset_version='v2',seed=args.seed,validation=evaluate(engine,val),test=evaluate(engine,test),
                    unconstrained_test=evaluate(engine,test,True),parameters=sum(p.numel() for p in engine.model.parameters()))
        result['seconds']=time.perf_counter()-start
        (output/'metrics.json').write_text(json.dumps(result,indent=2));print(json.dumps(result),flush=True);return
    optimizer=torch.optim.AdamW(engine.model.parameters(),lr=.001,weight_decay=.01)
    best=-1;patience=0;history=[]
    val_sample=random.Random(712).sample(val,600)
    for step in range(1,args.steps+1):
        engine.model.train()
        batch=random.sample(train,args.batch)
        X,Y=tensors(engine,batch)
        engine.model(X,Y);loss=engine.model.last_loss
        optimizer.zero_grad(set_to_none=True);loss.backward()
        torch.nn.utils.clip_grad_norm_(engine.model.parameters(),1)
        optimizer.step()
        if step%50==0 or step==args.steps:
            metric=evaluate(engine,val_sample)
            with torch.inference_mode():
                VX,VY=tensors(engine,val_sample[:64]);engine.model(VX,VY);val_loss=float(engine.model.last_loss)
            row=dict(step=step,train_loss=float(loss),validation_loss=val_loss,accuracy=metric['accuracy'],macro_f1=metric['macro_f1'],seconds=time.perf_counter()-start)
            history.append(row);print(json.dumps(row),flush=True)
            if metric['accuracy']>best:
                best=metric['accuracy'];patience=0
                torch.save(dict(model=engine.model.state_dict(),model_args=engine.args,seed=args.seed,
                                source_sha256=engine.digest,step=step,protocol='compact-v1-original-512-tokenizer',
                                dataset_version='v2',dataset_sha256=hashlib.sha256((ROOT/'data/phase3/v2/manifest.json').read_bytes()).hexdigest()),weights/'best.pt')
            else:patience+=1
            if args.stage=='full' and patience>=8:
                print('EARLY_STOP validation accuracy did not improve for 8 evaluations',flush=True);break
    trained=TinyEngine(weights/'best.pt',threads=4)
    result=dict(run_id=run,dataset_version='v2',stage=args.stage,seed=args.seed,steps=step,batch=args.batch,learning_rate=.001,
                weight_decay=.01,optimizer='AdamW',device='cpu',vram_training_bytes=0,
                parameters=sum(p.numel() for p in trained.model.parameters()),checkpoint=str((weights/'best.pt').relative_to(ROOT)),
                checkpoint_sha256=trained.digest,checkpoint_bytes=(weights/'best.pt').stat().st_size,
                validation=evaluate(trained,val),test=evaluate(trained,test) if args.stage=='full' else None,
                unconstrained_test=evaluate(trained,test,True) if args.stage=='full' else None,
                seconds=time.perf_counter()-start,peak_rss_mib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024)
    (output/'metrics.json').write_text(json.dumps(result,indent=2))
    with (output/'history.csv').open('w',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=list(history[0]));writer.writeheader();writer.writerows(history)
    print(json.dumps(result),flush=True)

if __name__=='__main__':main()
