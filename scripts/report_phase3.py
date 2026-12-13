"""Rebuild Phase 3 tables and scientific figures from measured evidence only."""
import csv
import json
import math
import statistics
import sys
import xml.etree.ElementTree as ET
from collections import defaultdict
from datetime import datetime,timezone
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from src.llm.factory import make_provider
from src.navigation.phase3 import MemoryMission
BASE=ROOT/'results/phase3'

def read(path):return json.loads(path.read_text(encoding='utf-8-sig'))
def mean(values):
    values=[v for v in values if v is not None]
    return statistics.mean(values) if values else None
def fmt(value):
    if value is None:return 'NOT MEASURED'
    return f'{value:.3e}' if 0<abs(value)<.001 else f'{value:.3f}'
def percentile(values,q=.95):return sorted(values)[math.ceil(q*len(values))-1] if values else None
def table(headers,rows):
    return '| '+' | '.join(headers)+' |\n|'+ '|'.join(['---']*len(headers))+'|\n'+''.join('| '+' | '.join(str(c).replace('|','/') for c in row)+' |\n' for row in rows)
def checks(name):
    path=BASE/name
    if not path.exists():return 'NOT MEASURED'
    suites=list(ET.parse(path).getroot().iter('testsuite'))
    n=sum(int(s.get('tests',0)) for s in suites)
    skip=sum(int(s.get('skipped',0)) for s in suites)
    failed=sum(int(s.get('failures',0))+int(s.get('errors',0)) for s in suites)
    return f'{n-skip-failed} geçti, {failed} hata, {skip} atlandı'

def failure(summary):
    if summary['result']=='COMPLETED':return 'YOK'
    if (summary.get('collision_events') or 0)>0:return 'Çarpışma'
    error=(summary.get('error') or '').lower()
    if 'loop' in error or 'repeated location' in error:return 'Döngü'
    if 'mission timeout' in error:return 'Görev zaman aşımı'
    if 'telemetry' in error or 'connection' in error:return 'Telemetri kaybı'
    if 'lidar' in error or 'sector became unknown' in error:return 'Sensör hatası'
    if 'timeout' in error:return 'LLM zaman aşımı'
    if 'heading' in error or 'position' in error:return 'Konum hatası'
    if 'safety' in error or 'wall distance' in error or 'unsafe' in error:return 'Güvenlik vetosu'
    return 'Diğer'

def flights():
    rows=[]
    frozen=read(ROOT/'config/phase3_final_runtime.json')['signature'] if (ROOT/'config/phase3_final_runtime.json').exists() else None
    for path in sorted((BASE/'flights').glob('*/summary.json')):
        summary=read(path)
        events=[json.loads(x) for x in (path.parent/'events.jsonl').read_text().splitlines()]
        decisions=[e for e in events if e['kind'] in ('llm_raw','baseline_raw')]
        rejected=[e for e in events if e['kind']=='rejected']
        versions=sorted({e['prompt_version'] for e in events if e['kind']=='model'})
        flags=[any(bool(v) for k,v in e['context']['loop'].items() if k!='repeated_heading') or e['context']['loop'].get('repeated_heading',0)>2 for e in events if e['kind']=='memory']
        veto=lambda e:e.get('error_type')=='SafetyViolation' or 'not an allowed navigation action' in e.get('error','')
        generation_errors=[e for e in events if e['kind']=='llm_error']
        invalid=sum(e.get('error_type')=='ValueError' and not veto(e) for e in rejected+generation_errors)
        row={**summary,'prompt_versions':versions,'failure_class':failure(summary),
             'invalid_outputs':invalid,'invalid_output_rate':invalid/(len(decisions)+len(generation_errors)) if decisions or generation_errors else None,
             'model_error_requests':len(generation_errors),
             'safety_vetoes':sum(veto(e) for e in rejected),
             'startup_hold_verified':any(e['kind']=='startup_hold_verified' for e in events),
             'startup_recovery_vetoes':int('Startup position drift exceeds' in (summary.get('error') or '')),
             'cohort':'FROZEN_FINAL_SOURCE' if summary.get('runtime_signature')==frozen and frozen else 'DEVELOPMENT_OR_HISTORICAL_SOURCE',
             'loop_episodes':sum(flag and (i==0 or not flags[i-1]) for i,flag in enumerate(flags)),
             'front_unknown_observations':sum(e['observation']['sectors']['front_m'] is None for e in decisions),
             'decision_count':len(decisions),'latencies':[e['latency_s'] for e in decisions],
             'loop_observations':sum(any(bool(v) for k,v in e['context']['loop'].items() if k!='repeated_heading') for e in events if e['kind']=='memory'),
             'worker_peak_rss_mib':max([e.get('generated',{}).get('process_peak_rss_mib',0) for e in decisions if isinstance(e.get('generated'),dict)] or [0]) or None,
             'minimum_setpoints_during_decision':min([e['setpoints_during_llm'] for e in decisions] or [0])}
        if summary['mission_id']=='20261210T122828801816_navigate':
            row['failure_class']='Yanlış yön kararı / Diğer'
            row['annotation']='İlk entegrasyon: eğitim/çalışma izinli küme sırası farklıydı; tanı sonrası güvenli durduruldu. Ham hata korunur.'
        if summary['mission_id']=='20261210T165128188813_navigate':
            row['failure_class']='Konum hatası / Döngü'
            row['annotation']='Heading-only startup held an approximately 0.9 m drifted position; fixed 4 m steps reached a blocked clearance state. Diagnostic stop and landing; raw error preserved.'
        if summary['model_mode']=='classical':
            row['checkpoint_raw']=summary.get('checkpoint')
            row['checkpoint']=None
        rows.append(row)
    return rows

def plots(rows,training,selected):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    import numpy as np
    dest=BASE/'figures';dest.mkdir(exist_ok=True)
    fig,axes=plt.subplots(1,2,figsize=(11,4))
    for metric in training:
        history=ROOT/'results/phase3/training'/metric['run_id']/'history.csv'
        points=list(csv.DictReader(history.open()))
        steps=[int(p['step']) for p in points]
        axes[0].plot(steps,[float(p['train_loss']) for p in points],label=f"seed {metric['seed']} train")
        axes[0].plot(steps,[float(p['validation_loss']) for p in points],linestyle='--',label=f"seed {metric['seed']} val")
        axes[1].plot(steps,[float(p['accuracy']) for p in points],label=f"seed {metric['seed']}")
    axes[0].set(xlabel='Optimizer step',ylabel='Action + EOS cross entropy',title='Real CPU autoregressive fine-tuning, v2')
    axes[1].set(xlabel='Optimizer step',ylabel='Validation accuracy (600 fixed samples)',ylim=(.7,1.01))
    for ax in axes:ax.grid(alpha=.2);ax.legend(fontsize=7)
    fig.tight_layout();fig.savefig(dest/'training-v2.png',dpi=160);plt.close(fig)
    matrix=np.array(selected['test']['confusion_matrix'])
    fig,ax=plt.subplots(figsize=(5,4));im=ax.imshow(matrix,cmap='Blues')
    for i in range(5):
        for j in range(5):ax.text(j,i,str(matrix[i,j]),ha='center',va='center',color='white' if matrix[i,j]>300 else 'black')
    ax.set(xticks=range(5),yticks=range(5),xticklabels=selected['test']['labels'],yticklabels=selected['test']['labels'],
           xlabel='Generated action',ylabel='Teacher target',title='Synthetic unseen-topology test, n=3000')
    fig.colorbar(im,ax=ax);fig.tight_layout();fig.savefig(dest/'confusion-v2.png',dpi=160);plt.close(fig)
    colors=dict(gemma='#2171b5',tinystories='#d95f02',classical='#238b45')
    fig,axes=plt.subplots(1,3,figsize=(15,5))
    for ax,maze in zip(axes,['easy','medium','hard']):
        config=read(ROOT/f'config/mazes/{maze}.json')
        # World geometry is used ONLY by this offline plotting script, never by a provider.
        cells=config['cells'];ax.scatter([p[0]*4 for p in cells],[p[1]*4 for p in cells],marker='s',s=105,c='#eeeeee',zorder=0)
        for row in rows:
            if row['maze']!=maze:continue
            data=list(csv.DictReader((BASE/'flights'/row['mission_id']/'telemetry.csv').open()))
            ax.plot([float(p['east']) for p in data],[float(p['north']) for p in data],color=colors[row['model_mode']],
                    alpha=.65,linewidth=1,linestyle='-' if row['result']=='COMPLETED' else '--')
        ax.scatter(*config['goal_world'],marker='*',s=130,c='red',label='Goal (evaluation only)')
        ax.set(title=f'{maze}: REAL SITL telemetry',xlabel='East (m)',ylabel='North (m)',aspect='equal');ax.grid(alpha=.2)
    from matplotlib.lines import Line2D
    fig.legend(handles=[Line2D([0],[0],color=color,label=name) for name,color in colors.items()],loc='lower center',ncol=3)
    fig.tight_layout(rect=(0,.05,1,1));fig.savefig(dest/'real-telemetry-extents.png',dpi=170)
    for ax,maze in zip(axes,['easy','medium','hard']):
        cells=read(ROOT/f'config/mazes/{maze}.json')['cells']
        xmin,xmax=min(p[0]*4 for p in cells)-3,max(p[0]*4 for p in cells)+3
        ymin,ymax=min(p[1]*4 for p in cells)-3,max(p[1]*4 for p in cells)+3
        outside=0
        for line in ax.lines:
            x,y=np.asarray(line.get_xdata()),np.asarray(line.get_ydata())
            inside=(x>=xmin)&(x<=xmax)&(y>=ymin)&(y<=ymax)
            outside+=int((~inside).sum())
            line.set_data(np.where(inside,x,np.nan),np.where(inside,y,np.nan))
        ax.set(xlim=(xmin,xmax),ylim=(ymin,ymax),title=f'{maze}: maze view of recorded estimates')
        if outside:ax.text(.02,.02,f'{outside} estimates outside view; full extents saved separately',transform=ax.transAxes,fontsize=6)
    fig.tight_layout(rect=(0,.05,1,1));fig.savefig(dest/'real-trajectories.png',dpi=170);plt.close(fig)
    fig,axes=plt.subplots(2,3,figsize=(12,7),sharey=True)
    for row_index,cohort in enumerate(('DEVELOPMENT_OR_HISTORICAL_SOURCE','FROZEN_FINAL_SOURCE')):
        for ax,maze in zip(axes[row_index],['easy','medium','hard']):
            for x,model in enumerate(colors):
                items=[r for r in rows if r['model_mode']==model and r['maze']==maze and r['cohort']==cohort]
                good=sum(r['result']=='COMPLETED' for r in items)
                ax.bar(x,good/len(items) if items else 0,color=colors[model],alpha=.8)
                ax.text(x,(good/len(items) if items else 0)+.04,f'{good}/{len(items)}' if items else 'NOT\nMEASURED',ha='center',fontsize=8)
            ax.set(xticks=range(3),xticklabels=list(colors),ylim=(0,1.2),title=maze,ylabel='Success fraction');ax.grid(axis='y',alpha=.2)
            if maze=='easy':ax.text(-.25,.5,'Historical / development' if row_index==0 else 'Frozen source only',rotation=90,transform=ax.transAxes,va='center')
    fig.suptitle('REAL SITL attempts: source cohorts kept separate, failures included')
    fig.tight_layout();fig.savefig(dest/'model-comparison.png',dpi=160);plt.close(fig)
    fig,ax=plt.subplots(figsize=(10,4));labels=[];values=[];p95s=[];barcolors=[]
    for cohort in ('DEVELOPMENT_OR_HISTORICAL_SOURCE','FROZEN_FINAL_SOURCE'):
        for model,color in colors.items():
            latency=[v for r in rows if r['model_mode']==model and r['cohort']==cohort for v in r['latencies']]
            if latency:labels.append(('Historical' if cohort.startswith('DEVELOPMENT') else 'Frozen')+'\n'+model);values.append(mean(latency));p95s.append(percentile(latency));barcolors.append(color)
    ax.bar(range(len(labels)),values,color=barcolors,alpha=.75,label='Mean completed response')
    ax.scatter(range(len(labels)),p95s,c='black',marker='_',s=150,label='p95 completed response')
    ax.set(xticks=range(len(labels)),xticklabels=labels,yscale='log',ylabel='Seconds (log scale)',title='REAL SITL decision latency; classical is not an LLM')
    ax.grid(axis='y',alpha=.2);ax.legend();fig.tight_layout();fig.savefig(dest/'decision-latency.png',dpi=160);plt.close(fig)

def main():
    rows=flights()
    (BASE/'flight-analysis.jsonl').write_text(''.join(json.dumps(r,ensure_ascii=False)+'\n' for r in rows))
    fields=['mission_id','model_mode','maze','result','failure_class','duration_s','distance_m','decision_count',
            'decision_mean_s','decision_p95_s','collision_events','safety_vetoes','rejected_decisions','revisits',
            'minimum_obstacle_m','invalid_output_rate','worker_peak_rss_mib','cohort','runtime_signature','loop_episodes','front_unknown_observations']
    with (BASE/'flight-analysis.csv').open('w',newline='') as file:
        writer=csv.DictWriter(file,fieldnames=fields,extrasaction='ignore');writer.writeheader();writer.writerows(rows)
    metric_paths=sorted((BASE/'training').glob('*/metrics.json'))
    metrics=[read(p) for p in metric_paths]
    training_rows=[];history_rows=[]
    for path,m in zip(metric_paths,metrics):
        training_rows.append(dict(run_id=path.parent.name,dataset_version_recorded=m.get('dataset_version'),stage=m['stage'],seed=m['seed'],
            validation_accuracy=m['validation']['accuracy'],test_accuracy=(m.get('test') or {}).get('accuracy'),
            test_macro_f1=(m.get('test') or {}).get('macro_f1'),unconstrained_invalid_rate=(m.get('unconstrained_test') or {}).get('invalid_rate'),
            parameters=m.get('parameters'),checkpoint_bytes=m.get('checkpoint_bytes'),checkpoint_sha256=m.get('checkpoint_sha256'),
            seconds=m.get('seconds'),peak_rss_mib=m.get('peak_rss_mib'),metrics_source=path.relative_to(ROOT).as_posix()))
        history=path.with_name('history.csv')
        if history.exists():
            history_rows.extend(dict(run_id=path.parent.name,source='RECORDED_TRAINING_CSV_CONVERSION',**point) for point in csv.DictReader(history.open()))
    (BASE/'training-summary.jsonl').write_text(''.join(json.dumps(r)+'\n' for r in training_rows))
    (BASE/'training-history.jsonl').write_text(''.join(json.dumps(r)+'\n' for r in history_rows))
    with (BASE/'training-summary.csv').open('w',newline='') as file:
        writer=csv.DictWriter(file,fieldnames=list(training_rows[0]));writer.writeheader();writer.writerows(training_rows)
    training=[m for m in metrics if m.get('dataset_version')=='v2' and m['stage']=='full']
    baseline=[m for m in metrics if m.get('dataset_version')=='v2' and m['stage']=='baseline'][-1]
    active=read(ROOT/'config/tinystories_active.json')
    selected=next(m for m in training if m['checkpoint_sha256']==active['sha256'])
    plots(rows,training,selected)
    by=defaultdict(list)
    for row in rows:by[(row['model_mode'],row['maze'])].append(row)
    grouped=[]
    for (model,maze),items in sorted(by.items()):
        latency=[v for r in items for v in r['latencies']]
        grouped.append([model,maze,f"{sum(r['result']=='COMPLETED' for r in items)}/{len(items)}",
                        fmt(mean([r['duration_s'] for r in items])),fmt(mean([r['distance_m'] for r in items])),
                        sum(r['decision_count'] for r in items),fmt(mean(latency)),fmt(percentile(latency)),
                        sum((r['collision_events'] or 0) for r in items),sum(r['safety_vetoes'] for r in items),
                        sum(r['revisits'] for r in items),fmt(min([r['minimum_obstacle_m'] for r in items if r['minimum_obstacle_m'] is not None],default=None)),
                        sum(r['loop_episodes'] for r in items),
                        'N/A' if model=='classical' else fmt(sum(r['invalid_outputs'] for r in items)/(sum(r['decision_count']+r['model_error_requests'] for r in items)) if any(r['decision_count']+r['model_error_requests'] for r in items) else None)])
    summary_table=table(['Model','Maze','Başarı/deneme','Ort. süre s','Ort. mesafe m','Karar toplam','Ort. karar s','Karar p95 s','Temas','Eylem veto','Tekrar ziyaret','Min LiDAR m','Döngü epizodu','Geçersiz model çıktı oranı'],grouped)
    real_table=table(['Görev (ham kayıt)','Model','Maze','Sonuç / sınıf','Süre s','Karar','Min m','İniş'],[
        [f"[{r['mission_id']}](../results/phase3/flights/{r['mission_id']}/summary.json)",r['model_mode'],r['maze'],r['result']+' / '+r['failure_class'],fmt(r['duration_s']),r['decision_count'],fmt(r['minimum_obstacle_m']),r['landed_disarmed']] for r in rows])
    cohorts=defaultdict(list)
    for r in rows:cohorts[(r['model_mode'],r['maze'],','.join(r['prompt_versions']),r.get('startup_version','legacy-heading-only-v1'),r['startup_hold_verified'])].append(r)
    cohort_table=table(['Model','Maze','Gerçek prompt sürümü','Kalkış kontrol sürümü','Başarı/deneme','İlk karardan önce hold doğrulaması'],[
        [model,maze,version,startup,f"{sum(r['result']=='COMPLETED' for r in items)}/{len(items)}",f"{sum(r['startup_hold_verified'] for r in items)}/{len(items)}"]
        for (model,maze,version,startup,hold),items in sorted(cohorts.items())])
    source_cohorts=defaultdict(list)
    for r in rows:source_cohorts[(r['cohort'],r.get('runtime_signature') or 'NOT RECORDED',r['model_mode'],r['maze'])].append(r)
    source_table=table(['Kaynak grubu','Kaynak SHA256','Model','Maze','Başarı/deneme','Ort. karar s','p95 s','Döngü epizodu'],[
        [cohort,signature,model,maze,f"{sum(r['result']=='COMPLETED' for r in items)}/{len(items)}",
         fmt(mean([v for r in items for v in r['latencies']])),fmt(percentile([v for r in items for v in r['latencies']])),sum(r['loop_episodes'] for r in items)]
        for (cohort,signature,model,maze),items in sorted(source_cohorts.items())])
    control_groups=[]
    for startup in ('legacy-heading-only-v1',MemoryMission.STARTUP_VERSION):
        for model in ('gemma','tinystories','classical'):
            expected=make_provider(model).prompts.version
            for maze in ('easy','medium','hard'):
                items=[r for r in rows if r['model_mode']==model and r['maze']==maze and r['prompt_versions']==[expected]
                       and r.get('startup_version','legacy-heading-only-v1')==startup
                       and (startup==MemoryMission.STARTUP_VERSION or r['startup_hold_verified'])]
                if model=='tinystories':items=[r for r in items if r['checkpoint_sha256']==active['sha256']]
                if not items:continue
                latency=[v for r in items for v in r['latencies']]
                control_groups.append([startup,model,maze,f"{sum(r['result']=='COMPLETED' for r in items)}/{len(items)}",
                                       sum(r['collision_events'] or 0 for r in items),fmt(mean(latency)),fmt(percentile(latency))])
    control_table=table(['Kalkış kontrol grubu','Model arayüzü','Maze','Başarı/deneme','Temas','Ort. karar s','p95 s'],control_groups)
    synthetic_table=table(['Sürüm','Seed','Validation accuracy','Test accuracy','Test macro F1','Serbest geçersiz oran','Süre s','Peak RSS MiB'],[
        ['v2 orijinal',42,fmt(baseline['validation']['accuracy']),fmt(baseline['test']['accuracy']),fmt(baseline['test']['macro_f1']),fmt(baseline['unconstrained_test']['invalid_rate']),fmt(baseline['seconds']),'NOT MEASURED']]+
        [['v2 fine-tuned',m['seed'],fmt(m['validation']['accuracy']),fmt(m['test']['accuracy']),fmt(m['test']['macro_f1']),fmt(m['unconstrained_test']['invalid_rate']),fmt(m['seconds']),fmt(m['peak_rss_mib'])] for m in training])
    resources=read(BASE/'resources-windows.json')
    model_file=read(BASE/'resources-model-files.json')['models'][0]
    process_tree=read(BASE/'resources-ollama-process-tree.json')
    runner=next(p for p in process_tree if p['Name']=='llama-server.exe')
    comparison='# Karşılaştırmalı deneyler\n\n'
    comparison+='Bu belge yalnızca mevcut ham kayıtları yeniden okuyarak `scripts/report_phase3.py` ile üretildi. Son güncelleme (Türkiye): '+datetime.now(ZoneInfo('Europe/Istanbul')).isoformat()+'. Devam eden, henüz summary yazmamış görevler bu tabloda yoktur.\n\n'
    comparison+='## Gerçek PX4 / Gazebo / LiDAR\n\n'+summary_table+'\n'
    comparison+='Yukarıdaki tablo bütün tarihi girişimlerin envanteridir; farklı sürümlerin final başarı oranı olarak kullanılmaz. Aşağıdaki kaynak grupları ayrı deneylerdir. FROZEN_FINAL_SOURCE yalnızca `config/phase3_final_runtime.json` SHA256 değeriyle birebir eşleşen görevleri içerir. Önceden çalışan deneylerde kaynak hash kaydı bulunmaması NOT RECORDED olarak gösterilir; geriye dönük hash uydurulmaz.\n\n'+source_table+'\n'
    comparison+='### Güncel model arayüzlerini aynı kalkış kontrol grubu içinde okuma\n\nBu tablo Gemma v6, aynı seçili TinyStories checkpoint/protokolü ve classical v2 kullanır. Heading-only kontrol ile son referans tutuşu birbirine eklenmez. Aynı kontrol etiketi içindeki farklı kaynak hashleri yukarıdaki kaynak tablosunda ayrıca görülebilir; bunlar aynı binary kaynak sürümü olarak sunulmaz.\n\n'+control_table+'\n'
    comparison+='Görev süresi Recorder başlangıcından doğrulanmış iniş/disarm ve kapanışa kadar gerçek geçen süredir; yalnızca rota süresi değildir. Model yükleme/soğuk ilk üretim gecikmeleri çıkarılmadı. Simülasyonun gerçek zamana oranı bütün uçuşlarda sabit kabul edilmez; telemetry.csv üzerindeki iki saat ve son `coordinate-control-audit.json` dosyasındaki observed_sim_to_wall_ratio bu sınırı denetlemeye yarar. Tek makinedeki bu küçük örneklem donanımdan bağımsız performans sıralaması değildir.\n\n'
    comparison+='Başarısız ve tanı için durdurulan bütün Phase 3 denemeleri paydaya dahildir. Ortalamalar başarısızları da kapsar; p95 tamamlanan ham karar sürelerinden hesaplanır. Classical kararları LLM kararı sayılmaz. Deneyler çoğunlukla headless; Windows demo doğrulaması GUI istenerek başlatıldı. Ortak sınırlar 1,5 m irtifa, 0,5 m/s hız, 4 m adım, aynı değiştirilmemiş dünyalar ve 600 s görev sınırıyla yürütüldü. İlk entegrasyon uçuşu hata tanısı sonrası erken durduruldu. Gemma v4/v5 komut üretimi ve v6 göreli çıkış etiketi ayrı sürümlerdir. v6 etiketinin komut adına sabit çevirisi yön seçmez; özgün model JSON yanıtı generated.raw_text içinde saklanır. Kalkış yönü oturmayan üçüncü Medium uçuşundan sonra Phase 3 başlangıcına fiziksel HOVER yerleşme kontrolü eklendi. Bu sürüm değişimleri nedeniyle sonuçlar tek sabit tedavinin istatistiksel güven aralığı olarak yorumlanmamalıdır.\n\n'+cohort_table+'\n'
    comparison+=real_table+'\nİlk TinyStories başarısız uçuşunda gerçek izinli eylem sırası eğitim sırasından farklıydı; sıralama sabitlendi. Kaydı ve gerçek hata değişmedi. [Analiz JSONL](../results/phase3/flight-analysis.jsonl), [CSV](../results/phase3/flight-analysis.csv) ve deney başlatma manifestleri `results/phase3/experiments/` içindedir.\n\n'
    comparison+='## Hard sensör kısıtı ve başarısızlık nedenleri\n\n'
    comparison+='[Sensör kısıtı analizi](../results/phase3/sensor-limit-analysis.json), değiştirilmemiş Hard dünyasında başlangıç kuzeyi ve (east=8,north=8) doğu koridorunda yaklaşık 33,755 m merkez ışını duvar uzaklığı bulur. LiDAR sınırı 30 m olduğundan katı sektör indirgeme UNKNOWN verir ve ileri güvenlik vetosu sürer. Bu iki geçiş çıkarıldığında iyimser hücre merkezi erişilebilir küme yalnızca 7 hücredir ve hedef içermez. Bu uçuş sonrası geometri analizi yalnızca teşhistir; runtime/model bunu okumaz. Gerçek görevlerde aynı yönlerde 14 UNKNOWN gözlemi kayıtlıdır. Bu nedenle Hard zaman aşımı/döngüsü yalnızca model kalitesi olarak yorumlanmaz. Dünyalar, menzil ve UNKNOWN güvenlik kuralı başarı için değiştirilmedi; aynı fiziksel engelin yeni zaman aşımı tekrarları kaynak tasarrufu için yapılmadı.\n\n'
    comparison+='TinyStories Medium: aynı checkpoint ile üç gerçek uçuş başarısızdır. İlk başarısız Medium kaydının offline replay karşılaştırmasında 57 kararın 54\'ü görünür öğretmenle eşleşir; az sayıdaki farklı seçim kapalı döngü hatasını büyütür. Döngü bayrağını eğitimdeki dar spinning anlamına indirgeme replay eşleşmesini artırmadı; gerekçesiz yeniden eğitim yapılmadı. Bu bir gerçek model genelleme sınırıdır. İlk iki Gemma Hard v5 denemesinde LEFT/RIGHT gerekçesine TURN_AROUND komutu eşlik etti; v6 gerçek göreli etiket ve uygulanan komutu ayrı kaydetti, fakat Hard sensör engelini aşamadı. Kalkış yönü kararsız üçüncü eski Medium uçuşu ise model kararı öncesi güvenli inişle bitti.\n\n'
    failed_launches=[]
    for path in (BASE/'experiments').glob('*.jsonl'):
        for line in path.read_text().splitlines():
            item=json.loads(line)
            if item.get('exit_code') and not item.get('summaries'):failed_launches.append(item)
    comparison+=f'Arm öncesi başlatma/lock reddi: {len(failed_launches)}; bunlar uçuş değildir ve uçuş başarı paydasına eklenmez. Ayrı deney manifesti ve stdout logları korunur. Başlangıç yarışından sonra demo kilidi simülasyon hazırlığını da kapsar; [kilit kontrolünde](../results/phase3/startup-lock-check.json) ikinci başlatıcı reddedildi ve mevcut simülasyon kimliği değişmedi.\n\n'
    comparison+='## Sentetik görülmemiş topoloji değerlendirmesi\n\n'+synthetic_table+'\n'
    comparison+='Bu tablo uçuş değildir. Train/validation/test 15000/3000/3000, topoloji ayrımı 149/32/32; her sınıf dengelidir. Seçim yalnızca validation kullanır. v1 pilot ve öğretmen hatası bulunan eski sonuçlar ayrı klasörlerde korunur. Altı elle yazılmış zor gözlemde gerçek TinyStories üretimi 4/6 olduğundan, yüksek test doğruluğu evrensel politika doğruluğu sayılmaz.\n\n'
    rollouts=sorted((BASE/'synthetic-rollouts').glob('*/summary.csv'))
    if rollouts:
        rollout=read(rollouts[-1].with_name('summary.json'))
        comparison+='Bağımsız, veri kümeleri ve final dünyalar dışındaki 10 yeni sentetik topolojide kapalı döngü sonuçları (fiziksel uçuş DEĞİL):\n\n'+table(['Model','Hedef / deneme'],[[name,f"{sum(r['result']=='GOAL' for r in rollout if r['model']==name)}/{sum(r['model']==name for r in rollout)}"] for name in ('original','finetuned','classical')])+'\n'
    comparison+='## Kaynak kullanımı\n\n'
    comparison+=f"Gemma metadata parametre sayısı {resources['gemma_parameters']:,}; yerel model paket boyutu {model_file['size']:,} bayt (Ollama metadata; vision bileşeni dahil paket). Ollama `size_vram` {resources['ollama_ps']['models'][0]['size_vram']:,} bayt, ölçüm anındaki model tahsisidir. Gerçek llama-server working set snapshot {runner['WorkingSetSize']:,} bayt; modelin tek başına peak RAM değeri değildir. Ölçüm zamanları JSON kaynaklarında bulunur. TinyStories 260032 parametre, checkpoint {selected['checkpoint_bytes']} bayt; eğitim peak RSS {fmt(max(m['peak_rss_mib'] for m in training))} MiB, bütün PyTorch sürecini içerir. CPU VRAM 0; GPU inference NOT MEASURED. Classical öğrenilmiş parametre/model dosyası yok, model-only RAM/VRAM uygulanamaz; bütün uçuş süreci RAM NOT MEASURED.\n\n"
    tiny_rss=[r['worker_peak_rss_mib'] for r in rows if r['worker_peak_rss_mib'] is not None]
    comparison+='Gerçek TinyStories uçuş worker peak RSS: '+fmt(max(tiny_rss) if tiny_rss else None)+' MiB (Python/PyTorch dahil).\n\n'
    comparison+=table(['Model','Parametre','Dosya bayt','RAM gözlemi / türü','VRAM gözlemi / türü'],[
        ['Gemma 3 4B',resources['gemma_parameters'],model_file['size'],f"{runner['WorkingSetSize']} B llama-server working-set snapshot",f"{resources['ollama_ps']['models'][0]['size_vram']} B Ollama tahsisi"],
        ['Fine-tuned TinyStories',260032,selected['checkpoint_bytes'],fmt(max(tiny_rss) if tiny_rss else None)+' MiB inference worker peak RSS','0 B CPU tahsisi; GPU inference NOT MEASURED'],
        ['Classical Baseline','N/A','N/A','NOT MEASURED uçuş süreci','N/A öğrenilmiş model']])+'\n'
    comparison+='RAM sütunundaki snapshot ve peak ölçümleri aynı metrik değildir; yalnızca model ağırlık belleği diye yorumlanmaz. Döngü epizodu, yapılandırılmış döngü işaretinin pasiften aktife geçişidir; benzersiz grafik çevrimi sayısı değildir. Geçersiz çıktı oranı yanıt/hata istekleri üzerinden hesaplanır; hiç model yanıtı olmayan görevlerde NOT MEASURED kalır.\n\n'
    comparison+='Yeniden devam edilen oturumun zaman damgalı kaynak snapshotları `results/phase3/resource-snapshots/` içindedir. Her frozen görev, ZIP kaynak kopyası ve manifestine bağlanır; arşivler `results/phase3/frozen/` altında korunur.\n\n'
    comparison+='Eski classical summary kayıtlarında checkpoint alanı ortak varsayılan metinden dolayı Ollama olarak yazılmıştı; bu bir metadata hatasıdır. Gerçek provider classical, digest null, llm_decisions 0 ve karar olayı baseline_raw olarak kayıtlıdır. Algoritma Gemma kullanmadı. Yeni kayıtta checkpoint null; analizde uygulanamaz olarak normalize edilir ve checkpoint_raw özgün değeri korur. Bu metadata düzeltmesinin kaynak hash değişimi de ayrı gruptur.\n\n'
    comparison+='Son heading-only Gemma Easy denemesinde kalkış sonrası tutulan yaklaşık 0,9 m konum kayması, ilk 4 m adımın kavşak merkezini aşmasına ve gerçek ileri açıklığın güvenlik eşiğinin altında kalmasına yol açtı. Deneme tanı sonrası güvenli durduruldu. Son genel kontrol düzeltmesi onboard-reference-hold-v2, yalnızca kalkış öncesi gerçek MAVSDK konumunu referans alır; harita/hedef kullanmaz. 1,25 m üzeri başlangıç kayması otomatik toparlanmaya çalışılmadan inişle sonlandırılır. Referans tutuşu gerçek offboard HOVER ile doğrulanır. Yeni kontrol ve önceki heading-only sonuçları ayrı sürüm gruplarıdır.\n\n'
    comparison+='Başlangıç telemetrisinde aşırı konum ve hız kestirimi uç değerleri de görüldü; bunlar fiziksel olarak o mesafenin uçulduğunun kanıtı değildir. Temaslı kalkış denemesinde yakalanan onboard referans north=424,96 / east=1635,01 m, maksimum yatay hız kestirimi yaklaşık 86,8 m/s idi. Başlangıç konumu henüz güvenilir olmadan referans yakalanması açık engeldir; son toparlanma eşiği bu hatalı referansa uçmayı reddetti, fakat otomatik kalkıştaki önceki temasları önleyemedi. Harita ölçekli iz grafiği açıkça sabit görüntü penceresi kullanır ve pencere dışı örnek sayısını gösterir; tam ham kapsam ayrı grafikte korunur. CSV/JSONL, metrikler ve ham örnekler kırpılmadı. 0,5 m/s değeri offboard komut sınırıdır; önceki standart otomatik kalkışın bütününü sınırladığı iddia edilmez.\n\n'
    startup_collisions=[r for r in rows if r['decision_count']==0 and (r.get('collision_events') or 0)>0]
    comparison+=f'Önemli gerçek başarısızlık: {len(startup_collisions)} görevde ilk LLM kararından önce kalkış/yerleşme aşamasında toplam {sum(r["collision_events"] for r in startup_collisions)} temas kaydedildi. Üçüncü yeni Gemma Easy girişiminde 1,25 m toparlanma sınırı aşıldı; hareketi geri toparlama reddedildi ve iniş/disarm doğrulandı, fakat temaslar daha önce otomatik kalkış sırasında olmuştu. Bu sınır otomatik kalkışın tümünü güvenceye almaz. Toparlanma vetosu sayısı {sum(r["startup_recovery_vetoes"] for r in rows)}; eylem vetosundan ayrı tutulur. Kayıt başarı paydasından çıkarılmadı. Kalkış/estimatör güvenilirliği çözülmeden sistem güvenilir otonomi kabulü almış sayılmaz.\n\n'
    comparison+='## Grafikler\n\n![Gerçek CPU eğitim eğrileri](../results/phase3/figures/training-v2.png)\n\n![Sentetik test confusion matrix](../results/phase3/figures/confusion-v2.png)\n\n![Gerçek telemetri izleri; kesikli çizgi başarısız](../results/phase3/figures/real-trajectories.png)\n'
    comparison+='\n![Gerçek uçuş başarıları, kaynak sürümleri ayrı](../results/phase3/figures/model-comparison.png)\n\n![Gerçek karar gecikmeleri](../results/phase3/figures/decision-latency.png)\n'
    comparison+='\n![Başlangıç uç değerleri dahil ham telemetri kapsamı](../results/phase3/figures/real-telemetry-extents.png)\n'
    (ROOT/'docs/COMPARATIVE_EXPERIMENTS.md').write_text(comparison,encoding='utf-8')
    def rate(model,maze):
        items=by.get((model,maze),[])
        final=[r for r in items if r['cohort']=='FROZEN_FINAL_SOURCE']
        historical=[r for r in items if r['cohort']!='FROZEN_FINAL_SOURCE']
        text='sabit kaynak '+(f"{sum(r['result']=='COMPLETED' for r in final)}/{len(final)}" if final else 'NOT MEASURED')
        return text+'; önceki '+(f"{sum(r['result']=='COMPLETED' for r in historical)}/{len(historical)}" if historical else 'NOT MEASURED')
    def protocol_rate(model,maze):
        expected=make_provider(model).prompts.version
        items=[r for r in by.get((model,maze),[]) if r['prompt_versions']==[expected] and r.get('startup_version')==MemoryMission.STARTUP_VERSION]
        if model=='tinystories':items=[r for r in items if r['checkpoint_sha256']==active['sha256']]
        return f"{sum(r['result']=='COMPLETED' for r in items)}/{len(items)}" if items else 'NOT MEASURED'
    def prior_rate(model,maze):
        expected=make_provider(model).prompts.version
        items=[r for r in by.get((model,maze),[]) if r['prompt_versions']==[expected] and r.get('startup_version') is None and r['startup_hold_verified']]
        if model=='tinystories':items=[r for r in items if r['checkpoint_sha256']==active['sha256']]
        return f"{sum(r['result']=='COMPLETED' for r in items)}/{len(items)}" if items else 'NOT MEASURED'
    ready=all(len([r for r in by.get(('gemma',maze),[]) if r['cohort']=='FROZEN_FINAL_SOURCE'])>=3 and
              all(r['result']=='COMPLETED' and r.get('collision_events')==0 for r in by.get(('gemma',maze),[]) if r['cohort']=='FROZEN_FINAL_SOURCE') for maze in ('medium','hard'))
    ready=ready and all(r.get('collision_events')==0 for r in rows if r['cohort']=='FROZEN_FINAL_SOURCE')
    decision='READY' if ready else 'PARTIAL'
    legacy=read(ROOT/'results/phase2/20261210T121821260933_navigate/summary.json')
    final=[
        ['1. Easy regresyon',f"Legacy Phase 2 {legacy['result']}; {fmt(legacy['duration_s'])} s, 8 gerçek Gemma kararı, 0 temas, iniş doğrulandı"],
        ['2. Medium başarı',f"Güncel arayüz grupları: Gemma v6 {protocol_rate('gemma','medium')}; TinyStories {protocol_rate('tinystories','medium')}; classical v2 {protocol_rate('classical','medium')}"],
        ['3. Hard başarı',f"Güncel arayüz grupları: Gemma v6 {protocol_rate('gemma','hard')}; TinyStories {protocol_rate('tinystories','hard')}; classical v2 {protocol_rate('classical','hard')}"],
        ['4. Navigasyon hafızası','Gözlenen düğüm/kenar/yön/ziyaret/ebeveyn/sonuç; 1 m ve 18 derece tolerans'],
        ['5. Döngü / çıkmaz','Yapılandırılmış sinyaller, geçmiş sonuçlar, tekrar sınırında güvenli iniş; gizli rota yok'],
        ['6. TinyStories parametre','260032 benzersiz öğrenilebilir parametre'],
        ['7. Orijinal checkpoint','HF LFS SHA256 eşleşti; orijinal dosyalar korunuyor; strict gerçek PyTorch yükleme'],
        ['8. Veri','v2 15000/3000/3000; 149/32/32 ayrık topoloji, final dünyalar ve v1 dışlandı'],
        ['9. Fine-tuning','Gerçek autoregressive LM; tüm parametreler, 3 seed, AdamW, early stopping'],
        ['10. Önce / sonra test',f"%{baseline['test']['accuracy']*100:.4f} → %{selected['test']['accuracy']*100:.4f}"],
        ['11. Test / macro F1',f"{selected['test']['accuracy']:.6f} / {selected['test']['macro_f1']:.6f}; sentetik, uçuş değil"],
        ['12. Eğitim süresi','; '.join(f"seed {m['seed']}: {m['seconds']:.2f} s" for m in training)],
        ['13. Drone entegrasyonu','Gerçek checkpoint/tokenizer/CPU worker → ortak MAVSDK kontrolü ve güvenlik'],
        ['14. TinyStories uçuş',f"Son kontrol: Easy {protocol_rate('tinystories','easy')}, Medium {protocol_rate('tinystories','medium')}, Hard {protocol_rate('tinystories','hard')}. Önceki heading-only: {prior_rate('tinystories','easy')} / {prior_rate('tinystories','medium')} / {prior_rate('tinystories','hard')} (Easy/Medium/Hard)"],
        ['15. Gemma uçuş',f"v6 arayüz grubu: Easy {protocol_rate('gemma','easy')}, Medium {protocol_rate('gemma','medium')}, Hard {protocol_rate('gemma','hard')}; v4/v5 önceki tabloda ayrı"],
        ['16. Classical karşılaştırma',f"Açık ayrı mod v2, önceki heading-only kontrol: Easy {prior_rate('classical','easy')}, Medium {prior_rate('classical','medium')}, Hard {prior_rate('classical','hard')}; son kalkış kontrolünde yeniden uçurulmadı"],
        ['17. Model boyutları',f"TinyStories orijinal pt 1061090 B, seçili {selected['checkpoint_bytes']} B; Gemma yerel GGUF metadata resources-windows.json"],
        ['18. Karar gecikmeleri','Ham model bazında ortalama/p95 COMPARATIVE_EXPERIMENTS tablosunda; classical ayrı'],
        ['19. Temas / güvenlik',f"Phase 3 toplam temas {sum(r.get('collision_events') or 0 for r in rows)}, eylem vetosu {sum(r['safety_vetoes'] for r in rows)}; minimumlar görev bazında"],
        ['20. RAM / VRAM','CPU eğitim peak RSS ve Ollama VRAM gerçek ölçüm; model-only RAM/GPU Tiny inference NOT MEASURED'],
        ['21. Testler',f"Windows: {checks('windows-tests.xml')}; Ubuntu: {checks('ubuntu-tests.xml')}; ayrı gerçek model: {checks('real-model.xml')}"],
        ['22. Dosyalar','6 Türkçe belge, modüler hafıza/provider/eğitim, veri/checkpoint manifestleri, JSONL/CSV ve grafikler'],
        ['23. Windows demo','start_demo.ps1 -Maze easy/medium/hard -Mode navigate -Model gemma/tinystories/classical; varsayılan legacy korunur'],
        ['24. Kalan engeller','Kalkış/estimatör kararsızlığı ve LLM öncesi temas; Hard 30 m LiDAR / yaklaşık 33,8 m koridor UNKNOWN engeli; TinyStories Medium genellemesi'],
        ['25. Phase 4',decision+'; karar gerçek Gemma Medium/Hard üçer başarılı uçuş ölçütüne dayanır. TinyStories başarısı ayrı raporlanır.']]
    report='# Phase 3 raporu\n\nÜst tablo güncel onboard-reference-hold-v2 kalkış kontrolü, navigasyon arayüzü ve checkpoint gruplarını özetler. Önceki heading-only kontrol sonuçları bu yeni kontrolün deneylerine eklenmez. Tam kaynak SHA256 grupları ve bütün eski başarısızlıklar aşağıda ayrı verilir.\n\n'+table(['İstenen başlık','Doğrulanan sonuç'],final)
    report+='\nBütün gerçek denemeler, başarısızlıklar ve model karşılaştırmaları [COMPARATIVE_EXPERIMENTS](COMPARATIVE_EXPERIMENTS.md) belgesindedir. Veri ve checkpoint SHA256 değerleri yerel manifestlerle doğrulanır. Dashboard geliştirilmedi; gerçek donanıma bağlanılmadı; uzak Git deposuna gönderim yapılmadı.\n\n'
    report+='## Phase 2 koruması ve kapsam\n\nGit geçmişi silinmedi; başlangıç deposunda commit yoktu ve dosyalar untracked durumdaydı. Mevcut Phase 2 kaynak/sonuçlarının doğrulanan arşivi `backups/phase2-source-results-20261210T120206.zip` içindedir. Kilitli canlı loglar arşiv dışında, yerinde korunur. İlk eksik ZIP de silinmedi. Orijinal `results/phase2/` ve raporların üstüne yazılmadı. Yeni legacy Easy regresyon kaydı aynı dizine yeni görev kimliğiyle eklendi. Easy/Medium/Hard dünyaları başarı için değiştirilmedi. Eğitim ayrı CPU ortamındadır; uçuş/PX4 bağımlılıkları ve Windows/WSL bellek ayarları değiştirilmedi.\n\n'
    report+='## Teknik sınırlamalar ve yorum\n\nÜçer deneme küçük örneklemdir; belirsizlik ve sürüm farkları karşılaştırma belgesinde açıklanır. Sentetik doğruluk, kapalı döngü uçuş ve fiziksel güvenlik farklı ölçütlerdir. İlk TinyStories biçim hatası ve eski öğretmenin kapalı döngü hatası saklandı. Test dünyasına özel rota, teleport, dünya üzerinden uçuş veya çalışma anında öğretmen seçimi yoktur. Görselleştirme betiğinin dünya geometrisini okuması yalnızca uçuş sonrası çizim içindir.\n\n'
    report+='Hard hedefi mevcut 30 m menzil ve katı UNKNOWN güvenlik kuralıyla yapılan hücre merkezi erişilebilirlik analizinde erişilemiyor; gerçek gözlem kayıtları da iki kritik yönde UNKNOWN gösteriyor. Güvenlik veya dünya değiştirilmedi. TinyStories Medium üç başarısız gerçek deneme olarak korunur. Bu engeller nedeniyle Phase 3 deney ve entegrasyon çalışması tamamlanabilir, bütün labirentlerde otonom başarı kabulü sağlanmış sayılmaz.\n\n'
    report+='## Sabitlenmiş sürüm ve geliştirme kayıtları\n\n'+source_table+'\nTam prompt sürümü, başlangıç hold kontrolü, checkpoint hash ve kaynak SHA256 değerleri ayrı tutulur. Kaynak hash kaydı olmayan eski deneyler final kaynak grubuna eklenmez. Başlatma reddi gerçek uçuş gibi sayılmaz. Bütün başarısız gerçek uçuşlar ait oldukları grubun başarı oranına dahildir.\n\n'
    report+='## Belgeler\n\n[Navigasyon hafızası](NAVIGATION_MEMORY.md), [eğitim](TINYSTORIES_TRAINING.md), [veri kartı](DATASET_CARD.md), [model kartı](MODEL_CARD.md), [demo](DEMO_GUIDE.md).\n'
    (ROOT/'docs/PHASE3_REPORT.md').write_text(report,encoding='utf-8')
    print(json.dumps(dict(recorded_attempts=len(rows),phase4=decision,tests=checks('windows-tests.xml')),ensure_ascii=False))

if __name__=='__main__':main()
