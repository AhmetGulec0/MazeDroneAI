# Demo kılavuzu

## Phase 4 — Tek komutla yerel panel

```powershell
& "C:\ProjeX\MazeDroneAI\scripts\start_dashboard.ps1"
```

Masaüstündeki **MazeDrone AI** kısayolu veya bu komut aynı yerel paneli açar. Varsayılan **Easy + TinyStories V5** seçimini koruyup **Simülasyonu Başlat** ve sonra **Görevi Başlat** düğmelerini kullanın. Gerçek Gazebo GUI, telemetri, LiDAR ve V5 token kararları birlikte çalışır. Gazebo penceresi arka planda kalırsa görev çubuğundan öne alın. Classical seçeneği akademik karşılaştırmadır. Güncel sensör/PX4 kararlılığı ve hover doğrulanmadan karar döngüsü başlamaz. Başarısız kalkışlar kayıt altında kalır. **Güvenli Durdur** ile kontrollü iniş isteyin; gerçek disarm görülünce simülasyonu kapatın. Paneli de kapatmak için aynı scripti `-Stop` ile çalıştırın. [Ayrıntılı kullanım](USER_GUIDE.md) ve [güncel gerçek sonuçlar](PHASE4_REPORT.md) bu aşamanın ölçümlerini içerir.

Görev kontrol ekranı canlı veridir; geçmiş detayları **KAYIT İNCELEME · CANLI DEĞİL** etiketi taşır. Eğitim doğruluğu uçuş başarısı olarak sunulmaz. Kaynak/checkpoint/kontrol sürümleri farklı deneyler birleştirilmez. Hard garantili sunum değildir; gerçek denemede UNKNOWN nedeniyle güvenli iniş yaptı. V5 Medium'un 39 karar içeren gerçek görevi 817,3 s / 128,93 m / sıfır temas ile tamamlandı. Başarılı Easy/Medium kayıtları geçmiş ekranında açılabilir. V5 ağırlığı sabittir; yeni eğitim gerekmez.

Aşağıdaki Phase 3 komutları eski çalışma biçimini korumak için bırakılmıştır.

## Phase 3 model seçimi

Son sürüm, kalkış öncesi onboard konumu referans alan sınırlı HOVER kontrolünü kullanır. Önceki heading-only sürüm ile son kontrolün gerçek uçuşları raporda ayrı tutulur. Windows komutunun gerçek başarı/iniş kanıtı `results/phase3/windows-demo-verification.json` içindedir.

Kabul durumu PARTIAL'dır. Yeni kontrolün bir denemesinde LLM henüz karar vermeden otomatik kalkışta aşırı kayma ve üç temas yaşandı; sonrasında toparlanma reddedilip iniş/disarm yapıldı. Başarılı demo kayıtları bütün kalkışların güvenilir olduğunu kanıtlamaz. Bu gözlenen sorun ve Hard sensör sınırı final raporunda açık engel olarak yer alır.

```powershell
& "C:\ProjeX\MazeDroneAI\scripts\start_demo.ps1" -Maze easy -Mode navigate -Model gemma
& "C:\ProjeX\MazeDroneAI\scripts\start_demo.ps1" -Maze medium -Mode navigate -Model gemma
& "C:\ProjeX\MazeDroneAI\scripts\start_demo.ps1" -Maze hard -Mode navigate -Model gemma
& "C:\ProjeX\MazeDroneAI\scripts\start_demo.ps1" -Maze easy -Mode navigate -Model tinystories
& "C:\ProjeX\MazeDroneAI\scripts\start_demo.ps1" -Maze medium -Mode navigate -Model tinystories
& "C:\ProjeX\MazeDroneAI\scripts\start_demo.ps1" -Maze hard -Mode navigate -Model tinystories
# Açık akademik karşılaştırma; ana LLM çözümü değildir:
& "C:\ProjeX\MazeDroneAI\scripts\start_demo.ps1" -Maze medium -Mode navigate -Model classical
```

Varsayılan `-Model legacy` Phase 2 davranışını korur. Phase 3 modlarında sonuçlar `results/phase3/flights/<mission_id>/` içine, eski modda `results/phase2/` içine yazılır. Her görev gerçek uçuş başlatır; eşzamanlı görev kilidi vardır. `-Timeout 600` görev sınırını seçer; varsayılan Windows sınırı 900 saniyedir. Gemma yerel Ollama modelini, TinyStories `config/tinystories_active.json` içindeki checkpoint/hash'i kullanır. Eksik model veya bozuk hash durumunda başka modele geçilmez. Phase 3 kalkıştan sonra yeni bir rota seçmeden mevcut pozisyon/yön hedefinin oturmasını fiziksel HOVER ile bekler.

TinyStories hazırlığı için [eğitim kılavuzu](TINYSTORIES_TRAINING.md) ve [model kartı](MODEL_CARD.md). Terminalde kaynak tasarruflu gerçek uçuş eşdeğeri:

```bash
bash scripts/demo.sh medium navigate headless gemma 600
bash scripts/demo.sh easy navigate headless tinystories 600
# Sıralı deneyler: başarısızlar korunur, önceki tamamlanmış girişimler tekrar sayılır.
~/MazeDroneAI/.venv/bin/python scripts/run_phase3_experiments.py --repetitions 3 --timeout 600
```

Gerçek sonuç ve sınırlamalar [Phase 3 raporundadır](PHASE3_REPORT.md). Headless deney bir GUI görsel doğrulaması sayılmaz. Eğitimin yüksek sentetik doğruluğu uçuş garantisi değildir.

Başlatma kilidi simülasyon hazırlığı ve uçuş boyunca tutulur; ikinci başlatıcı mevcut simülasyonu yeniden başlatmadan reddedilir. Sonuç yazmadan başarısız olan bir başlatmada deney kuyruğu durur. `results/phase3/frozen/` altındaki kaynak ZIP'i ve SHA256 manifesti her yeni görev kaydına bağlanır. Kaynak sürümleri farklı deneyler raporda ayrı tutulur.

Hard'da 30 m LiDAR menzili ve katı UNKNOWN vetosu iki yaklaşık 33,8 m koridor görünümünde ilerlemeyi engelliyor. TinyStories Medium'da gerçek başarısız uçuşlar var. Demo komutunun başlaması labirentin başarıyla çözüleceği anlamına gelmez; görev sonucu summary.json içinden okunmalıdır. Ayrıntılı teşhis ve değiştirilmemiş güvenlik sınırları karşılaştırma raporundadır.

## Korunan Phase 2 kullanımı

Windows PowerShell, proje klasöründe:

```powershell
cd C:\ProjeX\MazeDroneAI
.\scripts\start_demo.ps1 -Maze easy -Mode navigate
```

Bu komut yalnızca projeye ait önceki simülasyonu durdurur, Easy Maze ve PX4'ü yeniden başlatır, yerel Ollama köprüsünü hazırlar ve gerçek uçuş görevini çalıştırır. Modelin Phase 1'de indirilmiş olması gerekir. Uçuş testinde `-Mode flight-test` kullanılır. Medium/Hard için `-Maze medium` veya `hard` seçilir; bu dünyalarda tam otonom başarı ayrıca doğrulanmalıdır.

Ubuntu'da bağımsız başlatma:

```bash
cd /mnt/c/ProjeX/MazeDroneAI
bash scripts/start_maze.sh easy
# İkinci terminal:
~/MazeDroneAI/.venv/bin/python scripts/run_mission.py --maze easy --mode flight-test
# veya:
~/MazeDroneAI/.venv/bin/python scripts/run_mission.py --maze easy --mode navigate
```

Phase 2 sonunda Gazebo sahnesi, X500 modeli, üstten ve perspektif görünümler Computer Use ile görsel olarak doğrulandı. İlk siyah sahne sorunu standart GzSceneManager ve kamera eklentileri eklenerek giderildi. Perspektif varsayılandır; kamera konumları config/mazes/*.json içindedir. Yakın X500 incelemesi için `scripts/set_camera.py --maze easy --view start` kullanılabilir.

Güvenli görev durdurma:

```powershell
wsl -d Ubuntu-24.04 -u mazedrone -- bash /mnt/c/ProjeX/MazeDroneAI/scripts/stop_mission.sh
```

Görev durdurma isteği hover/iniş sürecini tetikler. Drone disarm olmadan fizik simülasyonunu kapatmayın. Tam kapatma:

```powershell
wsl -d Ubuntu-24.04 -u mazedrone -- bash /mnt/c/ProjeX/MazeDroneAI/scripts/stop_simulation.sh
```

Sonuçlar `results/phase2/<mission_id>/summary.json`, events.jsonl ve telemetry.csv içindedir. `COMPLETED` ancak hedef/flight-test tamamlanması ve iniş/disarm doğrulamasıyla verilir. Başarısız denemeler silinmez. Yerel testler: `python -m pytest -q`; Linux SDF/topoloji kontrolü: `python3 scripts/validate_mazes.py`. Mock testler gerçek uçuş kanıtı değildir.

Gerçek bağlantı hatası güvenlik deneyi: `bash scripts/demo.sh easy llm-failure-test headless`. Bu mod gerçek kalkıştan sonra sağlayıcı isteğini kapalı yerel 11436 portuna yönlendirir; çalışan Ollama sunucusunu kapatmaz. Beklenen görev sonucu FAILED, kontrol sonucu ise gerçek HOVERING doğrulaması ve güvenli iniştir. Bu deney bir otonom başarı olarak sayılmaz.

Kamera seçimi (GUI açıkken): `python3 scripts/set_camera.py --maze easy --view top` veya `--view perspective`. Araç yalnızca `/gui/move_to/pose` servisini kullanır; drone entity konumunu değiştirmez.
