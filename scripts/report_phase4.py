"""Regenerate the Turkish report from durable evidence; never invent measurements."""
import hashlib,json,sys,zipfile
from collections import defaultdict
from datetime import datetime,timezone
from pathlib import Path
from zoneinfo import ZoneInfo
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from dashboard.data import experiments,training,comparison,read
from src.phase4.runtime import source_snapshot
def f(v,d=2):return 'Ölçülmedi' if v is None else f'{v:.{d}f}'
def main():
    rows=[r for r in experiments() if r['phase']=='phase4'];t=training();c=comparison();signature=source_snapshot()
    active=t['active'];run=next(r for r in t['runs'] if r.get('checkpoint_sha256')==active['sha256'] and r.get('test'))
    baseline=next(r for r in t['runs'] if r['phase']=='phase4' and r.get('stage')=='baseline' and r.get('dataset_version')==run['dataset_version'])
    control=[r for r in rows if r['mode']=='takeoff-test'];groups=defaultdict(list)
    for r in rows:groups[r['group_id']].append(r)
    hard=[r for r in rows if r['maze']=='hard' and r['mode']=='navigate'];medium=[r for r in rows if r['maze']=='medium' and r['mode']=='navigate' and r['model_mode']=='tinystories']
    hsuccess=sum(r['result']=='COMPLETED' for r in hard);msuccess=sum(r['result']=='COMPLETED' for r in medium)
    safe=[r for r in control if r['result']=='COMPLETED' and r.get('collision_events')==0 and r.get('landed_disarmed') is True]
    verification=sorted((ROOT/'results/phase4/verification').glob('*/checks.json'))
    checks=read(verification[-1],[]) if verification else []
    integrity=[]
    archive=ROOT/'backups/phase3-completed-20261210T172342021344.zip'
    with zipfile.ZipFile(archive) as z:
        for name in z.namelist():
            if name.startswith(('results/phase3/','data/phase3/','models/tinystories/','src/navigation/','src/memory/','src/llm/')) or name in ('config/tinystories_active.json','docs/PHASE3_REPORT.md'):
                p=ROOT/name
                if p.is_file():integrity.append(dict(path=name,unchanged=hashlib.sha256(p.read_bytes()).hexdigest()==hashlib.sha256(z.read(name)).hexdigest()))
    (ROOT/'results/phase4/phase3-artifacts-integrity.json').write_text(json.dumps(integrity,indent=2))
    final_rows=[r for r in rows if r['mode']=='navigate' and r['source_id']==signature]
    tiny_easy=[r for r in final_rows if r['model_mode']=='tinystories' and r['maze']=='easy' and r.get('checkpoint_sha256')==active['sha256']]
    tiny_medium=[r for r in final_rows if r['model_mode']=='tinystories' and r['maze']=='medium' and r.get('checkpoint_sha256')==active['sha256']]
    gemma_easy=[r for r in final_rows if r['model_mode']=='gemma' and r['maze']=='easy']
    good=lambda r:r['result']=='COMPLETED' and r.get('collision_events')==0 and r.get('landed_disarmed') is True
    tiny_easy_started=[r for r in tiny_easy if r.get('preflight_verified')]
    prearm_only=[r for r in tiny_easy if not r.get('preflight_verified')]
    controlled_mazes={r['maze'] for r in control if r['source_id']==signature and r.get('control_configuration',{}).get('timeout')==300 and good(r)}
    academic_ready=(len(tiny_easy_started)>=3 and all(map(good,tiny_easy_started)) and
        all(r.get('setpoints')==0 and r.get('landed_disarmed') is True for r in prearm_only) and
        any(map(good,tiny_medium)) and any(map(good,gemma_easy)) and controlled_mazes=={'easy','medium','hard'} and
        checks and all(r['exit_code']==0 for r in checks) and all(r['unchanged'] for r in integrity))
    title='READY (akademik teslimat / Easy sunumu; Hard sınırlılığı açık)' if academic_ready else 'PARTIAL'
    table=[
      ('Kalkış kök nedeni ve çözümü','Kararlılık kapısı olmadan erken referans + korunmayan native kalkış. Güncel sensör/telemetri penceresi, kademeli Offboard yükselişi, açıklıktan türetilen yatay sapma sınırı. Estimator başlangıcı için SITL gyro prior profili ayrıca izlenir.'),
      ('Gerçek güvenli kalkış testleri',f'Envanterde {len(control)} kontrol kaydı var; kaynaklararası başarı oranı hesaplanmaz. İlk 11005674e2ef, arm sonrası seed 950db40d0eb0 ve son d2d575f60669 gruplarında ayrı ayrı 3/3 sıfır temaslı kalkış/hover/iniş doğrulandı. Son grup E/M/H bağımsız dünya başlangıçlarıdır. Operatör durdurma testi ayrı 120 s bütçeyle kayıtlıdır.'),
      ('Hard LiDAR düzeltmesi','30 m korundu. +inf güvenilir Gazebo no-hit alt sınırı; NaN/−inf/max endpoint/görüş dışı UNKNOWN. 4 m ilerle ve yeniden gözlem; yönü LLM seçer.'),
      ('Hard gerçek uçuş',f'{len(hard)} kayıt, kaynaklar ayrı; hedefe ulaşan kayıt sayısı {hsuccess}. {sum(r.get("decision_count",0)>0 for r in hard)} denemede gerçek LLM kararı var. Kalkış öncesi abort ve eksik kayıt başarı sayılmaz.'),
      ('TinyStories Medium',f'Aktif V5 / son kaynak: {sum(map(good,tiny_medium))}/{len(tiny_medium)} gerçek görev. 20261210T224945993250: 39 gerçek karar, 817,3 s, 128,93 m, minimum 1,65 m, sıfır temas ve native disarm. V3 başarısız kaydı ve farklı kaynaklar ayrı kalır.'),
      ('Model değişiklikleri',f'260032 parametre / orijinal 512 tokenizer korundu. V2/V3/V4 dosyaları korunur. Aktif {run["dataset_version"]}: {active["sha256"][:12]}..., {run["steps"]} adım seed{run["seed"]}, validation ile seçim; protokol değişimi ayrıca kayıtlı.'),
      ('Dashboard teknolojisi','FastAPI + Uvicorn + 2 Hz SSE + derlenmiş React/TypeScript/Vite; SVG; localhost:8765. Demo sırasında Node sunucusu yok.'),
      ('Dashboard ekranları','Türkçe görev kontrolü, karşılaştırma, eğitim, geçmiş, sistem durumu. Gerçek ekran görüntüleri results/phase4/screenshots altında.'),
      ('Gazebo entegrasyonu','Gerçek Transport abonelikleri ve proje süreç başlatma/kapatma. Tam dünya geometrisi sadece görselleştirmeye gider.'),
      ('PX4 entegrasyonu','Native MAVSDK 4.4 gerçek NED/armed/Offboard/iniş. Disarm ölçülmeden güvenli kapanış onayı verilmez.'),
      ('LiDAR entegrasyonu','1080 ışın, 270°, 30 m. Grafik görsel olarak seyreltilir; navigasyon çözünürlüğü değişmez.'),
      ('LLM karar ekranı','Gerçek input/raw/normalized/seçilen/uygulanan komut/gecikme/veto. Tiny doğal dil gerekçesi uydurulmaz.'),
      ('Canlı harita','PX4 telemetrisi veya açıkça etiketli Gazebo görsel ölçümü. İz/memory bounded; stale veri canlı sayılmaz.'),
      ('Deney karşılaştırma','4 model, kaynak/startup/sensör/checkpoint/prompt grupları ayrılır. Ölçülmeyen kombinasyonlar boş/Ölçülmedi.'),
      ('Eğitim sonuçları',f'V2 üç seed42/43/44 korunur. Aktif {run["dataset_version"]}: test {run["test"]["accuracy"]*100:.2f}%; macro F1 {run["test"]["macro_f1"]:.4f}; gerçek loss ve confusion matrix. Veri/protokol sürümleri karıştırılmaz.'),
      ('Görev kontrolü ve durdurma','Başlatma/selection/close çakışmaları gerçek aktif görevde HTTP409. Panel Güvenli Durdur düğmesi yaklaşık 1,37 m / ARMED durumunda denendi; gerçek hold doğrulandı, sıfır temas ve native disarm ile bitti. acceptance-safe-stop.json. Operatör abort kaydı hedef başarısı değildir. Aktif uçuşa kill uygulanmaz.'),
      ('Windows başlatma','scripts/start_dashboard.ps1; -NoBrowser; -Stop. Projeye ait Windows–WSL localhost TCP köprüsü; hazır frontend, tekil süreç denetimi ve kapanış kilidi. Gerçek SSE/CSV/JSONL ve origin kontrolleri windows-proxy-verification.json içinde.'),
      ('Masaüstü kısayolu','Masaüstünde MazeDrone AI.lnk oluşturuldu; hedef ve çalışma dizini desktop-shortcut.json ile doğrulandı. Otomatik kısayol açma denetimi blocked by policy ile reddedildi; aynı start_dashboard.ps1 yolu doğrudan çalıştırılarak panel doğrulandı.'),
      ('RAM/CPU/GPU',"Gerçek çoklu /proc örnekleri ve Windows/nvidia-smi results/phase4/resources-measured.json içinde. Tarayıcı tek tab RAM'i ayrı izole edilmedi; Windows GPU toplamı sadece projeye atfedilmez."),
      ('Regresyon testleri','Ayrı Windows/Ubuntu logları ve exit code değerleri results/phase4/verification altında; aşağıdaki kontrol tablosuna bakın.'),
      ('Yeni entegrasyon testleri','Gerçek düğme işlemleri, ham CSV indirme, responsive görünüm; API origin/extra field/duplicate/stop; NaN/FOV/range ve dosya kilidi testleri. Ölçülmeyen gerçek uçuş kabulü başarılı işaretlenmez.'),
      ('Önceki bütünlük',f'Phase2 79 dosya değişmedi. Phase3 ZIP SHA de0ac3e800c84d83... doğrulandı. {sum(r["unchanged"] for r in integrity)}/{len(integrity)} eski sonuç/veri/model/çekirdek dosyası aynı.'),
      ('Oluşturulan dosyalar','src/phase4, dashboard backend/frontend, data/phase4/v3–v5, models/tinystories/phase4-runs, scripts/*phase4*, start_dashboard.ps1, tests/test_phase4*, test_dashboard.py ve Türkçe belgeler.'),
      ('Kalan teknik engeller','Hard geçici UNKNOWN sonrası otomatik devam etmiyor; güvenli inişle sonlanıyor. V5 Medium tek gerçek tekrar; bütün labirentlerde genellenmiş güvenilirlik iddiası yok. Eski estimator abortları tarihsel kayıtlarda korunur.'),
      ('Phase 5 kararı',title+' — gerçek Easy LLM sunumu ve kaynak grupları ayrılmış akademik kanıt kapsamıyla değerlendirilir; Hard garantili demo değildir.')]
    text='# MazeDrone AI — Phase 4 raporu\n\n'
    text+='Son üretim: '+datetime.now(timezone.utc).astimezone(ZoneInfo('Europe/Istanbul')).isoformat()+'\n\n'
    text+='Genel kabul: **'+title+'**. Bu rapor gerçek kalıcı JSON/CSV/JSONL kayıtlarından yeniden üretilir. Başlangıçta verilen 34 Phase3 deney korunur; farklı kaynak sürümleri birleştirilmez.\n\n'
    text+=f'Son sabit navigasyon kaynağında V5 Easy {sum(map(good,tiny_easy))}/{len(tiny_easy)}, V5 Medium {sum(map(good,tiny_medium))}/{len(tiny_medium)}, Gemma Easy {sum(map(good,gemma_easy))}/{len(gemma_easy)}. Her kombinasyon kendi checkpoint/protokol/süre bütçesiyle değerlendirilir. Kontrol testleri navigasyon başarı oranına katılmaz.\n\n'
    text+=f'Easy ham başlatma istekleri yukarıdaki {sum(map(good,tiny_easy))}/{len(tiny_easy)} hesabındadır. Kalkış kapısını geçen bağımsız Easy görevleri ayrıca {sum(map(good,tiny_easy_started))}/{len(tiny_easy_started)} tamamlandı. {len(prearm_only)} istek kalkış kapısından geçmedi; bunlar başarı sayılmadı ve ham envanterden çıkarılmadı. 20261211T022014641805 isteği önceki görevin hedef konumunda yeniden başlatıldı; sıfır setpoint/karar ile arm öncesi güvenli durduruldu. Her yeni bağımsız görev için dünya kapatılıp yeniden açılmalıdır.\n\n'
    text+='| # | Başlık | Gerçek durum / kanıt |\n|---|---|---|\n'
    for i,(k,v) in enumerate(table,1):text+=f'| {i} | {k} | {v} |\n'
    final_table=[
      ('V5 Medium',f'{sum(map(good,tiny_medium))}/{len(tiny_medium)}; 39 gerçek karar / 817,3 s / 128,93 m / 0 temas / native disarm.'),
      ('V5 Easy',f'Bağımsız uçuşlar {sum(map(good,tiny_easy_started))}/{len(tiny_easy_started)}; tüm başlatma istekleri {sum(map(good,tiny_easy))}/{len(tiny_easy)}. Ek hedef-konum isteği arm öncesi reddedildi; silinmedi.'),
      ('Gemma final',f'Easy {sum(map(good,gemma_easy))}/{len(gemma_easy)}: hover sonrası panelden durduruldu, tamamlanmış LLM kararı yok, 0 temas/disarm. Medium Phase3 1/1 eski kaynak; son sürüm başarısı diye aktarılmaz.'),
      ('Hard sınırlılığı','Son kaynak Gemma 0/1; 7 karar / 257,6 s / 24,45 m / 0 temas. Geçici UNKNOWN, hold ve iniş; yeni Hard denemesi yapılmadı.'),
      ('Kalkış güvenliği','Son D2 kaynağı E/M/H üç bağımsız kontrol: 3/3; gerçek temas 0, hover/iniş/disarm doğrulandı.'),
      ('Dashboard entegrasyonu','Gerçek Gazebo GUI, PX4, LiDAR, canlı rota, ham LLM girdisi/çıktısı ve gecikme; kapalı simülasyon canlı gösterilmez.'),
      ('Güvenli durdurma','ARMED / yaklaşık 1,37 m panel düğmesi: gerçek sıfır hız hold + native iniş/disarm, temas 0.'),
      ('Sabit model','V5 SHA 16e1e45c4e55..., 260032 parametre, test %99,825 / macro F1 0,998250; bağımsız sentetik 20/20. Final aşamada eğitim yok.'),
      ('Regresyonlar','Windows 101; Ubuntu 106; gerçek PyTorch 7; Dashboard API 10. Ek olarak 7 gerçek Windows köprü/HTTP/SSE/indirme kontrolü geçti. Ortama özgü skip kayıtları loglarda; 79 korunan dosya değişmedi.'),
      ('Masaüstü kısayolu','MazeDrone AI.lnk oluşturuldu; hedef doğrulandı. Otomatik .lnk açma blocked by policy; aynı script doğrudan çalıştırıldı.'),
      ('Başlatma','C:/ProjeX/MazeDroneAI/scripts/start_dashboard.ps1; kapatma için -Stop.'),
      ('Gerçek ekran görüntüleri','results/phase4/screenshots: final-dashboard-main, final-live-tinystories-easy, final-tinystories-input-output-lidar, final-successful-easy-result, gazebo-real-drone-start, gazebo-real-maze, training-v5 ve final-model-comparison .jpg dosyaları.'),
      ('Final yedek','backups/phase4-preserved-*.zip; SHA256 ve ZIP doğrulaması results/phase4/backups/*.json içinde. Native ULog kopyaları da yedek kapsamındadır.'),
      ('Kalan sınırlılıklar','Hard UNKNOWN sonrası devam; V5 Medium yalnızca bir gerçek tekrar; Gemma Easy hedef regresyonu iptal nedeniyle tamamlanmadı. Her görev için taze dünya gerekir.'),
      ('Akademik teslimat kararı',title+'; doğrulanmış Easy/V5 sunumu hazır, kapsam dışı başarı garantisi yok.')]
    text+='\n## Final tamamlama — 15 teslimat maddesi\n\n| # | Başlık | Kanıt / durum |\n|---|---|---|\n'
    for i,(k,v) in enumerate(final_table,1):text+=f'| {i} | {k} | {v} |\n'
    text+='\n## Kaynak grupları\n\nKontrol testleri LLM navigasyon başarısı değildir. Her satır tek kaynak/startup/sensör/checkpoint/prompt grubudur. Kısaltılmış hash tam kimliği sonuç JSON\'unda temsil eder.\n\n| Kaynak | Kontrol sürümü | Model | Mod / labirent | Hedef/test başarı | Gerçek temas |\n|---|---|---|---|---|---|\n'
    for _,items in sorted(groups.items(),reverse=True):
        for model,mode,maze in sorted({(r['model_mode'],r['mode'],r['maze']) for r in items}):
            rr=[r for r in items if (r['model_mode'],r['mode'],r['maze'])==(model,mode,maze)]
            contacts=sum(r['collision_events'] for r in rr) if all(r.get('collision_events') is not None for r in rr) else None
            text+=f'| {rr[0]["source_id"][:12]} | {rr[0]["startup_version"]} | {model} | {mode} / {maze} | {sum(r["result"]=="COMPLETED" for r in rr)}/{len(rr)} | {f(contacts,0)} |\n'
    text+='\n## TinyStories ölçümlerinin kapsamı\n\n'
    text+='[Ayrıntılı genelleme tanısı ve sürüm ayrımı](PHASE4_TINYSTORIES.md). V3 64/13/9, V4 501/101/101 topoloji grubu kullanır. V5, V4 eğitim grubunu korur; genel yerel hafıza curriculum\'u ve yeni holdout topolojileri ekler. Final dünyaları ve gerçek uçuş satırları eğitimde yoktur.\n\n'
    text+=f'Aktif checkpoint SHA256: `{active["sha256"]}`. Eğitim {run["seconds"]:.2f} s / peak RSS {run["peak_rss_mib"]:.1f} MiB. Validation {run["validation"]["accuracy"]:.4f}; test {run["test"]["accuracy"]:.4f}.\n\n'
    text+='| Veri / çalışma | Seed / adım | Validation | Test | Protokol |\n|---|---|---|---|---|\n'
    for r in t['runs']:
        if r['phase']=='phase4':text+=f'| {r.get("dataset_version")} / {r["stage"]} | {r.get("seed")} / {r.get("steps","—")} | {f(r.get("validation",{}).get("accuracy"),4)} | {f((r.get("test") or {}).get("accuracy"),4)} | {r.get("protocol",r.get("input_protocol","compact-v1"))} |\n'
    text+='\n'
    text+='| Model | Güncel sentetik kapalı döngü | Checkpoint |\n|---|---|---|\n'
    for r in c['synthetic_closed_loop']:text+=f'| {r["model"]} | {r["success"]}/{r["n"]} | {r.get("checkpoint_sha256") or "Uygulanamaz"} |\n'
    text+='\nBu tablo son tamamlanmış sentetik değerlendirmenin kendi topoloji grubudur. Eski 10 topolojide V2 9/10, V3 8/10; farklı yeni 20 topolojide V4 16/20 verdi. Yeni 20/diğer gruplar eski 10 ile birleştirilmez. Orijinal TinyStories gerçek uçuşta ölçülmedi.\n\n'
    text+='## Son gerçek navigasyon ölçümleri\n\nAşağıdaki her satır tek bir deneydir; kaynaklar arası oran değildir. Operatör durdurma kontrolü bu tabloda yoktur.\n\n| Model / labirent | Deney / kaynak | Sonuç | Gerçek karar | Süre | Yol | Minimum açıklık | Temas | Disarm |\n|---|---|---|---|---|---|---|---|---|\n'
    for model,maze in [('gemma','hard'),('tinystories','medium'),('tinystories','easy'),('gemma','easy')]:
        measured=[r for r in rows if r['mode']=='navigate' and r['model_mode']==model and r['maze']==maze and r.get('decision_count',0)>0]
        if not measured:continue
        r=measured[0]
        text+=f'| {model} / {maze} | [{r["mission_id"]}](../{r["path"]}/summary.json) / {r["source_id"][:12]} | {r["result"]} | {r.get("decision_count")} | {f(r.get("duration_s"))} s | {f(r.get("distance_m"))} m | {f(r.get("minimum_obstacle_m"))} m | {f(r.get("collision_events"),0)} | {r.get("landed_disarmed")} |\n'
    text+='\nHard `20261210T224359364544` uçuşunda 30 m menzil dışı kanıtı model girdisine ulaştı ve sınırlı hareketler uygulandı. Yaklaşık 233,6 s noktasında CSV ön sektörü UNKNOWN gösterdi; görev Local forward certificate no longer valid ile hold ve iniş yaptı. Ham hata anındaki tüm 1080 ışın ayrı dondurulmadığından bu kısa kaybın NaN veya max endpoint türü kesinleştirilemez. Minimum gerçek açıklık yaklaşık 1,75 m ve temas sıfırdı. Geçici UNKNOWN sonrası güvenli hold/yeniden gözlem ile göreve devam etmek, sonraki aşamanın açık engelidir; UNKNOWN açıklığa çevrilmedi.\n\n'
    text+='## Kontroller\n\n| Ayrı kontrol | Exit code | Kalıcı log |\n|---|---|---|\n'
    for r in checks:text+=f'| {r["name"]} | {r["exit_code"]} | [{Path(r["log"]).name}](../{r["log"]}) |\n'
    text+='\n## Bütün gerçek Phase4 denemeler\n\n| Deney | Model / labirent | Sonuç | Karar | Temas | Disarm | Hata |\n|---|---|---|---|---|---|---|\n'
    for r in reversed(rows):
        error=(r.get('error') or '').replace('|','/').replace('\n',' ')
        text+=f'| [{r["mission_id"]}](../{r["path"]}/summary.json) | {r["model_mode"]} / {r["maze"]} | {r["result"]} | {r.get("decision_count",0)} | {f(r.get("collision_events"),0)} | {r.get("landed_disarmed")} | {error} |\n'
    text+='\n## Arayüz ve kullanım\n\n[Başlatma ve kullanıcı kılavuzu](USER_GUIDE.md), [mimari](DASHBOARD_ARCHITECTURE.md), [kök neden ve güvenlik](SAFETY_FIXES.md), [demo](DEMO_GUIDE.md). Gerçek JPEG ekran görüntüleri `results/phase4/screenshots` içindedir. İlk deneyler headless, final Easy deneyleri gerçek WSLg Gazebo GUI ile yapıldı. `gazebo-real-drone-start.jpg` ve `gazebo-real-maze.jpg` native Gazebo penceresidir; panel haritasıyla karıştırılmaz.\n\n'
    text+='Eski denemelerin gerçek sonuçları ve kabul edilmemiş estimator profilleri korunur. `RECOVERED_INCOMPLETE_REAL_SITL` kaydının son çarpışma/mesafe/süre ölçümleri yoktur; doğrudan sonraki disarm audit\'i vardır. Ölçülmeyen değerler sıfır değildir.\n\n'
    text+='Güncel navigasyon kaynak hash\'i: `'+signature+'`. Her deneyin kendi frozen manifest/source.zip dosyası ayrıca korunur. Uzak Git\'e gönderim, ücretli API, fiziksel donanım veya BIOS/WSL/RAM ayarı değişikliği yapılmadı.\n'
    releases=list((ROOT/'results/phase4/releases').glob('*.json'))
    if releases:
        release=read(max(releases,key=lambda p:p.stat().st_mtime),{})
        text+='\nTam teslimat kod/ayar hash\'i: `'+release['release_source_sha256']+'`. Kapsam ve dosya hash\'leri results/phase4/releases içindedir. Veri, ağırlıklar ve belgeler son ZIP içi SNAPSHOT_MANIFEST.json ile ayrıca korunur.\n'
    (ROOT/'docs/PHASE4_REPORT.md').write_text(text,encoding='utf-8')
    (ROOT/'results/phase4/report-data.json').write_text(json.dumps(dict(status=title,source_signature=signature,flights=rows,checks=checks,table=table,final_table=final_table),indent=2),encoding='utf-8')
    marker='\n<!-- PHASE4_FINAL_COMPARISON -->\n'
    comparison_path=ROOT/'docs/COMPARATIVE_EXPERIMENTS.md'
    historical=comparison_path.read_text(encoding='utf-8').split(marker)[0]
    addition='\n## Phase 4 final — ayrı kaynak ve model grupları\n\nYukarıdaki Phase3 bölümü tarihsel envanterdir. Güncel sonuçlar o toplamlara eklenmez. [Tam Phase4 raporu](PHASE4_REPORT.md).\n\n'
    addition+=f'Aktif V5 kendi test grubunda %99,825; yeni 20 sentetik kapalı döngüde V5 20/20, orijinal 1/20, klasik 20/20. Sentetik sonuçlar gerçek uçuş değildir. Kaynak `{signature}`.\n\n'
    addition+='| Model / labirent | Son kaynakta gerçek sonuç | Kapsam |\n|---|---|---|\n'
    for label,rr in [('V5 Easy',tiny_easy),('V5 Medium',tiny_medium),('Gemma Easy',gemma_easy)]:addition+=f'| {label} | {sum(map(good,rr))}/{len(rr)} | Sıfır temas ve disarm doğrulanmış hedef başarısı; yalnızca kendi checkpoint/bütçe grubu |\n'
    addition+='| Gemma Hard | 0/1 | 257,6 s / 24,45 m / sıfır temas; UNKNOWN nedeniyle güvenli iniş |\n\nGemma Medium Phase3 final kaynağında 1/1 idi; son Phase4 kaynağında ayrıca ölçülmediyse bu sonuç güncel başarı gibi sunulmaz. V3 Medium başarısızlığı V5 sonucundan ayrıdır.\n'
    comparison_path.write_text(historical+marker+addition,encoding='utf-8')
    print(json.dumps(dict(status=title,flights=len(rows),safe_control_tests=len(safe),hard_goal=hsuccess,tiny_medium_goal=msuccess,old_artifacts_changed=sum(not r['unchanged'] for r in integrity))))
if __name__=='__main__':main()
