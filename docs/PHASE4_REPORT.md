# MazeDrone AI — Phase 4 raporu

Son üretim: 2026-12-11T05:44:55.082792+03:00

Genel kabul: **PARTIAL**. Bu rapor gerçek kalıcı JSON/CSV/JSONL kayıtlarından yeniden üretilir. Başlangıçta verilen 34 Phase3 deney korunur; farklı kaynak sürümleri birleştirilmez.

Son sabit navigasyon kaynağında V5 Easy 3/4, V5 Medium 1/1, Gemma Easy 0/1. Her kombinasyon kendi checkpoint/protokol/süre bütçesiyle değerlendirilir. Kontrol testleri navigasyon başarı oranına katılmaz.

Easy ham başlatma istekleri yukarıdaki 3/4 hesabındadır. Kalkış kapısını geçen bağımsız Easy görevleri ayrıca 3/3 tamamlandı. 1 istek kalkış kapısından geçmedi; bunlar başarı sayılmadı ve ham envanterden çıkarılmadı. 20261211T022014641805 isteği önceki görevin hedef konumunda yeniden başlatıldı; sıfır setpoint/karar ile arm öncesi güvenli durduruldu. Her yeni bağımsız görev için dünya kapatılıp yeniden açılmalıdır.

| # | Başlık | Gerçek durum / kanıt |
|---|---|---|
| 1 | Kalkış kök nedeni ve çözümü | Kararlılık kapısı olmadan erken referans + korunmayan native kalkış. Güncel sensör/telemetri penceresi, kademeli Offboard yükselişi, açıklıktan türetilen yatay sapma sınırı. Estimator başlangıcı için SITL gyro prior profili ayrıca izlenir. |
| 2 | Gerçek güvenli kalkış testleri | Envanterde 24 kontrol kaydı var; kaynaklararası başarı oranı hesaplanmaz. İlk 11005674e2ef, arm sonrası seed 950db40d0eb0 ve son d2d575f60669 gruplarında ayrı ayrı 3/3 sıfır temaslı kalkış/hover/iniş doğrulandı. Son grup E/M/H bağımsız dünya başlangıçlarıdır. Operatör durdurma testi ayrı 120 s bütçeyle kayıtlıdır. |
| 3 | Hard LiDAR düzeltmesi | 30 m korundu. +inf güvenilir Gazebo no-hit alt sınırı; NaN/−inf/max endpoint/görüş dışı UNKNOWN. 4 m ilerle ve yeniden gözlem; yönü LLM seçer. |
| 4 | Hard gerçek uçuş | 7 kayıt, kaynaklar ayrı; hedefe ulaşan kayıt sayısı 0. 2 denemede gerçek LLM kararı var. Kalkış öncesi abort ve eksik kayıt başarı sayılmaz. |
| 5 | TinyStories Medium | Aktif V5 / son kaynak: 1/1 gerçek görev. 20261210T224945993250: 39 gerçek karar, 817,3 s, 128,93 m, minimum 1,65 m, sıfır temas ve native disarm. V3 başarısız kaydı ve farklı kaynaklar ayrı kalır. |
| 6 | Model değişiklikleri | 260032 parametre / orijinal 512 tokenizer korundu. V2/V3/V4 dosyaları korunur. Aktif v5: 16e1e45c4e55..., 400 adım seed47, validation ile seçim; protokol değişimi ayrıca kayıtlı. |
| 7 | Dashboard teknolojisi | FastAPI + Uvicorn + 2 Hz SSE + derlenmiş React/TypeScript/Vite; SVG; localhost:8765. Demo sırasında Node sunucusu yok. |
| 8 | Dashboard ekranları | Türkçe görev kontrolü, karşılaştırma, eğitim, geçmiş, sistem durumu. Gerçek ekran görüntüleri results/phase4/screenshots altında. |
| 9 | Gazebo entegrasyonu | Gerçek Transport abonelikleri ve proje süreç başlatma/kapatma. Tam dünya geometrisi sadece görselleştirmeye gider. |
| 10 | PX4 entegrasyonu | Native MAVSDK 4.4 gerçek NED/armed/Offboard/iniş. Disarm ölçülmeden güvenli kapanış onayı verilmez. |
| 11 | LiDAR entegrasyonu | 1080 ışın, 270°, 30 m. Grafik görsel olarak seyreltilir; navigasyon çözünürlüğü değişmez. |
| 12 | LLM karar ekranı | Gerçek input/raw/normalized/seçilen/uygulanan komut/gecikme/veto. Tiny doğal dil gerekçesi uydurulmaz. |
| 13 | Canlı harita | PX4 telemetrisi veya açıkça etiketli Gazebo görsel ölçümü. İz/memory bounded; stale veri canlı sayılmaz. |
| 14 | Deney karşılaştırma | 4 model, kaynak/startup/sensör/checkpoint/prompt grupları ayrılır. Ölçülmeyen kombinasyonlar boş/Ölçülmedi. |
| 15 | Eğitim sonuçları | V2 üç seed42/43/44 korunur. Aktif v5: test 99.83%; macro F1 0.9982; gerçek loss ve confusion matrix. Veri/protokol sürümleri karıştırılmaz. |
| 16 | Görev kontrolü ve durdurma | Başlatma/selection/close çakışmaları gerçek aktif görevde HTTP409. Panel Güvenli Durdur düğmesi yaklaşık 1,37 m / ARMED durumunda denendi; gerçek hold doğrulandı, sıfır temas ve native disarm ile bitti. acceptance-safe-stop.json. Operatör abort kaydı hedef başarısı değildir. Aktif uçuşa kill uygulanmaz. |
| 17 | Windows başlatma | scripts/start_dashboard.ps1; -NoBrowser; -Stop. Projeye ait Windows–WSL localhost TCP köprüsü; hazır frontend, tekil süreç denetimi ve kapanış kilidi. Gerçek SSE/CSV/JSONL ve origin kontrolleri windows-proxy-verification.json içinde. |
| 18 | Masaüstü kısayolu | Masaüstünde MazeDrone AI.lnk oluşturuldu; hedef ve çalışma dizini desktop-shortcut.json ile doğrulandı. Otomatik kısayol açma denetimi blocked by policy ile reddedildi; aynı start_dashboard.ps1 yolu doğrudan çalıştırılarak panel doğrulandı. |
| 19 | RAM/CPU/GPU | Gerçek çoklu /proc örnekleri ve Windows/nvidia-smi results/phase4/resources-measured.json içinde. Tarayıcı tek tab RAM'i ayrı izole edilmedi; Windows GPU toplamı sadece projeye atfedilmez. |
| 20 | Regresyon testleri | Ayrı Windows/Ubuntu logları ve exit code değerleri results/phase4/verification altında; aşağıdaki kontrol tablosuna bakın. |
| 21 | Yeni entegrasyon testleri | Gerçek düğme işlemleri, ham CSV indirme, responsive görünüm; API origin/extra field/duplicate/stop; NaN/FOV/range ve dosya kilidi testleri. Ölçülmeyen gerçek uçuş kabulü başarılı işaretlenmez. |
| 22 | Önceki bütünlük | Phase2 79 dosya değişmedi. Phase3 ZIP SHA de0ac3e800c84d83... doğrulandı. 305/305 eski sonuç/veri/model/çekirdek dosyası aynı. |
| 23 | Oluşturulan dosyalar | src/phase4, dashboard backend/frontend, data/phase4/v3–v5, models/tinystories/phase4-runs, scripts/*phase4*, start_dashboard.ps1, tests/test_phase4*, test_dashboard.py ve Türkçe belgeler. |
| 24 | Kalan teknik engeller | Hard geçici UNKNOWN sonrası otomatik devam etmiyor; güvenli inişle sonlanıyor. V5 Medium tek gerçek tekrar; bütün labirentlerde genellenmiş güvenilirlik iddiası yok. Eski estimator abortları tarihsel kayıtlarda korunur. |
| 25 | Phase 5 kararı | PARTIAL — gerçek Easy LLM sunumu ve kaynak grupları ayrılmış akademik kanıt kapsamıyla değerlendirilir; Hard garantili demo değildir. |

## Final tamamlama — 15 teslimat maddesi

| # | Başlık | Kanıt / durum |
|---|---|---|
| 1 | V5 Medium | 1/1; 39 gerçek karar / 817,3 s / 128,93 m / 0 temas / native disarm. |
| 2 | V5 Easy | Bağımsız uçuşlar 3/3; tüm başlatma istekleri 3/4. Ek hedef-konum isteği arm öncesi reddedildi; silinmedi. |
| 3 | Gemma final | Easy 0/1: hover sonrası panelden durduruldu, tamamlanmış LLM kararı yok, 0 temas/disarm. Medium Phase3 1/1 eski kaynak; son sürüm başarısı diye aktarılmaz. |
| 4 | Hard sınırlılığı | Son kaynak Gemma 0/1; 7 karar / 257,6 s / 24,45 m / 0 temas. Geçici UNKNOWN, hold ve iniş; yeni Hard denemesi yapılmadı. |
| 5 | Kalkış güvenliği | Son D2 kaynağı E/M/H üç bağımsız kontrol: 3/3; gerçek temas 0, hover/iniş/disarm doğrulandı. |
| 6 | Dashboard entegrasyonu | Gerçek Gazebo GUI, PX4, LiDAR, canlı rota, ham LLM girdisi/çıktısı ve gecikme; kapalı simülasyon canlı gösterilmez. |
| 7 | Güvenli durdurma | ARMED / yaklaşık 1,37 m panel düğmesi: gerçek sıfır hız hold + native iniş/disarm, temas 0. |
| 8 | Sabit model | V5 SHA 16e1e45c4e55..., 260032 parametre, test %99,825 / macro F1 0,998250; bağımsız sentetik 20/20. Final aşamada eğitim yok. |
| 9 | Regresyonlar | Windows 101; Ubuntu 106; gerçek PyTorch 7; Dashboard API 10. Ek olarak 7 gerçek Windows köprü/HTTP/SSE/indirme kontrolü geçti. Ortama özgü skip kayıtları loglarda; 79 korunan dosya değişmedi. |
| 10 | Masaüstü kısayolu | MazeDrone AI.lnk oluşturuldu; hedef doğrulandı. Otomatik .lnk açma blocked by policy; aynı script doğrudan çalıştırıldı. |
| 11 | Başlatma | C:/ProjeX/MazeDroneAI/scripts/start_dashboard.ps1; kapatma için -Stop. |
| 12 | Gerçek ekran görüntüleri | results/phase4/screenshots: final-dashboard-main, final-live-tinystories-easy, final-tinystories-input-output-lidar, final-successful-easy-result, gazebo-real-drone-start, gazebo-real-maze, training-v5 ve final-model-comparison .jpg dosyaları. |
| 13 | Final yedek | backups/phase4-preserved-*.zip; SHA256 ve ZIP doğrulaması results/phase4/backups/*.json içinde. Native ULog kopyaları da yedek kapsamındadır. |
| 14 | Kalan sınırlılıklar | Hard UNKNOWN sonrası devam; V5 Medium yalnızca bir gerçek tekrar; Gemma Easy hedef regresyonu iptal nedeniyle tamamlanmadı. Her görev için taze dünya gerekir. |
| 15 | Akademik teslimat kararı | PARTIAL; doğrulanmış Easy/V5 sunumu hazır, kapsam dışı başarı garantisi yok. |

## Kaynak grupları

Kontrol testleri LLM navigasyon başarısı değildir. Her satır tek kaynak/startup/sensör/checkpoint/prompt grubudur. Kısaltılmış hash tam kimliği sonuç JSON'unda temsil eder.

| Kaynak | Kontrol sürümü | Model | Mod / labirent | Hedef/test başarı | Gerçek temas |
|---|---|---|---|---|---|
| d2d575f60669 | phase4-prearm-stability-reseeded-offboard-ascent-v4 | control-test | takeoff-test / easy | 1/1 | 0 |
| d2d575f60669 | phase4-prearm-stability-reseeded-offboard-ascent-v4 | control-test | takeoff-test / hard | 1/1 | 0 |
| d2d575f60669 | phase4-prearm-stability-reseeded-offboard-ascent-v4 | control-test | takeoff-test / medium | 1/1 | 0 |
| d2d575f60669 | phase4-prearm-stability-reseeded-offboard-ascent-v4 | control-test | takeoff-test / hard | 0/1 | 0 |
| d2d575f60669 | phase4-prearm-stability-reseeded-offboard-ascent-v4 | gemma | navigate / hard | 0/1 | 0 |
| d2d575f60669 | phase4-prearm-stability-reseeded-offboard-ascent-v4 | gemma | navigate / easy | 0/1 | 0 |
| d2d575f60669 | phase4-prearm-stability-reseeded-offboard-ascent-v4 | tinystories | navigate / medium | 1/1 | 0 |
| d2d575f60669 | phase4-prearm-stability-reseeded-offboard-ascent-v4 | tinystories | navigate / easy | 3/4 | 0 |
| bafa476ef14e | phase4-prearm-stability-offboard-ascent-v1 | gemma | navigate / hard | 0/1 | 0 |
| b9d9b1e0c381 | phase4-prearm-stability-ramped-position-ascent-v2 | tinystories | navigate / medium | 0/1 | 0 |
| a11f583c625f | phase4-prearm-stability-offboard-ascent-v1 | gemma | navigate / hard | 0/1 | 0 |
| 9d8ff3c5ee75 | phase4-prearm-stability-ramped-position-ascent-v2 | control-test | takeoff-test / easy | 1/3 | Ölçülmedi |
| 950db40d0eb0 | phase4-prearm-stability-reseeded-offboard-ascent-v4 | control-test | takeoff-test / easy | 1/1 | 0 |
| 950db40d0eb0 | phase4-prearm-stability-reseeded-offboard-ascent-v4 | control-test | takeoff-test / hard | 1/1 | 0 |
| 950db40d0eb0 | phase4-prearm-stability-reseeded-offboard-ascent-v4 | control-test | takeoff-test / medium | 1/1 | 0 |
| 895724c69b97 | phase4-prearm-stability-ramped-position-ascent-v2 | control-test | takeoff-test / medium | 1/1 | 0 |
| 61b75d04ee1c | phase4-prearm-stability-reseeded-offboard-ascent-v4 | control-test | takeoff-test / easy | 0/1 | 0 |
| 61b75d04ee1c | phase4-prearm-stability-reseeded-offboard-ascent-v4 | control-test | takeoff-test / medium | 0/1 | 0 |
| 58c0649288c9 | phase4-prearm-stability-reseeded-offboard-ascent-v4 | control-test | takeoff-test / hard | 0/1 | 0 |
| 37471441092d | phase4-prearm-stability-clearance-bound-ascent-v3 | control-test | takeoff-test / easy | 1/1 | 0 |
| 37471441092d | phase4-prearm-stability-clearance-bound-ascent-v3 | control-test | takeoff-test / hard | 1/1 | 0 |
| 37471441092d | phase4-prearm-stability-clearance-bound-ascent-v3 | control-test | takeoff-test / medium | 0/1 | 0 |
| 31ccf3f2ce6c | phase4-prearm-stability-ramped-position-ascent-v2 | tinystories | navigate / medium | 0/1 | 0 |
| 31ccf3f2ce6c | phase4-prearm-stability-ramped-position-ascent-v2 | gemma | navigate / hard | 0/1 | 0 |
| 2cde398a60f4 | phase4-prearm-stability-ramped-position-ascent-v2 | control-test | takeoff-test / easy | 1/2 | 0 |
| 2cde398a60f4 | phase4-prearm-stability-ramped-position-ascent-v2 | control-test | takeoff-test / easy | 1/1 | 0 |
| 2cde398a60f4 | phase4-prearm-stability-ramped-position-ascent-v2 | gemma | navigate / hard | 0/1 | Ölçülmedi |
| 11005674e2ef | phase4-prearm-stability-offboard-ascent-v1 | tinystories | navigate / easy | 0/2 | 0 |
| 11005674e2ef | phase4-prearm-stability-offboard-ascent-v1 | control-test | takeoff-test / easy | 3/3 | 0 |
| 11005674e2ef | phase4-prearm-stability-offboard-ascent-v1 | gemma | navigate / hard | 0/2 | 0 |
| 0d3f7521b98f | phase4-prearm-stability-ramped-position-ascent-v2 | control-test | takeoff-test / easy | 0/1 | 0 |
| 010b90f25a5b | phase4-prearm-stability-clearance-bound-ascent-v3 | tinystories | navigate / medium | 0/1 | 0 |

## TinyStories ölçümlerinin kapsamı

[Ayrıntılı genelleme tanısı ve sürüm ayrımı](PHASE4_TINYSTORIES.md). V3 64/13/9, V4 501/101/101 topoloji grubu kullanır. V5, V4 eğitim grubunu korur; genel yerel hafıza curriculum'u ve yeni holdout topolojileri ekler. Final dünyaları ve gerçek uçuş satırları eğitimde yoktur.

Aktif checkpoint SHA256: `16e1e45c4e554b20dc2637508f60795aafda4af78155341580069a5a1298de77`. Eğitim 108.29 s / peak RSS 454.0 MiB. Validation 0.9992; test 0.9982.

| Veri / çalışma | Seed / adım | Validation | Test | Protokol |
|---|---|---|---|---|
| v3 / warmstart | 45 / 400 | 0.9940 | 0.9920 | compact-v1 |
| v3 / baseline | 45 / — | 0.7667 | 0.7763 | compact-v1 |
| v4 / warmstart | 46 / 600 | 0.9955 | 0.9950 | phase4-edge-marks-parent-allowed-v4 |
| v4 / baseline | 46 / — | 0.5755 | 0.5610 | phase4-edge-marks-parent-allowed-v4 |
| v5 / warmstart | 47 / 400 | 0.9992 | 0.9982 | phase4-edge-marks-parent-allowed-v4 |
| v5 / baseline | 47 / — | 0.9950 | 0.9942 | phase4-edge-marks-parent-allowed-v4 |

| Model | Güncel sentetik kapalı döngü | Checkpoint |
|---|---|---|
| original | 1/20 | eec953f9d0f139e894ef8996302680e64b24813c7a98425424f5c85f7cf4abb1 |
| finetuned | 20/20 | 16e1e45c4e554b20dc2637508f60795aafda4af78155341580069a5a1298de77 |
| classical | 20/20 | Uygulanamaz |

Bu tablo son tamamlanmış sentetik değerlendirmenin kendi topoloji grubudur. Eski 10 topolojide V2 9/10, V3 8/10; farklı yeni 20 topolojide V4 16/20 verdi. Yeni 20/diğer gruplar eski 10 ile birleştirilmez. Orijinal TinyStories gerçek uçuşta ölçülmedi.

## Son gerçek navigasyon ölçümleri

Aşağıdaki her satır tek bir deneydir; kaynaklar arası oran değildir. Operatör durdurma kontrolü bu tabloda yoktur.

| Model / labirent | Deney / kaynak | Sonuç | Gerçek karar | Süre | Yol | Minimum açıklık | Temas | Disarm |
|---|---|---|---|---|---|---|---|---|
| gemma / hard | [20261210T224359364544_navigate](../results/phase4/flights/20261210T224359364544_navigate/summary.json) / d2d575f60669 | FAILED | 7 | 257.65 s | 24.45 m | 1.75 m | 0 | True |
| tinystories / medium | [20261210T224945993250_navigate](../results/phase4/flights/20261210T224945993250_navigate/summary.json) / d2d575f60669 | COMPLETED | 39 | 817.33 s | 128.93 m | 1.65 m | 0 | True |
| tinystories / easy | [20261211T022241899156_navigate](../results/phase4/flights/20261211T022241899156_navigate/summary.json) / d2d575f60669 | COMPLETED | 8 | 162.14 s | 28.63 m | 1.72 m | 0 | True |

Hard `20261210T224359364544` uçuşunda 30 m menzil dışı kanıtı model girdisine ulaştı ve sınırlı hareketler uygulandı. Yaklaşık 233,6 s noktasında CSV ön sektörü UNKNOWN gösterdi; görev Local forward certificate no longer valid ile hold ve iniş yaptı. Ham hata anındaki tüm 1080 ışın ayrı dondurulmadığından bu kısa kaybın NaN veya max endpoint türü kesinleştirilemez. Minimum gerçek açıklık yaklaşık 1,75 m ve temas sıfırdı. Geçici UNKNOWN sonrası güvenli hold/yeniden gözlem ile göreve devam etmek, sonraki aşamanın açık engelidir; UNKNOWN açıklığa çevrilmedi.

## Kontroller

| Ayrı kontrol | Exit code | Kalıcı log |
|---|---|---|
| windows-regression | 0 | [windows-regression.log](../results/phase4/verification/20261211T021532135875/windows-regression.log) |
| ubuntu-regression | 0 | [ubuntu-regression.log](../results/phase4/verification/20261211T021532135875/ubuntu-regression.log) |
| real-pytorch | 0 | [real-pytorch.log](../results/phase4/verification/20261211T021532135875/real-pytorch.log) |
| dashboard-api | 0 | [dashboard-api.log](../results/phase4/verification/20261211T021532135875/dashboard-api.log) |
| phase2-preservation | 0 | [phase2-preservation.log](../results/phase4/verification/20261211T021532135875/phase2-preservation.log) |
| frontend-build | 0 | [frontend-build.log](../results/phase4/verification/20261211T021532135875/frontend-build.log) |

## Bütün gerçek Phase4 denemeler

| Deney | Model / labirent | Sonuç | Karar | Temas | Disarm | Hata |
|---|---|---|---|---|---|---|
| [20261210T175136579917_takeoff-test](../results/phase4/flights/20261210T175136579917_takeoff-test/summary.json) | control-test / easy | COMPLETED | 0 | 0 | True |  |
| [20261210T175527807764_takeoff-test](../results/phase4/flights/20261210T175527807764_takeoff-test/summary.json) | control-test / easy | COMPLETED | 0 | 0 | True |  |
| [20261210T175634782746_takeoff-test](../results/phase4/flights/20261210T175634782746_takeoff-test/summary.json) | control-test / easy | COMPLETED | 0 | 0 | True |  |
| [20261210T175740108264_navigate](../results/phase4/flights/20261210T175740108264_navigate/summary.json) | gemma / hard | FAILED | 0 | 0 | True | SafetyViolation: Prearm stability gate timed out; aircraft was not armed |
| [20261210T181410351319_navigate](../results/phase4/flights/20261210T181410351319_navigate/summary.json) | tinystories / easy | FAILED | 0 | 0 | True | SafetyViolation: Safe stop before arming |
| [20261210T181440456378_navigate](../results/phase4/flights/20261210T181440456378_navigate/summary.json) | tinystories / easy | FAILED | 0 | 0 | True | SafetyViolation: Prearm stability gate timed out; aircraft was not armed |
| [20261210T181702257686_navigate](../results/phase4/flights/20261210T181702257686_navigate/summary.json) | gemma / hard | FAILED | 0 | 0 | True | SafetyViolation: Prearm stability gate timed out; aircraft was not armed |
| [20261210T182137681153_navigate](../results/phase4/flights/20261210T182137681153_navigate/summary.json) | gemma / hard | FAILED | 0 | 0 | True | SafetyViolation: Safe stop before arming |
| [20261210T182322168845_navigate](../results/phase4/flights/20261210T182322168845_navigate/summary.json) | gemma / hard | FAILED | 0 | 0 | True | RuntimeError: Takeoff horizontal drift exceeded 0.45 m |
| [20261210T210649955683_takeoff-test](../results/phase4/flights/20261210T210649955683_takeoff-test/summary.json) | control-test / easy | FAILED | 0 | 0 | True | SafetyViolation: Safe stop before arming |
| [20261210T210837486557_takeoff-test](../results/phase4/flights/20261210T210837486557_takeoff-test/summary.json) | control-test / easy | COMPLETED | 0 | 0 | True |  |
| [20261210T211017170511_takeoff-test](../results/phase4/flights/20261210T211017170511_takeoff-test/summary.json) | control-test / easy | FAILED | 0 | 0 | True | SafetyViolation: Prearm stability gate timed out; aircraft was not armed |
| [20261210T211205101220_takeoff-test](../results/phase4/flights/20261210T211205101220_takeoff-test/summary.json) | control-test / easy | COMPLETED | 0 | 0 | True |  |
| [20261210T211324187834_navigate](../results/phase4/flights/20261210T211324187834_navigate/summary.json) | gemma / hard | FAILED | 7 | Ölçülmedi | True | Live rename PermissionError stopped CSV sampler; controlled stop and real native disarm audited; final collision/distance/duration not measured |
| [20261210T212117175926_takeoff-test](../results/phase4/flights/20261210T212117175926_takeoff-test/summary.json) | control-test / easy | COMPLETED | 0 | 0 | True |  |
| [20261210T212240974537_takeoff-test](../results/phase4/flights/20261210T212240974537_takeoff-test/summary.json) | control-test / easy | FAILED | 0 | Ölçülmedi | True | RuntimeError: Project PX4 SITL binary is not running; refusing any connection |
| [20261210T212258289158_takeoff-test](../results/phase4/flights/20261210T212258289158_takeoff-test/summary.json) | control-test / easy | FAILED | 0 | 0 | True | SafetyViolation: Prearm stability gate timed out; aircraft was not armed |
| [20261210T212448095691_navigate](../results/phase4/flights/20261210T212448095691_navigate/summary.json) | gemma / hard | FAILED | 0 | 0 | True | SafetyViolation: Prearm stability gate timed out; aircraft was not armed |
| [20261210T212802976611_navigate](../results/phase4/flights/20261210T212802976611_navigate/summary.json) | tinystories / medium | FAILED | 0 | 0 | True | SafetyViolation: Prearm stability gate timed out; aircraft was not armed |
| [20261210T213044603861_takeoff-test](../results/phase4/flights/20261210T213044603861_takeoff-test/summary.json) | control-test / medium | COMPLETED | 0 | 0 | True |  |
| [20261210T213351271492_navigate](../results/phase4/flights/20261210T213351271492_navigate/summary.json) | tinystories / medium | FAILED | 0 | 0 | True | RuntimeError: Takeoff horizontal drift exceeded 0.45 m |
| [20261210T213744776181_navigate](../results/phase4/flights/20261210T213744776181_navigate/summary.json) | tinystories / medium | FAILED | 54 | 0 | True | RuntimeError: Observed place/heading loop limit |
| [20261210T221427017687_takeoff-test](../results/phase4/flights/20261210T221427017687_takeoff-test/summary.json) | control-test / easy | COMPLETED | 0 | 0 | True |  |
| [20261210T221546630997_takeoff-test](../results/phase4/flights/20261210T221546630997_takeoff-test/summary.json) | control-test / medium | FAILED | 0 | 0 | True | OffboardError: NO_SETPOINT_SET; origin: start(); params: () |
| [20261210T221649547462_takeoff-test](../results/phase4/flights/20261210T221649547462_takeoff-test/summary.json) | control-test / hard | COMPLETED | 0 | 0 | True |  |
| [20261210T221915607352_takeoff-test](../results/phase4/flights/20261210T221915607352_takeoff-test/summary.json) | control-test / easy | COMPLETED | 0 | 0 | True |  |
| [20261210T222041009751_takeoff-test](../results/phase4/flights/20261210T222041009751_takeoff-test/summary.json) | control-test / medium | COMPLETED | 0 | 0 | True |  |
| [20261210T222156378120_takeoff-test](../results/phase4/flights/20261210T222156378120_takeoff-test/summary.json) | control-test / hard | COMPLETED | 0 | 0 | True |  |
| [20261210T222828269882_takeoff-test](../results/phase4/flights/20261210T222828269882_takeoff-test/summary.json) | control-test / easy | FAILED | 0 | 0 | True | SafetyViolation: Prearm stability changed during Offboard preparation |
| [20261210T222855499639_takeoff-test](../results/phase4/flights/20261210T222855499639_takeoff-test/summary.json) | control-test / medium | FAILED | 0 | 0 | True | SafetyViolation: Safe stop before arming |
| [20261210T222921942300_takeoff-test](../results/phase4/flights/20261210T222921942300_takeoff-test/summary.json) | control-test / hard | FAILED | 0 | 0 | True | SafetyViolation: Prearm stability gate timed out; aircraft was not armed |
| [20261210T223753596296_takeoff-test](../results/phase4/flights/20261210T223753596296_takeoff-test/summary.json) | control-test / easy | COMPLETED | 0 | 0 | True |  |
| [20261210T223918179991_takeoff-test](../results/phase4/flights/20261210T223918179991_takeoff-test/summary.json) | control-test / medium | COMPLETED | 0 | 0 | True |  |
| [20261210T224036701622_takeoff-test](../results/phase4/flights/20261210T224036701622_takeoff-test/summary.json) | control-test / hard | COMPLETED | 0 | 0 | True |  |
| [20261210T224228494965_takeoff-test](../results/phase4/flights/20261210T224228494965_takeoff-test/summary.json) | control-test / hard | FAILED | 0 | 0 | True | RuntimeError: Emergency stop requested |
| [20261210T224359364544_navigate](../results/phase4/flights/20261210T224359364544_navigate/summary.json) | gemma / hard | FAILED | 7 | 0 | True | RuntimeError: Local forward certificate no longer valid |
| [20261210T224945993250_navigate](../results/phase4/flights/20261210T224945993250_navigate/summary.json) | tinystories / medium | COMPLETED | 39 | 0 | True |  |
| [20261211T021024225416_navigate](../results/phase4/flights/20261211T021024225416_navigate/summary.json) | tinystories / easy | COMPLETED | 8 | 0 | True |  |
| [20261211T021646593589_navigate](../results/phase4/flights/20261211T021646593589_navigate/summary.json) | tinystories / easy | COMPLETED | 8 | 0 | True |  |
| [20261211T022014641805_navigate](../results/phase4/flights/20261211T022014641805_navigate/summary.json) | tinystories / easy | FAILED | 0 | 0 | True | SafetyViolation: Safe stop before arming |
| [20261211T022241899156_navigate](../results/phase4/flights/20261211T022241899156_navigate/summary.json) | tinystories / easy | COMPLETED | 8 | 0 | True |  |
| [20261211T022641898649_navigate](../results/phase4/flights/20261211T022641898649_navigate/summary.json) | gemma / easy | FAILED | 0 | 0 | True | SafetyViolation: Decision cancelled for safe hold/landing |

## Arayüz ve kullanım

[Başlatma ve kullanıcı kılavuzu](USER_GUIDE.md), [mimari](DASHBOARD_ARCHITECTURE.md), [kök neden ve güvenlik](SAFETY_FIXES.md), [demo](DEMO_GUIDE.md). Gerçek JPEG ekran görüntüleri `results/phase4/screenshots` içindedir. İlk deneyler headless, final Easy deneyleri gerçek WSLg Gazebo GUI ile yapıldı. `gazebo-real-drone-start.jpg` ve `gazebo-real-maze.jpg` native Gazebo penceresidir; panel haritasıyla karıştırılmaz.

Eski denemelerin gerçek sonuçları ve kabul edilmemiş estimator profilleri korunur. `RECOVERED_INCOMPLETE_REAL_SITL` kaydının son çarpışma/mesafe/süre ölçümleri yoktur; doğrudan sonraki disarm audit'i vardır. Ölçülmeyen değerler sıfır değildir.

Güncel navigasyon kaynak hash'i: `d2d575f606695ab08e28a6291a57aa8708eea31e00052cf7aa8531ea58c628dd`. Her deneyin kendi frozen manifest/source.zip dosyası ayrıca korunur. Uzak Git'e gönderim, ücretli API, fiziksel donanım veya BIOS/WSL/RAM ayarı değişikliği yapılmadı.

Tam teslimat kod/ayar hash'i: `4e141d380793cba0727cd0700da307d8b0443581e6388ecdc0435dc1df3da4e8`. Kapsam ve dosya hash'leri results/phase4/releases içindedir. Veri, ağırlıklar ve belgeler son ZIP içi SNAPSHOT_MANIFEST.json ile ayrıca korunur.
