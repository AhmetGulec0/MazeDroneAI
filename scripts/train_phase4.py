"""Bounded versioned warm starts; prior weights and all old results remain immutable."""
import csv,hashlib,json,random,resource,sys,time
import math
from datetime import datetime,timezone
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import torch
from scripts.train_tinystories import tensors,evaluate
from src.llm.tiny_engine import TinyEngine
ROOT=Path(__file__).resolve().parents[1]

def main(dataset_version="v3",steps=400,seed=45,source_manifest="config/tinystories_active.json"):
    random.seed(seed);torch.manual_seed(seed)
    active=json.loads((ROOT/source_manifest).read_text())
    input_protocol='phase4-edge-marks-parent-allowed-v4' if dataset_version in ('v4','v5') else active['protocol']
    data=ROOT/f'data/phase4/{dataset_version}';rows={s:[json.loads(l) for l in (data/f'{s}.jsonl').read_text().splitlines()] for s in ('train','validation','test')}
    run=datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S')+f'_{dataset_version}_warmstart_seed{seed}'
    out=ROOT/'results/phase4/training'/run;out.mkdir(parents=True)
    weights=ROOT/'models/tinystories/phase4-runs'/run;weights.mkdir(parents=True)
    engine=TinyEngine(ROOT/active['checkpoint'],threads=4);start=time.perf_counter()
    assert engine.digest==active['sha256']
    baseline=dict(stage='baseline',dataset_version=dataset_version,seed=seed,input_protocol=input_protocol,checkpoint=active['checkpoint'],checkpoint_sha256=engine.digest,
                  validation=evaluate(engine,rows['validation']),test=evaluate(engine,rows['test']))
    baseout=out.with_name(run+'_baseline');baseout.mkdir()
    (baseout/'metrics.json').write_text(json.dumps(baseline,indent=2));print('BASELINE',json.dumps(baseline),flush=True)
    optimizer=torch.optim.AdamW(engine.model.parameters(),lr=.0001 if dataset_version=='v5' else .0003,weight_decay=.01)
    sample=rows['validation'] if dataset_version in ('v4','v5') else random.Random(714).sample(rows['validation'],600);history=[];best=(-1,-1)
    curriculum=[r for r in rows['train'] if r.get('source')=='ABSTRACT_OBSERVABLE_MEMORY_CURRICULUM']
    topology=[r for r in rows['train'] if r.get('source')!='ABSTRACT_OBSERVABLE_MEMORY_CURRICULUM']
    random.shuffle(curriculum);cursor=0
    for step in range(1,steps+1):
        if dataset_version=='v5':
            rate=.00002+.00008*(1+math.cos(math.pi*(step-1)/max(1,steps-1)))/2
            for group in optimizer.param_groups:group['lr']=rate
            chosen=[curriculum[(cursor+i)%len(curriculum)] for i in range(32)];cursor+=32
            batch=chosen+random.sample(topology,32)
        else:batch=random.sample(rows['train'],64)
        engine.model.train();X,Y=tensors(engine,batch);engine.model(X,Y);loss=engine.model.last_loss
        optimizer.zero_grad(set_to_none=True);loss.backward();torch.nn.utils.clip_grad_norm_(engine.model.parameters(),1);optimizer.step()
        if step%50==0:
            m=evaluate(engine,sample)
            with torch.inference_mode():VX,VY=tensors(engine,sample[:64]);engine.model(VX,VY);vl=float(engine.model.last_loss)
            row=dict(step=step,train_loss=float(loss.detach()),validation_loss=vl,accuracy=m['accuracy'],macro_f1=m['macro_f1'],seconds=time.perf_counter()-start)
            history.append(row);print(json.dumps(row),flush=True)
            with (out/'history.csv').open('w',newline='') as f:
                w=csv.DictWriter(f,fieldnames=list(row));w.writeheader();w.writerows(history)
            score=(m['accuracy'],m['macro_f1'],-vl)
            if score>best:
                best=score
                torch.save(dict(model=engine.model.state_dict(),model_args=engine.args,seed=seed,source_sha256=active['sha256'],step=step,
                                dataset_version=dataset_version,protocol=input_protocol,dataset_sha256=hashlib.sha256((data/'manifest.json').read_bytes()).hexdigest()),weights/'best.pt')
            (out/'progress.json').write_text(json.dumps(row,indent=2))
    final=TinyEngine(weights/'best.pt',threads=4)
    result=dict(run_id=run,stage='warmstart',dataset_version=dataset_version,seed=seed,steps=steps,batch=64,learning_rate=.0001 if dataset_version=='v5' else .0003,optimizer='AdamW',
                sampler='32 cyclic generic curriculum + 32 topology rows; cosine LR to 0.00002' if dataset_version=='v5' else 'uniform random',
                device='cpu',parameters=260032,protocol=input_protocol,source_checkpoint_sha256=active['sha256'],checkpoint=(weights/'best.pt').relative_to(ROOT).as_posix(),
                checkpoint_sha256=final.digest,checkpoint_bytes=(weights/'best.pt').stat().st_size,validation=evaluate(final,rows['validation']),
                test=evaluate(final,rows['test']),seconds=time.perf_counter()-start,peak_rss_mib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024)
    (out/'metrics.json').write_text(json.dumps(result,indent=2));print('FINAL',json.dumps(result),flush=True)
    # Publish Phase4-only manifest only on full independent validation improvement.
    floor=.9975 if dataset_version=='v5' else .995 if dataset_version=='v4' else 0
    if result['validation']['accuracy']>baseline['validation']['accuracy'] and result['validation']['accuracy']>=floor:
        target=ROOT/'config/phase4/tinystories_active.json';target.parent.mkdir(exist_ok=True)
        target.write_text(json.dumps(dict(checkpoint=result['checkpoint'],sha256=final.digest,seed=seed,dataset_version=dataset_version,
            selection='validation only; prior manifests preserved',validation_accuracy=result['validation']['accuracy'],protocol=input_protocol),indent=2))
if __name__=='__main__':
    import argparse
    parser=argparse.ArgumentParser();parser.add_argument('--v4',action='store_true');parser.add_argument('--v5',action='store_true');args=parser.parse_args()
    if args.v5:main('v5',400,47,'config/phase4/tinystories_v4.json')
    elif args.v4:main('v4',600,46,'config/phase4/tinystories_v3.json')
    else:main()
