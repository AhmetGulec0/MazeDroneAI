# Kurulum ve gerçek doğrulama

## Resmî uyumluluk kaynakları

10 Aralık 2026 tarihinde kontrol edildi:

- [PX4 v1.16 Ubuntu ortamı](https://docs.px4.io/v1.16/en/dev_setup/dev_env_linux_ubuntu): Ubuntu 24.04 ve Harmonic desteği.
- [PX4 v1.16 Gazebo hedefleri](https://docs.px4.io/v1.16/en/sim_gazebo_gz/): `make px4_sitl gz_x500_lidar_2d`.
- [Gazebo Harmonic Ubuntu kurulumu](https://gazebosim.org/docs/harmonic/install_ubuntu/): Noble paketleri ve `gz-harmonic`.
- [Gemma 3 4B](https://ollama.com/library/gemma3:4b): Q4_K_M, Ollama >=0.6.
- [Ollama JSON şeması](https://docs.ollama.com/capabilities/structured-outputs).
- [Ollama API süre alanları](https://docs.ollama.com/api/generate): süreler nanosaniye.
- [WSL ağ modeli](https://learn.microsoft.com/en-us/windows/wsl/networking): NAT ve mirrored ağ farkları.
- [MAVSDK PyPI](https://pypi.org/project/mavsdk/4.4.0/), [Pytest PyPI](https://pypi.org/project/pytest/9.2.0/).

## Temiz klondan ArduPilot Easy V2

Windows'ta `Start-MazeDrone-ArduPilot.cmd` dosyasını klonun içinden açın. Başlatıcı, çalışma dizinini kendi konumundan alır. WSL Ubuntu-24.04 üzerinde `mazedrone` kullanıcısının hazır `~/MazeDroneAI/.venv` ve `~/MazeDroneAI/training-venv` ortamları kullanılır. ArduCopter 4.7.3, ArduPilot Gazebo eklentisi ve SITL parametreleri `~/MazeDroneAI-ArduPilot` altında beklenir. Gazebo 3D istemcisi için WSLg gerekir. ArduPilot altyapısını ilk kez hazırlamak için klon kökünden `bash integrations/ardupilot_sitl/setup.sh` çalıştırılır.

ArduPilot uçuşu, klondaki [LiDAR sensör tanımını](../vendor/px4-gazebo-models/lidar_2d_v2.sensor.xml) kullanır. Bunun için ayrı PX4 çalışma ağacı gerekmez. 1.080 örnek, 30 Hz, 30 m azami menzil ve özgün gürültü ayarı korunur. Yalnızca sensör XML'i alınmıştır. Kaynak, [PX4-gazebo-models e05f4312 içindeki lidar_2d_v2](https://github.com/PX4/PX4-gazebo-models/blob/e05f4312d3f28aa621157610584a4870406cb6d3/models/lidar_2d_v2/model.sdf). Telif ve [BSD 3-Clause lisansı](../vendor/px4-gazebo-models/LICENSE) depo içinde yer alır.

Easy V2 başlatıcısında görev kesimi 325 saniyedir. 360 saniyelik kabul penceresinin kalan 35 saniyesi iniş ve disarm için ayrılır. İniş, yer ve disarm telemetrisi doğrulanana kadar mevcut güvenlik akışını izler. [Önceki iki uçuşun zaman karşılaştırması](V5_REVIEW_EVIDENCE.md#easy-v2-temiz-klon-zaman-karşılaştırması) bu ayarın dayanağını gösterir.

## Windows ve Ubuntu

Önce `scripts/check_environment.ps1` çalıştırılır. Ubuntu yoksa PowerShell'de:

```powershell
wsl --install -d Ubuntu-24.04 --no-launch
wsl -d Ubuntu-24.04
```

Yönetici/UAC veya yeniden başlatma isteyen adımlarda Windows yönergeleri izlenir; bu projede otomatik restart yapılmaz. Yeni dağıtım root ile hazırlandıysa çalışma kullanıcısı `mazedrone` olur. Gerekirse Linux parolası kişisel olarak belirlenir:

```powershell
wsl -d Ubuntu-24.04 -u root -- passwd mazedrone
wsl -d Ubuntu-24.04 -u root -- usermod -aG sudo mazedrone
wsl -d Ubuntu-24.04 -u mazedrone
```

## Linux bağımlılıkları

```bash
cd /mnt/c/ProjeX/MazeDroneAI
bash scripts/setup_environment.sh
```

Betik apt için sudo ister, PX4 sürümü farklı mevcut dizinleri değiştirmez, NuttX toolchain kurmaz. PX4 Python derleme bağımlılıkları için ayrı `px4-venv`, MAVSDK ve Pytest için `.venv` kullanılır. Gazebo Harmonic ailesi korunur; kurulumda çözülen tam paket sürümleri raporlanır. Mevcut başka Gazebo kurulumunda otomatik büyük sürüm geçişi yapılmamalıdır.

## Ollama

```powershell
.\scripts\setup_ollama.ps1
$ollama = "$env:LOCALAPPDATA\MazeDroneAI\ollama\0.40.21\ollama.exe"
$env:OLLAMA_HOST = '127.0.0.1:11434'
& $ollama serve
```

Ayrı terminalde `& $ollama pull gemma3:4b`, ardından `python scripts/check_llm.py`. Model digest değişirse test durur ve sürüm manifestinin incelenmesini ister. 1B karşılaştırması açıkça `--model gemma3:1b --output results/llm-1b.json` ile yapılır; otomatik model değişimi yoktur.

WSL'de Windows loopback servisine erişim NAT modunda kendiliğinden sağlanmaz. Mevcut `.wslconfig` başka projeleri etkileyebileceğinden otomatik değiştirilmez. Mirrored mod yapılandırılmışsa `127.0.0.1` üzerinden iki tarafta aynı test çalışır. Alternatif olarak yalnızca loopback'e bağlanan SSH tüneli kullanılabilir. Ollama'yı tüm ağ kartlarında açmak bu projenin varsayılanı değildir. Ağ testini gerçek HTTP `/api/version` isteğiyle doğrulayın.

## Gazebo / PX4 doğrulama

WSLg için `/mnt/wslg`, `/dev/dxg`, DISPLAY ve `nvidia-smi` kontrol edilir. Bunların varlığı Gazebo GUI'nin çizildiğini tek başına kanıtlamaz.

```bash
bash scripts/start_simulation.sh
# Başka Ubuntu terminali:
bash scripts/check_simulation.sh
~/MazeDroneAI/.venv/bin/python scripts/check_telemetry.py
```

`logs/simulation.log` derleme ve SITL çıktısıdır. Gerçek tarama `results/lidar-scan.txt`, fizik iterasyonları `results/world-stats.txt` içindedir. GUI'de X500 görünümü ayrıca gözlenmelidir. Headless test için `HEADLESS=1` açıkça belirtilir; GUI testi yerine sayılmaz. `bash scripts/stop_simulation.sh` yalnızca projeye ait kayıtlı süreç grubunu durdurur.

SITL derlemesi için `start_simulation.sh` PX4 sanal ortamını PATH'e ekler. Varsayılan paralellik iki iştir; toplam fiziksel RAM bu makinede yaklaşık 15,2 GiB olarak ölçüldüğünden kaynak kullanımına göre ayarlanmalıdır. WSL ext4 sanal diskinin görünen kapasitesi fiziksel Windows boş alanı değildir; C: boş alanı ayrıca izlenir.

## Testlerin anlamı

`python -m pytest -q`: yerel mantık ve mock API testleri; gerçek GPU/Gazebo bağlantısı kanıtı değildir.
`check_llm.py`: gerçek yerel model, sentetik senaryo.
`check_simulation.sh`: gerçek simülasyon mesajları.
`check_telemetry.py`: gerçek SITL MAVLink telemetrisi.

### Bu makinede WSL köprüsü

Doğrudan WSL `127.0.0.1:11434` erişimi bağlantı reddi verdi. `scripts/ollama_wsl_bridge.py` Ubuntu'da `127.0.0.1:11435` üzerinde dinler; WSL Windows interop ile Windows Python yardımcısına stdin/stdout üzerinden istek aktarır. Yardımcı gerçek Windows Ollama HTTP API'sine bağlanır. Bu, doğrudan NAT HTTP bağlantısından farklı bir taşıma katmanıdır; WSL LLM ölçümlerine interop ek yükü dahildir. Windows firewall, Ollama LAN bind adresi ve `.wslconfig` değiştirilmez.

Ubuntu'da köprü başlatmak ve sınamak için:

```bash
cd /mnt/c/ProjeX/MazeDroneAI
python3 scripts/ollama_wsl_bridge.py
# İkinci terminal:
~/MazeDroneAI/.venv/bin/python scripts/check_llm.py --url http://127.0.0.1:11435 --output results/llm-wsl.json
```

İlk kurulum otomasyonu: PowerShell'de `wsl -d Ubuntu-24.04 -u root -- bash /mnt/c/ProjeX/MazeDroneAI/scripts/bootstrap_wsl.sh`. Yalnızca yeni proje Ubuntu dağıtımında kullanın. Bootstrap root paket kurulumunu ve mazedrone kullanıcısına ait derleme/uygulama sanal ortamlarını ayırır; parola veya kalıcı parolasız sudo yetkisi eklemez.

Kesin Gazebo paket sürümleri `config/gazebo-packages.lock` içindedir; `gazebo-apt.preferences` yeni Ubuntu dağıtımının `/etc/apt/preferences.d/mazedrone-gazebo` dosyasına uygulanır. Bu sabitleme başka WSL dağıtımlarına uygulanmaz. MAVSDK 4 native API kullanılır; eski `System()` API'siyle uyumlu değildir: https://mavsdk.mavlink.io/main/en/python/migration.html .

Gerçek engel ölçümü dahil toplu doğrulama: `bash scripts/collect_phase1_evidence.sh`. Bu betik varsayılan dünyaya sabit test kutusu ekler; tüm dönüşler sonsuz kalırsa başarısız olur. 32 birim/mock testinin sonuçları gerçek entegrasyon çıktılarından ayrıdır.

Çözülen uygulama bağımlılıkları `config/requirements-linux.lock`, PX4 derleme Python bağımlılıkları `config/requirements-px4.lock` içinde sürümleriyle tutulur. Sonraki kurulumda bu kilitler kullanılır; PX4 resmî kurulum betiğine PIP_CONSTRAINT olarak derleme kilidi verilir. Böylece doğrudan bağımlılıkların yanı sıra çözülen Python alt bağımlılıkları da korunur.
