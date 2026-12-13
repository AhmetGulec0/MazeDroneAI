# Phase 1 sonuç raporu

Tarih: 10 Aralık 2026, Europe/Istanbul. Proje: `C:\ProjeX\MazeDroneAI`.

**Karar: PARTIAL.** Gerçek Gazebo/PX4/X500/LiDAR/MAVSDK ve yerel GPU LLM kontrolleri geçti. Gazebo GUI penceresi oluştu, fakat içerik görüntüsünün görsel doğrulaması araç erişim engeli nedeniyle tamamlanamadı. Phase 2 geliştirmesine temel hazır; bütün Phase 1 maddeleri doğrulanmış sayılmıyor.

## 1. Kurulan teknolojiler ve sürümleri

| Bileşen | Durum / sürüm |
|---|---|
| Windows | Mevcut Windows 11 Home Single Language, 26H2, build 26300.10248; değiştirilmedi |
| WSL2 | Mevcut 2.7.13.0; çekirdek 6.18.33.2-2 |
| WSLg | Mevcut 1.0.73.2; DISPLAY ve Wayland kullanılabilir |
| Ubuntu | Yeni Ubuntu-24.04 dağıtımı, 24.04.5 LTS; varsayılan kullanıcı mazedrone |
| Gazebo | Harmonic, gz-sim 8.16.0; kesin gz/libgz paket revizyonları config altında apt preferences ile sabitlendi |
| PX4 | v1.16.0; 6ea3539157ca358c70a515878b77077af7d4611d |
| Gazebo modelleri | e05f4312d3f28aa621157610584a4870406cb6d3 |
| Linux Python | 3.12.3, Ubuntu paket revizyonu 3.12.3-1ubuntu0.18 |
| CMake / GCC | 3.28.3 / 13.3.0; Linux içine kuruldu |
| Git | Windows mevcut 2.56.0; Ubuntu 2.43.0 |
| MAVSDK / Pytest | 4.4.0 native API / 9.2.0; Linux proje venv |
| Ollama | 0.40.21, resmî Windows taşınabilir arşivi SHA256 ile doğrulandı |
| LLM | gemma3:4b, Q4_K_M; tam digest config/versions.json içinde |
| ROS 2 | Kurulmadı; Phase 1 için Gazebo Transport yeterli. Gerekirse Jazzy |

Windows mevcut Python kurulumları korunmuştur. Birim testleri ayrıca proje Windows venv'inde CPython 3.14 ile çalıştırıldı. Linux PX4 derleme Python paketleri `px4-venv` içinde, uygulama paketleri `.venv` içindedir. Ubuntu güvenlik güncellemeleri patch düzeyinde izinlidir; çözülen tam paket manifesti `results/ubuntu-packages.lock`, uygulama Python çözümü `results/python-lock.txt`, derleme Python çözümü `results/px4-python-lock.txt` içindedir. Bunlar çevrimdışı paket arşivi değildir; tekrar kurulum kaynak depolarının ilgili sürümü sunmasına bağlıdır.

Docker dağıtımı ve WSL'nin mevcut varsayılan dağıtımı değiştirilmedi. Diğer projelere, Windows sürücülerine veya global Python kurulumlarına müdahale edilmedi. Yeniden başlatma gerekmedi.

## 2. Oluşturulan dosyalar

İstenen assets, config, worlds, models, src bileşenleri, scripts, tests, logs, results ve docs klasörleri oluşturuldu. Yerel Git deposu main dalıyla başlatıldı; commit veya uzak depoya yükleme yapılmadı.

- README.md, requirements.txt, pyproject.toml, .gitignore.
- config/versions.json, gazebo-packages.lock, gazebo-apt.preferences.
- docs/ARCHITECTURE.md, INSTALLATION.md, PHASE1_REPORT.md.
- src/safety/decision.py, src/sensors/coverage.py, src/llm/client.py; paket başlangıç dosyaları.
- scripts/check_environment.ps1, setup_environment.sh, start_simulation.sh, check_llm.py, check_telemetry.py, stop_simulation.sh.
- Ek scriptler: bootstrap_wsl.sh, setup_ollama.ps1, simulation_process.py, check_simulation.sh, ollama_windows_request.py, ollama_wsl_bridge.py, verify_wsl.sh, collect_phase1_evidence.sh, spawn_test_obstacle.py.
- models/phase1_probe_obstacle/model.sdf: gerçek Gazebo test engeli.
- tests/test_foundation.py, tests/test_telemetry.py.

`logs/` ve `results/` ölçümleri .gitignore kapsamındadır; belgeler ile sürüm sabitlemeleri Git'e alınabilir. Yerel kanıtlar diskte korunur. Navigation, memory, dashboard gibi bileşenler yalnızca temel dizinlerdir; tam algoritma uygulanmadı.

## 3. Gazebo çalışma durumu

**PASS — gerçek sunucu, fizik, sensör üretimi. GUI görsel kontrolü bekliyor.** Ogre2 ile dünya açıldı, topic listesi alındı. Gerçek world stats mesajlarında iterasyon sayısı 11760'tan 11776'ya ilerledi. Son kanıt çalıştırması yeni iterasyonları kaydedebilir.

Windows pencere envanterinde `Gazebo Sim (Ubuntu-24.04)` görüldü. Computer Use görüntü yakalama işlemi `Computer Use was not approved to use msrdc` yanıtıyla reddedildi. Pencere başlığı ve çalışan renderer, pencere içeriğinin gözle doğrulanması yerine sayılmadı.

## 4. PX4 çalışma durumu

**PASS.** `make px4_sitl gz_x500_lidar_2d` hedefi derlendi ve çalıştı. SYS_AUTOSTART=4013, lockstep, gz_bridge ve localhost MAVLink günlükte görüldü. Başlangıçtaki geçici barometre/EKF uyarılarından sonra PX4 `Ready for takeoff!` bildirdi. Arm veya kalkış yapılmadı.

Başlatma/durdurma yeniden sınandı. Süreç grubu, PID ve Linux başlangıç zamanı eşleştirilmeden stop işlemi yapılmaz. Terminalsiz başlatmada gereksiz CLI prompt üretimi PTY ile giderildi. PX4'nin terminalsiz `-j` algılaması güvenilir olmadığından sonraki derlemeler açık `j=2` ile iki iş olarak sınırlandırıldı.

## 5. X500 drone çalışma durumu

**PASS — model yükleme ve sensör/telemetri.** Gerçek model `x500_lidar_2d_0` olarak yüklendi. Konum okundu. Uçuş performansı ve labirent çözümü bu aşamada sınanmadı. Pencerede drone geometrisinin görsel incelemesi manuel kontrol olarak kaldı.

## 6. LiDAR veri erişimi

**PASS.** Gerçek Gazebo Transport topic'i:

`/world/default/model/x500_lidar_2d_0/link/link/sensor/lidar_2d_v2/scan`

1080 örnek; ölçülen angle_min=-2.356195, angle_max=2.356195 rad; angle_step=0.004367367933271548; range_min=0.1 m, range_max=30 m. Bunlar gerçek mesajdan çıkarıldı. SDF 30 Hz tanımlar; gerçek yayın frekansı ayrıca ölçülmedi.

Boş dünyada 1080 sonsuz dönüş alındı. Ardından (3,0,1) m merkezli, (1,2,2) m boyutlu gerçek statik Gazebo kutusu eklendi. Sonraki taramada **182 sonlu mesafe**, 898 sonlu olmayan dönüş kaydedildi. Kutunun geometrisi Gazebo renderer/fizik sahnesine eklendi; scan verisi Python ile uydurulmadı. Kanıtlar: results/lidar-scan.txt, simulation-summary.json ve obstacle-fixture.json.

270 derece yatay FoV arka yönde yaklaşık 90 derece kör bölge bırakır. Dikey kapsam tek düzlemdir. Sonsuz, NaN, menzil dışı, eski ve ölçülmemiş veri açık alan sayılmaz. Bu yardımcı kontrol tam araç hacmi veya fren mesafesi güvenlik doğrulaması değildir.

## 7. MAVSDK bağlantısı

**PASS.** Native MAVSDK 4.4.0 API ile `udpin://127.0.0.1:14540` dinlendi; PX4 127.0.0.1:14580 / system ID 1 keşfedildi ve konum alındı. İlk denemedeki eski API kullanımı düzeltilerek gerçek test tekrar geçirildi.

Son konum results/telemetry.json içindedir. Enlem/boylam PX4 simülasyon varsayılanına aittir, kullanıcının fiziksel konumu değildir. Göreli irtifanın sıfıra yakın negatif değerleri zemin/model referansına bağlıdır. Hiçbir uçuş eylemi gönderilmedi.

## 8. Yerel LLM çalışma durumu

**PASS.** Windows loopback API, gerçek gemma3:4b GPU çalışması ve katı JSON doğrulaması geçti. Model TURN_LEFT ve açıklama döndürdü. Tam digest:

`68ceab7e468a31c988b44d5a4984a0e21f58c4f7158c6ce29c1804babac38df7`

WSL doğrudan localhost:11434 bağlantısı reddedildi. Yerel 11435 HTTP → Windows interop stdin/stdout → Windows loopback Ollama köprüsü ile gerçek model isteği geçti. Bu, doğrudan NAT HTTP bağlantısı olarak raporlanmaz. Firewall, LAN erişimi veya .wslconfig değiştirilmedi. WSL sonuçları results/llm-wsl.json içinde.

Şema action ve reason dışında anahtar kabul etmez; izin verilmeyen eylem, bozuk/eksik JSON, yinelenen anahtar ve kesilmiş çıktı reddedilir. Deneme girdisi açıkça SENTETİK sözleşme senaryosudur; gerçek sensör navigasyonu değildir. Model çıktısı uçuşa gönderilmez. Gemma 1B'ye geçilmedi; sıcak gecikme temel geliştirme testi için yeterli görüldüğünden karşılaştırma tetiklenmedi.

## 9. GPU ve RAM kullanımı

RTX 5060 Laptop GPU: 8151 MiB VRAM; Windows sürücüsü 616.92. WSL GPU erişimi doğrulandı. Ollama /api/ps, modelin 2,880,385,842 baytının GPU'da olduğunu bildirdi; bağlam 2048 token.

13:55:11 sistem anlık ölçümü: GPU 4846/8151 MiB, kullanım %11; toplam görünür RAM **15.22 GiB**, boş RAM 2.28 GiB, C: boş alan 70.64 GiB. Bu sistem toplamıdır; süreç başına veya yalnız inference kullanım oranı değildir. İlk kontrolde yalnız yaklaşık 383 MiB boş RAM vardı. Kullanıcının belirttiği 32 GB bu oturumda işletim sistemi tarafından doğrulanmadı. WSL'nin bellek sınırı yaklaşık 7.4 GiB ve swap 2 GiB olarak görüldü. WSL sanal diskinin görünen 1 TB kapasitesi fiziksel boş alan değildir.

## 10. LLM yanıt süreleri

| Ölçüm | İlk istek | Model yüklemesi | Sıcak istek |
|---|---:|---:|---:|
| Windows ilk kurulum çalışması | 106.39 s | 54.77 s | 0.43 s |
| Son WSL köprü çalışması | 7.01 s | 6.36 s | 0.89 s |

Bunlar az sayıda gerçek istekten alınan ölçümlerdir; istatistiksel benchmark değildir. İlk kurulum isteği ve sonraki yükleme önbelleği aynı şartları temsil etmez. WSL süresi interop ek yükünü içerir; eşzamanlı derleme/arka plan uygulamaları etkileyebilir. Model yükleme, toplam inference ve istemci duvar saati farklı ölçümlerdir. Kanıtlar: results/llm.json, llm-wsl.json.

## 11. Test sonuçları

| Kontrol | Tür | Sonuç |
|---|---|---|
| Windows CPython 3.14 | Birim ve mock SDK/API | 32 geçti |
| Ubuntu CPython 3.12 | Birim ve mock SDK/API | 32 geçti |
| ShellCheck / Bash sözdizimi | Statik analiz | Geçti |
| Python compileall | Sözdizimi | Geçti |
| Gazebo dünya ve ilerleyen fizik | Gerçek entegrasyon | Geçti |
| Statik engelde sonlu LiDAR dönüşleri | Gerçek entegrasyon | Geçti |
| MAVSDK konum | Gerçek entegrasyon | Geçti |
| Windows ve WSL yerel LLM JSON | Gerçek model / sentetik prompt | Geçti |
| Gazebo pencere içeriği | Görsel doğrulama | Erişim engeli |

JUnit raporları results/pytest-windows.xml ve pytest-linux.xml içinde. 32 Windows ve 32 Linux sonucu aynı test kümesinin iki ortamda yürütülmesidir, 64 ayrı test değildir.

## 12. Kullanıcının manuel yapması gerekenler

Zorunlu kalan kontrol: açık Gazebo penceresinde X500 modelinin düzgün çizildiğini gözle doğrulamak. Otomatik görüntü yakalamaya izin verilmediği için bu kontrol kullanıcıya kalmıştır.

Yeniden başlatma veya yönetici adımı beklenmiyor. Linux'ta ileride sudo kullanmak istenirse mazedrone için kişisel parola/grup kurulumu INSTALLATION içinde anlatılır; şu an parolasız sudo eklenmedi. Günlük kullanım ve derleme normal mazedrone kullanıcısıyla çalışır. Kurulum tekrarına ihtiyaç olduğunda root bootstrap PowerShell'den kullanılabilir.

## 13. Kalan teknik engeller ve çalışma durumu

Otomatik GUI görsel doğrulama için msrdc yüzey erişimi yok. Doğrudan WSL-Windows localhost bağlantısı yok; çalışan açıkça belgelenmiş köprü mevcut. 16 GB sınıfı görünür RAM nedeniyle eşzamanlı ağır uygulamalar, simülasyon ve model dikkatle izlenmelidir. Bunların dışında test edilen temel zincirde açık kurulum engeli kalmadı.

Rapor sonunda Gazebo/PX4 test kutusuyla açık bırakıldı; Windows Ollama servisi ve WSL köprüsü yerel çalışıyor. Bunlar otomatik açılış servisi olarak kaydedilmedi. Simülasyonu durdurma: `wsl -d Ubuntu-24.04 -u mazedrone -- bash /mnt/c/ProjeX/MazeDroneAI/scripts/stop_simulation.sh`.

## 14. Phase 2 kararı

**PARTIAL.** Gerçek temel zincir çalışıyor ve Phase 2 kod geliştirmesi başlayabilir. Tam READY kararı için GUI içeriğinin manuel görsel kontrolü tamamlanmalıdır. Tam navigasyon, hareket doğrulama, watchdog, hafıza, labirent dünyası ve klasik algoritma kıyaslaması Phase 2 işidir; bu rapor bunları tamamlanmış saymaz.

Ek sürüm sabitlemesi: `config/requirements-linux.lock` ve `config/requirements-px4.lock` Git'e alınabilir kalıcı Python kilitleridir. Kurulum betikleri bu kilitleri kullanır; results altındaki manifestler ölçüm/kurulum kanıtı olarak ayrıca korunur.
