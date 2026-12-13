# MazeDroneAI — Phase 2 raporu

10 Aralık 2026 — Europe/Istanbul. Bu rapor gerçek dosyalardan yeniden üretildi; mock testler ve gerçek görevler ayrı gösterilir.

**Karar: READY.** Son prompt sürümü v4; bütün geliştirme denemeleri korunur. Harita/BFS çıktısı LLM veya uçuş kontrolüne verilmez.

| # | Başlık | Sonuç |
|---|---|---|
| 1 | RAM incelemesi | CIM: 16.0 GiB DIMM; Windows görünür 15.216 GiB; ölçüm anında boş 1.418 GiB. WSL yaklaşık 7,4 GiB; .wslconfig yok. |
| 2 | Easy Maze | SDF ve fiziksel çözülebilirlik PASS; son v4 kohortu 3/3 tam otonom hedef + iniş. |
| 3 | Medium Maze | SDF/çözülebilirlik PASS; gerçek PX4/LiDAR başlatma PASS; tam otonom uçuş bu aşamada sınanmadı. |
| 4 | Hard Maze | SDF/çözülebilirlik PASS; gerçek PX4/LiDAR başlatma PASS; tam otonom uçuş bu aşamada sınanmadı. |
| 5 | Kalkış, hareket, dönüş ve iniş | Gerçek MAVSDK uçuş testi PASS. |
| 6 | Gerçek LiDAR entegrasyonu | 1080 örnek, 270°; ön/sol/sağ, UNKNOWN arka; gerçek Gazebo Transport ve zaman damgası. |
| 7 | Gerçek LLM karar mekanizması | Gemma 3 4B; gerçek provider çıktısı → doğrulama → gerçek PX4 hareketi; harita/çözüm rotası yok. |
| 8 | Güvenlik katmanı | Deterministik veto, sürekli setpoint, sensör/telemetri yaşı, hız/irtifa sınırı, acil stop. LLM hata hover testi: PASS |
| 9 | Bağımsız Easy uçuşları | Toplam 6 havalanan navigasyon denemesi; 3 başarı. Bütün başarısızlıklar aşağıda. |
| 10 | LLM karar sayısı | Bütün navigasyon deneyleri: 58; son v4 kohortu: 24. |
| 11 | LLM ortalama / p95 | Bütün navigasyon: 0.995 / 5.843 s. V4: 0.578 / 0.615 s. |
| 12 | Çarpışma sayısı | Son ölçümlü görevlerde wall-contact sayısı tabloda; eski null değerler bilinmiyor. Gerçek temas enstrümantasyon testi: PASS |
| 13 | Minimum engel mesafesi | Başarılı v4 görevleri: 1.635 m; bütün erken başarısız deneyler dahil: 0.138 m. Bunlar sensör menzili, gövde yüzeyi mesafesi değildir. |
| 14 | Görev süreleri | V4: 117.775 s, 118.445 s, 118.697 s |
| 15 | TinyStories fizibilitesi | Dar sembolik görev için araştırılabilir; 512-token tokenizer/checkpoint kaynakları incelendi. Eğitim yapılmadı; sağlayıcı etkin değil. |
| 16 | Birim ve entegrasyon testleri | Windows 61 test; 0 başarısız; Ubuntu 61 test; 0 başarısız; 3 native SDF + 3 fiziksel BFS; gerçek uçuş ve LLM günlükleri. |
| 17 | Oluşturulan dosyalar | 3 SDF, 3 maze config, uçuş/sensör/LLM/güvenlik/kayıt modülleri, başlatma ve test scriptleri, 6 Phase 2 belgesi ve bilimsel plan/iz figürleri. |
| 18 | Windows demo komutu | `cd C:\ProjeX\MazeDroneAI; .\scripts\start_demo.ps1 -Maze easy -Mode navigate` |
| 19 | Kalan engeller | GUI görsel doğrulaması: PASS. 16 GB sınıfı RAM dikkate alınmalı; Medium/Hard otonom genelleme ölçümü sonraki aşamaya kalır. İlk deneylerdeki eksik temas ölçümü sonradan uydurulmadı. |
| 20 | Phase 3 kararı | READY |

## Bütün gerçek görev sonuçları

Kaynak REAL_SITL. Başlangıçta havalanmayan bağlantı/arm denemeleri de silinmedi. `null` temas sayısı, sıfır çarpışma anlamına gelmez.

| Görev kimliği | Mod | Sonuç | Süre s | Mesafe m | LLM karar | Ort./p95 s | Min. m | Wall-contact | İndi/disarm |
|---|---|---|---:|---:|---:|---|---:|---|---|
| 20261210T111039446200_flight-test | flight-test | FAILED | 5.596 | 1.729 | 0 | ölçülmedi/ölçülmedi | 1.873 | None | True |
| 20261210T111107352053_flight-test | flight-test | FAILED | 81.522 | 91.104 | 0 | ölçülmedi/ölçülmedi | 0.138 | None | False |
| 20261210T111428189358_flight-test | flight-test | COMPLETED | 69.895 | 5.925 | 0 | ölçülmedi/ölçülmedi | 1.731 | None | True |
| 20261210T111656282275_navigate | navigate | FAILED | 17.552 | 21.075 | 0 | ölçülmedi/ölçülmedi | 1.872 | None | True |
| 20261210T111915352033_navigate | navigate | FAILED | 46.787 | 0.000 | 0 | ölçülmedi/ölçülmedi | 1.872 | None | True |
| 20261210T112048861742_navigate | navigate | FAILED | 123.099 | 18.289 | 13 | 1.430/6.439 | 1.708 | None | True |
| 20261210T112345741629_navigate | navigate | FAILED | 130.206 | 30.194 | 10 | 1.282/6.723 | 1.474 | 0 | True |
| 20261210T112623051576_navigate | navigate | FAILED | 135.004 | 28.804 | 11 | 1.131/5.843 | 1.671 | 0 | True |
| 20261210T112926633956_navigate | navigate | COMPLETED | 117.775 | 28.627 | 8 | 0.571/0.609 | 1.663 | 0 | True |
| 20261210T113203505144_navigate | navigate | COMPLETED | 118.445 | 28.743 | 8 | 0.578/0.615 | 1.657 | 0 | True |
| 20261210T113429937394_navigate | navigate | COMPLETED | 118.697 | 28.856 | 8 | 0.586/0.738 | 1.635 | 0 | True |
| 20261210T113727713297_llm-failure-test | llm-failure-test | FAILED | 30.450 | 3.860 | 0 | ölçülmedi/ölçülmedi | 1.872 | 0 | True |

## Başarısızlık nedenleri ve yapılan düzeltmeler

- `20261210T111039446200_flight-test`: ActionError: COMMAND_DENIED; origin: arm(); params: ()
- `20261210T111107352053_flight-test`: TimeoutError: Telemetry tolerance not reached; landing: Telemetry tolerance not reached
- `20261210T111656282275_navigate`: TimeoutError: Telemetry tolerance not reached
- `20261210T111915352033_navigate`: TimeoutError: Telemetry tolerance not reached
- `20261210T112048861742_navigate`: SafetyViolation: Emergency stop requested
- `20261210T112345741629_navigate`: RuntimeError: Emergency stop requested
- `20261210T112623051576_navigate`: RuntimeError: Emergency stop requested
- `20261210T113727713297_llm-failure-test`: URLError: <urlopen error [Errno 111] Connection refused>

İlk özel dünyada estimator/attitude sorunu oluştu; bu denemede irtifa ve duvar güvenlik mesafesi ihlali vardı. Ayrıntılı telemetri korunmuştur. PX4 sağlık kontrolleri kapatılmadı. Doğrulanmış upstream dünya/fizik/sensör temeli korunarak labirentler bunun üzerine kuruldu; tek bir fizik parametresinin kök neden olduğu iddia edilmez.

Başlangıç telemetri bekleme süresi artırıldı. Kaynak yükünde GUI heartbeat zaman aşımına yol açtı; kabul uçuşları headless, gerçek fizik ve GPU LiDAR ile yapıldı. Yalnızca projeye ait gereksiz Gazebo GUI süreci sonlandırıldı; diğer uygulamalar, Docker ve sistem ayarları değiştirilmedi.

Uzun sayısal promptlarda Gemma dönüş döngülerine girdi. Bu görevler güvenli stop/inişle başarısız sonlandırıldı. Son v4 prompt, gerçek sektörleri OPEN/BLOCKED/UNKNOWN ve ziyaret sayaçları olarak sıkıştırır; politika talimatları ve yerel örnekler içerir, gizli rota içermez. Karar kod tarafından atanmaz; her eylem gerçek LLM ham çıktısından alınır. Kullanılan prompt sürümü ve son görevlerde tam prompt kaydedilir.

Son GUI incelemesinde MinimalScene tek başına siyah ekran üretti. Standart Harmonic GzSceneManager, InteractiveViewControl ve CameraTracking eklentileri korunarak düzeltildi. Üstten/perspektif dünya ve yakın X500 görünümü gerçek pencere görüntüsünde doğrulandı; kamera servisi GUICamera mesaj türüyle test edildi. Bu değişiklik fizik/duvar geometrisini değiştirmedi.

Eski erken kayıtlardaki mesafeler başlangıç EKF yerleşme sıçramalarını da içerir. Yeni kayıtlarda mesafe yalnız armed dönemde toplanır. İlk sürümde safety_violations kontrol çevrimi sayısıydı; sonraki sürüm farklı hata olayını sayar. Duvar mesafesi ihlalleri aggregate.json içinde ayrıca gerçek CSV örneklerinden hesaplanır.

## Test kanıtları

- Windows: 61 test; 0 başarısız; Ubuntu: 61 test; 0 başarısız. Phase 1'in 32 testi bu kümenin içindedir; iki platform sonucu ayrı test sayısı gibi toplanmaz.
- SDF ve fiziksel bağlantı kontrolü: results/phase2/mazes-validation.json.
- Gerçek Gemma + sentetik sözleşme senaryoları: results/phase2/llm-contract.json. Bu dört senaryo uçuş başarısı değildir.
- Gerçek sensör/attitude karşılaştırması: results/phase2/sensor-diagnostics.json.
- Gerçek tarama FoV/frekans ölçümü: results/phase2/lidar-stream-validation.json; gerçek uçuş kayıtlarından dönüş yönleri: axes-validation.json. Polling ile frekans tahmini eksik örnek yakalayabilir; SDF hedefi 30 Hz olarak ayrıca tutulur.
- Gerçek temas ölçüm testi: results/phase2/contact-verification.json; fiziksel test kutusu drone çarpışması sayılmaz.
- Her görevde events.jsonl, telemetry.csv ve summary.json. Ham karar, doğrulanmış karar ve uygulama eşleştirmesi summarize_phase2.py ile kontrol edildi.
- Geçersiz LLM cevabı, engelli ileri hareket, eski veri, telemetri kaybı ve irtifa sınırı birim/mock testlerinde sınandı. Canlı araca bilerek tehlikeli irtifa komutu gönderilmedi.
- LLM hata testi gerçek kalkıştan sonra kapalı yerel porta gerçek HTTP isteği yapar. Beklenen görev sonucu FAILED; kabul sonucu ancak error_hover_verified ve landed_disarmed=true ile PASS olur.

## Mimari, kaynaklar ve kullanım

[Mimari](NAVIGATION_ARCHITECTURE.md), [labirent tasarımı](MAZE_DESIGN.md), [LLM entegrasyonu](LLM_INTEGRATION.md), [TinyStories fizibilitesi](TINYSTORIES_FEASIBILITY.md), [demo](DEMO_GUIDE.md).

Paket/model sürümleri değiştirilmedi, ROS 2 eklenmedi, ücretli servis kullanılmadı. Fiziksel drone bağlantısı ve teleport yoktur. Git uzak deposuna yükleme/commit yapılmadı.

RAM: CIM tek 16 GiB DIMM görüyor; Windows fiziksel/görünür toplamı yaklaşık 15,22 GiB. 32 GiB donanım bu oturumda doğrulanamadı. WSL yaklaşık 7,4 GiB ayrı sınır bildirir; fark WSL ile açıklanamaz. BIOS/BCD/WSL ayarları değiştirilmedi.

## İnsan incelemesi için figürler

Planlar SDF kutularından, mavi uçuş izi gerçek MAVSDK telemetrisinden üretilir. Bunlar Gazebo ekran görüntüsü değildir ve LLM girişine verilmez.

![Gerçek başarılı uçuş izi](../results/phase2/figures/latest_successful_trajectory.png)

Sonraki değerlendirmede görülmemiş labirentler, farklı başlangıç yönleri ve daha fazla seed üzerinde ölçüm yapılmalıdır. Easy Maze başarısı genel labirent çözme garantisi olarak sunulmaz.

## Oluşturulan uygulama dosyaları

- `src/navigation/mazes.py`
- `src/navigation/mission.py`
- `src/drone/flight.py`
- `src/sensors/lidar.py`
- `src/llm/navigation.py`
- `src/llm/tiny_stories.py`
- `src/safety/guard.py`
- `src/telemetry/recorder.py`
- `tests/test_phase2.py`
- `worlds/easy.sdf`
- `worlds/medium.sdf`
- `worlds/hard.sdf`
- `config/mazes/easy.json`
- `config/mazes/medium.json`
- `config/mazes/hard.json`
- `assets/px4_default_world.sdf`
- `assets/px4_server.config`
- `assets/gz_harmonic_gui.config`
- `assets/README.md`
- `scripts/inspect_phase2_api.py`
- `scripts/diagnose_sensors.py`
- `scripts/run_mission.py`
- `scripts/validate_mazes.py`
- `scripts/simulation_bundle.sh`
- `scripts/start_maze.sh`
- `scripts/stop_mission.sh`
- `scripts/demo.sh`
- `scripts/start_demo.ps1`
- `scripts/set_camera.py`
- `scripts/check_navigation_llm.py`
- `scripts/run_trials.sh`
- `scripts/summarize_phase2.py`
- `scripts/plot_phase2.py`
- `scripts/check_contacts.py`
- `scripts/check_sensor_stream.py`
- `scripts/check_world_launches.py`
- `scripts/write_phase2_report.py`
- `docs/PHASE2_REPORT.md`
- `docs/NAVIGATION_ARCHITECTURE.md`
- `docs/MAZE_DESIGN.md`
- `docs/LLM_INTEGRATION.md`
- `docs/TINYSTORIES_FEASIBILITY.md`
- `docs/DEMO_GUIDE.md`

Güncellenen mevcut dosyalar: README.md, config/versions.json ve scripts/simulation_process.py. Phase 1 dosyaları, sürüm sabitlemeleri ve testleri korunmuştur.
