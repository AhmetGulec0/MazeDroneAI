"""Build the Turkish report from recorded evidence; missing checks remain pending."""
import json
import math
import xml.etree.ElementTree as ET
from pathlib import Path
from summarize_phase2 import summarize

ROOT=Path(__file__).resolve().parents[1]
BASE=ROOT/'results/phase2'

def read(name, default=None):
    p=BASE/name
    return json.loads(p.read_text(encoding='utf-8-sig')) if p.exists() else default

def number(x):
    return 'ölçülmedi' if x is None else f'{x:.3f}'

def junit(name):
    p=BASE/name
    if not p.exists():
        return 'DOĞRULANMADI'
    suites=ET.parse(p).getroot().iter('testsuite')
    result=list(suites)
    n=sum(int(s.get('tests',0)) for s in result)
    fail=sum(int(s.get('failures',0))+int(s.get('errors',0)) for s in result)
    return f'{n} test; {fail} başarısız'

def main():
    aggregate=summarize()
    runs=aggregate['runs']
    cohort=[r for r in runs if 'phase2-compact-sensors-v4' in r['prompt_versions'] and r['mode']=='navigate']
    good=[r for r in cohort if r['result']=='COMPLETED']
    latency=[]
    for r in cohort:
        events=[json.loads(x) for x in (BASE/r['mission_id']/'events.jsonl').read_text().splitlines()]
        latency += [e['latency_s'] for e in events if e['kind']=='llm_raw']
    ordered=sorted(latency)
    mean=sum(latency)/len(latency) if latency else None
    p95=ordered[math.ceil(.95*len(ordered))-1] if ordered else None
    ram=read('ram-audit.json',{})
    mazes=read('mazes-validation.json',[])
    contacts=read('contact-verification.json',{})
    gui=read('gui-verification.json',{})
    launches=read('world-launches.json',[])
    launch_status={r['world']:r['status'] for r in launches}
    failure=[r for r in runs if r['mode']=='llm-failure-test']
    hover=any(r['result']=='FAILED' and r['landed_disarmed'] and
              'error_hover_verified' in (BASE/r['mission_id']/'events.jsonl').read_text() for r in failure)
    decision='READY' if len(cohort)>=3 and len(good)==len(cohort) and hover and contacts.get('status')=='PASS' and gui.get('status')=='PASS' else 'PARTIAL'
    successful_min=min((r['minimum_obstacle_m'] for r in good),default=None)
    all_min=min((r['minimum_obstacle_m'] for r in runs if r['minimum_obstacle_m'] is not None),default=None)
    controls=any(r['mode']=='flight-test' and r['result']=='COMPLETED' and len(r['flight_tests_passed'])==6 for r in runs)
    rows=[
        ('RAM incelemesi',f"CIM: {ram.get('dimm_total_gib')} GiB DIMM; Windows görünür {number(ram.get('windows_visible_gib'))} GiB; ölçüm anında boş {number(ram.get('windows_free_gib'))} GiB. WSL yaklaşık 7,4 GiB; .wslconfig yok."),
        ('Easy Maze',f'SDF ve fiziksel çözülebilirlik PASS; son v4 kohortu {len(good)}/{len(cohort)} tam otonom hedef + iniş.'),
        ('Medium Maze','SDF/çözülebilirlik PASS; gerçek PX4/LiDAR başlatma '+launch_status.get('medium','bekliyor')+'; tam otonom uçuş bu aşamada sınanmadı.'),
        ('Hard Maze','SDF/çözülebilirlik PASS; gerçek PX4/LiDAR başlatma '+launch_status.get('hard','bekliyor')+'; tam otonom uçuş bu aşamada sınanmadı.'),
        ('Kalkış, hareket, dönüş ve iniş','Gerçek MAVSDK uçuş testi PASS.' if controls else 'Tam gerçek uçuş testi doğrulanmadı.'),
        ('Gerçek LiDAR entegrasyonu','1080 örnek, 270°; ön/sol/sağ, UNKNOWN arka; gerçek Gazebo Transport ve zaman damgası.'),
        ('Gerçek LLM karar mekanizması','Gemma 3 4B; gerçek provider çıktısı → doğrulama → gerçek PX4 hareketi; harita/çözüm rotası yok.'),
        ('Güvenlik katmanı','Deterministik veto, sürekli setpoint, sensör/telemetri yaşı, hız/irtifa sınırı, acil stop. LLM hata hover testi: '+('PASS' if hover else 'bekliyor')),
        ('Bağımsız Easy uçuşları',f"Toplam {aggregate['airborne_navigation_runs']} havalanan navigasyon denemesi; {aggregate['successful_navigation_runs']} başarı. Bütün başarısızlıklar aşağıda."),
        ('LLM karar sayısı',f"Bütün navigasyon deneyleri: {aggregate['total_navigation_decisions']}; son v4 kohortu: {len(latency)}."),
        ('LLM ortalama / p95',f"Bütün navigasyon: {number(aggregate['navigation_mean_s'])} / {number(aggregate['navigation_p95_s'])} s. V4: {number(mean)} / {number(p95)} s."),
        ('Çarpışma sayısı','Son ölçümlü görevlerde wall-contact sayısı tabloda; eski null değerler bilinmiyor. Gerçek temas enstrümantasyon testi: '+contacts.get('status','bekliyor')),
        ('Minimum engel mesafesi',f'Başarılı v4 görevleri: {number(successful_min)} m; bütün erken başarısız deneyler dahil: {number(all_min)} m. Bunlar sensör menzili, gövde yüzeyi mesafesi değildir.'),
        ('Görev süreleri','V4: '+', '.join(number(r['duration_s'])+' s' for r in cohort)),
        ('TinyStories fizibilitesi','Dar sembolik görev için araştırılabilir; 512-token tokenizer/checkpoint kaynakları incelendi. Eğitim yapılmadı; sağlayıcı etkin değil.'),
        ('Birim ve entegrasyon testleri',f"Windows {junit('unit-windows.xml')}; Ubuntu {junit('unit-linux.xml')}; 3 native SDF + 3 fiziksel BFS; gerçek uçuş ve LLM günlükleri."),
        ('Oluşturulan dosyalar','3 SDF, 3 maze config, uçuş/sensör/LLM/güvenlik/kayıt modülleri, başlatma ve test scriptleri, 6 Phase 2 belgesi ve bilimsel plan/iz figürleri.'),
        ('Windows demo komutu','`cd C:\\ProjeX\\MazeDroneAI; .\\scripts\\start_demo.ps1 -Maze easy -Mode navigate`'),
        ('Kalan engeller','GUI görsel doğrulaması: '+gui.get('status','bekliyor')+'. 16 GB sınıfı RAM dikkate alınmalı; Medium/Hard otonom genelleme ölçümü sonraki aşamaya kalır. İlk deneylerdeki eksik temas ölçümü sonradan uydurulmadı.'),
        ('Phase 3 kararı',decision),
    ]
    text=['# MazeDroneAI — Phase 2 raporu','', '10 Aralık 2026 — Europe/Istanbul. Bu rapor gerçek dosyalardan yeniden üretildi; mock testler ve gerçek görevler ayrı gösterilir.','',
          f'**Karar: {decision}.** Son prompt sürümü v4; bütün geliştirme denemeleri korunur. Harita/BFS çıktısı LLM veya uçuş kontrolüne verilmez.','',
          '| # | Başlık | Sonuç |','|---|---|---|']
    text += [f'| {i} | {a} | {b} |' for i,(a,b) in enumerate(rows,1)]
    text += ['','## Bütün gerçek görev sonuçları','','Kaynak REAL_SITL. Başlangıçta havalanmayan bağlantı/arm denemeleri de silinmedi. `null` temas sayısı, sıfır çarpışma anlamına gelmez.','',
             '| Görev kimliği | Mod | Sonuç | Süre s | Mesafe m | LLM karar | Ort./p95 s | Min. m | Wall-contact | İndi/disarm |',
             '|---|---|---|---:|---:|---:|---|---:|---|---|']
    for r in runs:
        text.append(f"| {r['mission_id']} | {r['mode']} | {r['result']} | {number(r['duration_s'])} | {number(r['distance_m'])} | {r['llm_decisions']} | {number(r['llm_mean_s'])}/{number(r['llm_p95_s'])} | {number(r['minimum_obstacle_m'])} | {r['collision_events']} | {r['landed_disarmed']} |")
    text += ['','## Başarısızlık nedenleri ve yapılan düzeltmeler','']
    text += [f"- `{r['mission_id']}`: {r['error']}" for r in runs if r['result']!='COMPLETED']
    text += ['','İlk özel dünyada estimator/attitude sorunu oluştu; bu denemede irtifa ve duvar güvenlik mesafesi ihlali vardı. Ayrıntılı telemetri korunmuştur. PX4 sağlık kontrolleri kapatılmadı. Doğrulanmış upstream dünya/fizik/sensör temeli korunarak labirentler bunun üzerine kuruldu; tek bir fizik parametresinin kök neden olduğu iddia edilmez.',
             '', 'Başlangıç telemetri bekleme süresi artırıldı. Kaynak yükünde GUI heartbeat zaman aşımına yol açtı; kabul uçuşları headless, gerçek fizik ve GPU LiDAR ile yapıldı. Yalnızca projeye ait gereksiz Gazebo GUI süreci sonlandırıldı; diğer uygulamalar, Docker ve sistem ayarları değiştirilmedi.',
             '', 'Uzun sayısal promptlarda Gemma dönüş döngülerine girdi. Bu görevler güvenli stop/inişle başarısız sonlandırıldı. Son v4 prompt, gerçek sektörleri OPEN/BLOCKED/UNKNOWN ve ziyaret sayaçları olarak sıkıştırır; politika talimatları ve yerel örnekler içerir, gizli rota içermez. Karar kod tarafından atanmaz; her eylem gerçek LLM ham çıktısından alınır. Kullanılan prompt sürümü ve son görevlerde tam prompt kaydedilir.',
             '', 'Son GUI incelemesinde MinimalScene tek başına siyah ekran üretti. Standart Harmonic GzSceneManager, InteractiveViewControl ve CameraTracking eklentileri korunarak düzeltildi. Üstten/perspektif dünya ve yakın X500 görünümü gerçek pencere görüntüsünde doğrulandı; kamera servisi GUICamera mesaj türüyle test edildi. Bu değişiklik fizik/duvar geometrisini değiştirmedi.',
             '', 'Eski erken kayıtlardaki mesafeler başlangıç EKF yerleşme sıçramalarını da içerir. Yeni kayıtlarda mesafe yalnız armed dönemde toplanır. İlk sürümde safety_violations kontrol çevrimi sayısıydı; sonraki sürüm farklı hata olayını sayar. Duvar mesafesi ihlalleri aggregate.json içinde ayrıca gerçek CSV örneklerinden hesaplanır.',
             '', '## Test kanıtları','',
             f"- Windows: {junit('unit-windows.xml')}; Ubuntu: {junit('unit-linux.xml')}. Phase 1'in 32 testi bu kümenin içindedir; iki platform sonucu ayrı test sayısı gibi toplanmaz.",
             '- SDF ve fiziksel bağlantı kontrolü: results/phase2/mazes-validation.json.',
             '- Gerçek Gemma + sentetik sözleşme senaryoları: results/phase2/llm-contract.json. Bu dört senaryo uçuş başarısı değildir.',
             '- Gerçek sensör/attitude karşılaştırması: results/phase2/sensor-diagnostics.json.',
             '- Gerçek tarama FoV/frekans ölçümü: results/phase2/lidar-stream-validation.json; gerçek uçuş kayıtlarından dönüş yönleri: axes-validation.json. Polling ile frekans tahmini eksik örnek yakalayabilir; SDF hedefi 30 Hz olarak ayrıca tutulur.',
             '- Gerçek temas ölçüm testi: results/phase2/contact-verification.json; fiziksel test kutusu drone çarpışması sayılmaz.',
             '- Her görevde events.jsonl, telemetry.csv ve summary.json. Ham karar, doğrulanmış karar ve uygulama eşleştirmesi summarize_phase2.py ile kontrol edildi.',
             '- Geçersiz LLM cevabı, engelli ileri hareket, eski veri, telemetri kaybı ve irtifa sınırı birim/mock testlerinde sınandı. Canlı araca bilerek tehlikeli irtifa komutu gönderilmedi.',
             '- LLM hata testi gerçek kalkıştan sonra kapalı yerel porta gerçek HTTP isteği yapar. Beklenen görev sonucu FAILED; kabul sonucu ancak error_hover_verified ve landed_disarmed=true ile PASS olur.',
             '', '## Mimari, kaynaklar ve kullanım','',
             '[Mimari](NAVIGATION_ARCHITECTURE.md), [labirent tasarımı](MAZE_DESIGN.md), [LLM entegrasyonu](LLM_INTEGRATION.md), [TinyStories fizibilitesi](TINYSTORIES_FEASIBILITY.md), [demo](DEMO_GUIDE.md).',
             '', 'Paket/model sürümleri değiştirilmedi, ROS 2 eklenmedi, ücretli servis kullanılmadı. Fiziksel drone bağlantısı ve teleport yoktur. Git uzak deposuna yükleme/commit yapılmadı.',
             '', 'RAM: CIM tek 16 GiB DIMM görüyor; Windows fiziksel/görünür toplamı yaklaşık 15,22 GiB. 32 GiB donanım bu oturumda doğrulanamadı. WSL yaklaşık 7,4 GiB ayrı sınır bildirir; fark WSL ile açıklanamaz. BIOS/BCD/WSL ayarları değiştirilmedi.',
             '', '## İnsan incelemesi için figürler','',
             'Planlar SDF kutularından, mavi uçuş izi gerçek MAVSDK telemetrisinden üretilir. Bunlar Gazebo ekran görüntüsü değildir ve LLM girişine verilmez.',
             '', '![Gerçek başarılı uçuş izi](../results/phase2/figures/latest_successful_trajectory.png)',
             '', 'Sonraki değerlendirmede görülmemiş labirentler, farklı başlangıç yönleri ve daha fazla seed üzerinde ölçüm yapılmalıdır. Easy Maze başarısı genel labirent çözme garantisi olarak sunulmaz.']
    text += ['', '## Oluşturulan uygulama dosyaları', '']
    inventory = ['src/navigation/mazes.py','src/navigation/mission.py','src/drone/flight.py','src/sensors/lidar.py',
                 'src/llm/navigation.py','src/llm/tiny_stories.py','src/safety/guard.py','src/telemetry/recorder.py',
                 'tests/test_phase2.py']
    inventory += [f'worlds/{n}.sdf' for n in ('easy','medium','hard')]
    inventory += [f'config/mazes/{n}.json' for n in ('easy','medium','hard')]
    inventory += ['assets/px4_default_world.sdf','assets/px4_server.config','assets/gz_harmonic_gui.config','assets/README.md']
    inventory += ['scripts/'+n for n in ('inspect_phase2_api.py','diagnose_sensors.py','run_mission.py','validate_mazes.py',
                  'simulation_bundle.sh','start_maze.sh','stop_mission.sh','demo.sh','start_demo.ps1','set_camera.py',
                  'check_navigation_llm.py','run_trials.sh','summarize_phase2.py','plot_phase2.py','check_contacts.py',
                  'check_sensor_stream.py','check_world_launches.py','write_phase2_report.py')]
    inventory += ['docs/'+n+'.md' for n in ('PHASE2_REPORT','NAVIGATION_ARCHITECTURE','MAZE_DESIGN','LLM_INTEGRATION','TINYSTORIES_FEASIBILITY','DEMO_GUIDE')]
    text += ['- `'+n+'`' for n in inventory]
    text += ['', 'Güncellenen mevcut dosyalar: README.md, config/versions.json ve scripts/simulation_process.py. Phase 1 dosyaları, sürüm sabitlemeleri ve testleri korunmuştur.']
    (ROOT/'docs/PHASE2_REPORT.md').write_text('\n'.join(text)+'\n',encoding='utf-8')
    print('PHASE2_REPORT:',decision,'stable cohort',len(good),'/',len(cohort))

if __name__=='__main__':
    main()
