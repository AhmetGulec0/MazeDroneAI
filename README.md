# MazeDroneAI — ArduPilot, Gazebo Harmonic ve TinyStories V5

## Final demo — ArduPilot ve Gazebo V2

Ana gösterimler **Easy V2** ve **Medium V2**. İkisi de ArduCopter 4.7.3 ile hedefe ulaştı ve güvenli iniş yaptı. **Hard V2** deneysel seçenektir ve kayıtlı uçuş hedefe ulaşmadan güvenli inişle sonlandı. Fiziksel drone doğrulanmadı.

Klonu seçtiğiniz klasöre açın. Windows, WSL Ubuntu-24.04 (mazedrone kullanıcısı), Gazebo Harmonic, MAVSDK 4.4 ve TinyStories ortamı gerekir. [ArduPilot kurulum kılavuzu](docs/INSTALLATION.md#temiz-klondan-ardupilot-easy-v2), hazır WSL ortamlarının ve klondaki Iris LiDAR tanımının kullanımını açıklar. WSL'de `bash integrations/ardupilot_sitl/setup.sh` ArduCopter SITL ve Gazebo eklentisini hazırlar. Kurulu WSL ortamı ve derlenmiş SITL kaynak ZIP'ine dahil değildir.

- **MazeDrone AI** masaüstü kısayolu veya `Start-MazeDrone-ArduPilot.cmd` Easy V2 görevini doğrudan başlatır ve logs/ dizinini hazırlar.
- Paneli PowerShell'de `./scripts/start_dashboard.ps1` ile açın. Panel ortamı ilk kurulumda WSL'de `bash scripts/setup_dashboard.sh` ile hazırlanır. Panelde Easy V2 veya Medium V2, TinyStories ve **ArduPilot ile Başlat** seçilir.
- Türkçe yazılı komutlar TR-Dron-Ek Ek2 INT8 ve C99 ile çözümlenir, önizleme ve açık onay istenir. Deneysel Realtek/Vosk girişi kardeş BinaryLED-AI projesindeki yerel ses ortamını kullanır. [Komutlar ve lisans](integrations/turkish_commands/README.md)

## Bağımsız akademik inceleme

[V5 ham eğitim geçmişi, baseline, checkpoint zinciri, veri ayrımları, Easy V2 ve Medium V2 LLM kararları ve tarihsel test girdileri](docs/V5_REVIEW_EVIDENCE.md).

## Önceki PX4 kayıtları

## Phase 4 — Türkçe yerel görev kontrol paneli

FastAPI + SSE + React/TypeScript paneli, gerçek PX4/Gazebo/LiDAR görev işçisine bağlıdır. Koyu temalı görev kontrolü, canlı harita ve polar LiDAR, modelin ham kararları, kaynak grupları ayrılmış karşılaştırma, gerçek eğitim grafikleri ve ham CSV/JSONL geçmişi içerir. Kalkışta kararlılık kapısı ve kademeli Offboard yükselişi; Hard için menzil dışı ölçüme dayalı sınırlı ilerleme eklendi. Aktif TinyStories V5, kendi ayrı test grubunda %99,825 doğruluk ve yeni 20 sentetik kapalı döngü görevinde 20/20 verdi. Bunlar gerçek uçuş başarısı değildir. Önceki V2/V3/V4 ağırlıkları ve sonuçları korunur.

Bu bölüm eski PX4 panel sürümünü anlatır. Varsayılan sunum Easy + TinyStories V5'tir; simülasyon düğmesi gerçek Gazebo GUI'yi de başlatır. V5 Medium gerçek görevinde hedefe ulaşıldı: 39 karar, 817,3 s, 128,93 m, sıfır temas ve native disarm. Final Easy tekrarları ve ayrı Gemma sonuçları Phase4 raporundadır. Hard hedef başarısı doğrulanmadı; geçici UNKNOWN durumunda güvenli iniş açık akademik sınırlılıktır.

```powershell
.\scripts\start_dashboard.ps1
# Aktif görev varsa önce kontrollü iniş; ardından proje simülasyonu ve panel kapanışı:
.\scripts\start_dashboard.ps1 -Stop
```

[Phase 4 sonuçları ve 25 maddelik kabul tablosu](docs/PHASE4_REPORT.md), [kullanım](docs/USER_GUIDE.md), [panel mimarisi](docs/DASHBOARD_ARCHITECTURE.md), [güvenlik düzeltmeleri](docs/SAFETY_FIXES.md). Eski PowerShell demo komutları ve checkpoint'ler korunur. Aşağıdaki Phase 3/2 bölümleri önceki aşamaların tarihsel sonuçlarıdır.

## Phase 3 — Gözlem hafızası ve gerçek TinyStories fine-tuning

Gözleme dayalı topolojik hafıza, döngü/çıkmaz sinyalleri, gerçek 260.032 parametreli TinyStories yükleyicisi, 15.000/3.000/3.000 topoloji ayrımlı sentetik veri ve üç seed ile autoregressive eğitim eklendi. Gerçek PX4/LiDAR uçuşları ile sentetik doğruluk ayrı raporlanır: [25 maddelik Phase 3 raporu](docs/PHASE3_REPORT.md), [karşılaştırmalar ve grafikler](docs/COMPARATIVE_EXPERIMENTS.md), [model](docs/MODEL_CARD.md), [veri](docs/DATASET_CARD.md), [hafıza](docs/NAVIGATION_MEMORY.md), [eğitim](docs/TINYSTORIES_TRAINING.md).

```powershell
.\scripts\start_demo.ps1 -Maze easy -Mode navigate -Model gemma
.\scripts\start_demo.ps1 -Maze medium -Mode navigate -Model gemma
.\scripts\start_demo.ps1 -Maze hard -Mode navigate -Model gemma
.\scripts\start_demo.ps1 -Maze easy -Mode navigate -Model tinystories
```

`-Model classical` yalnızca açık akademik baseline'dır; ana LLM modlarına fallback yapılmaz. `-Model` verilmezse çalışan Phase 2 `legacy` davranışı seçilir. TinyStories için ayrı Linux `training-venv` ve seçili checkpoint gerekir; dosya/hash hatasında görev açıklayıcı hata verir. [Demo kılavuzu](docs/DEMO_GUIDE.md) bütün seçenekleri açıklar.

Phase 3 kabul durumu **PARTIAL**: gerçek Easy ve Gemma Medium görevleri tamamlandı. Bir denemede ilk LLM kararından önce otomatik kalkış sırasında üç temas oluştu; kalkış/estimatör güvenilirliği açık engeldir. Hard'da 30 m LiDAR/UNKNOWN gözlem sınırı, TinyStories Medium'da kapalı döngü genelleme sorunu var. Güncel kaynak, kalkış kontrolü ve geliştirme denemeleri ayrı raporlanır; sentetik doğruluk uçuş başarısı sayılmaz. Dashboard geliştirilmedi.

## Phase 2 — Gerçek uçuş ve LLM navigasyonu

Üç Gazebo labirenti, gerçek MAVSDK Offboard kontrolü, Gazebo Transport LiDAR sektörleri, modelden bağımsız LLM arayüzü, deterministik güvenlik veto katmanı ve JSONL/CSV görev kayıtları eklendi. Son durum ve bütün başarılı/başarısız denemeler [Phase 2 raporunda](docs/PHASE2_REPORT.md); [demo kılavuzu](docs/DEMO_GUIDE.md), [mimari](docs/NAVIGATION_ARCHITECTURE.md), [labirentler](docs/MAZE_DESIGN.md), [LLM](docs/LLM_INTEGRATION.md) ve [TinyStories fizibilitesi](docs/TINYSTORIES_FEASIBILITY.md) ayrıca açıklanır.

```powershell
cd C:\ProjeX\MazeDroneAI
.\scripts\start_demo.ps1 -Maze easy -Mode navigate
```

Bu komut gerçek simülasyon uçuşu başlatır. Güvenli durdurma: `wsl -d Ubuntu-24.04 -u mazedrone -- bash /mnt/c/ProjeX/MazeDroneAI/scripts/stop_mission.sh`. Görev devam ederken simülasyon yeniden başlatılmaz. Kabul testlerinde kaynak kullanımı için `bash scripts/demo.sh easy navigate headless` kullanılabilir; GUI görsel testi yerine sayılmaz.

Ankara Üniversitesi Yapay Zekâ ve Veri Mühendisliği dersi için Gazebo fizik motoru, PX4 SITL ve yerel Gemma 3 4B ile labirent çözen drone projesinin ortam temeli.

Güncel gerçek sistem sonuçları: [Phase 1 raporu](docs/PHASE1_REPORT.md). Kurulum ve doğrulama: [INSTALLATION](docs/INSTALLATION.md). Bileşenler: [ARCHITECTURE](docs/ARCHITECTURE.md).

## Çalışma alanları

Windows kaynak deposu: `C:\ProjeX\MazeDroneAI`. Ubuntu karşılığı: `/mnt/c/ProjeX/MazeDroneAI`.
PX4, derleme çıktıları ve Linux Python ortamları: `/home/mazedrone/MazeDroneAI/`. Büyük derlemeler Windows bağlı diskinde yapılmaz. Ollama Windows üzerinde yalnızca `127.0.0.1:11434` dinler. Kaynak kodu ve ölçüm çıktıları Windows deposunda erişilebilir.

## Kullanım

Ubuntu terminalinde, `mazedrone` kullanıcısıyla:

```bash
cd /mnt/c/ProjeX/MazeDroneAI
bash scripts/setup_environment.sh
bash scripts/start_simulation.sh
```

İkinci Ubuntu terminalinde:

```bash
cd /mnt/c/ProjeX/MazeDroneAI
bash scripts/check_simulation.sh
~/MazeDroneAI/.venv/bin/python scripts/check_telemetry.py
~/MazeDroneAI/.venv/bin/python -m pytest -q
bash scripts/stop_simulation.sh
```

Windows PowerShell:

```powershell
cd C:\ProjeX\MazeDroneAI
.\scripts\check_environment.ps1
.\.venv\Scripts\python.exe scripts/check_llm.py
```

`check_llm.py` gerçek modele açıkça sentetik olarak etiketlenen sözleşme testi gönderir. Gazebo sensörü yerine sahte veri üretmez; uçuş komutu göndermez. İlk istek ve sıcak istek ayrı ölçülür; ilk istek her zaman tam soğuk yükleme demek değildir. `results/llm.json` model digest'ini, sunucu sürümünü, zamanları ve `/api/ps` GPU ayırmasını kaydeder.

## Güvenlik sınırı

LLM yüksek seviyeli bir eylem önerir; sürekli kontrol ve stabilizasyon PX4 sorumluluğundadır. Şema doğrulaması hareketin güvenli olduğunu kanıtlamaz. Phase 1 hiçbir arm, kalkış, offboard veya motor komutu göndermez. Telemetri yalnızca Linux'taki proje SITL ikilisi çalışıyorsa ve loopback UDP uç noktasında denenir. Gerçek drone, seri port ve uzak MAVLink adresi parametreleri yoktur.

Ölçülmeyen yön, NaN, sonsuzluk, menzil dışı ve eski veri güvenli boş alan sayılmaz. Phase 2'de gerçek labirent dünyaları, uçuş kontrolü, ziyaret geçmişi ve LLM görev akışı uygulanıp Easy Maze'de doğrulandı. Streamlit ve daha geniş algoritma/genelleme değerlendirmeleri sonraki aşamadadır.

## Sürüm politikası

Hedefler `config/versions.json` ve `requirements.txt` içindedir. PX4 v1.16.0 commit'i ve alt modülleri sabitlenir; Ubuntu 24.04 ve Gazebo Harmonic ABI ailesi kullanılır. Ubuntu/Gazebo tam paket revizyonları kurulum sonunda `results/ubuntu-packages.lock` içine, Python çözümü `results/python-lock.txt` içine alınır. Bu manifestler üretilmeden tam tekrar üretilebilir kurulum iddiası yoktur. ROS 2 Jazzy yalnızca ihtiyaç oluştuğunda eklenecektir.
