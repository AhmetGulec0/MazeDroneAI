# MazeDrone AI — Yerel panel mimarisi

Panel, WSL içindeki ayrı `dashboard-venv` ortamında FastAPI 0.115.12 ve Uvicorn 0.34.3 ile çalışır. React 18 + TypeScript 5.7 / Vite 6 frontend'i önceden derlenir; demo sırasında Node veya geliştirme sunucusu gerekmez. Grafikler SVG'dir. Tek HTTP servisinin adresi `http://127.0.0.1:8765` olur. Bu seçim Streamlit'in her etkileşimde yeniden çalışan sayfa modeline ihtiyaç duymadan süreç denetimini ve 2 Hz SSE akışını ayırır.

Final Windows başlatıcısı, otomatik WSL localhost ileticisine bağımlı değildir. Projeye ait `dashboard_windows_proxy.py`, Windows 127.0.0.1:8765 üzerinde dinler ve her TCP bağlantısını sabit WSL 127.0.0.1:8765 soketine stdio üzerinden taşır. HTTP başlıkları, body, SSE ve indirmeler byte düzeyinde korunur. `dashboard_wsl_socket.py` harici hedef veya komut kabul etmez. Ek paket ve sistem/WSL ağ ayarı gerekmez. Tekil Windows proxy PID'si sabit script yolu ve rastgele instance kimliğiyle doğrulanır; kapatma sadece bu proje sürecini hedefler. Backend kapanış kilidi bırakılmadan yeniden başlatma tamamlanmış sayılmaz.

Gerçek final köprü kontrolü: health 200, yabancı origin 403, geometri ekleme 422, 1.539.671 byte CSV ve 242.936 byte JSONL ham dosyalarla aynı SHA256, iki SSE paketi arasında 0,508 s. Durdur/yeniden başlatma ve mevcut paneli tekrar açma kontrol edilir. Kanıt: `results/phase4/windows-proxy-verification.json`. Bu bir uçuş tekrarına veya navigasyon kaynağı değişimine yol açmaz.

## Veri akışı

```mermaid
flowchart LR
  G[Gazebo gerçek LiDAR / temas] --> M[Phase4 görev işçisi]
  P[PX4 / native MAVSDK] --> M
  M --> L[Yerel Gemma veya TinyStories]
  L --> V[JSON doğrulama / güvenlik vetosu]
  V --> P
  M --> F[CSV / JSONL / atomik canlı paket]
  F --> B[FastAPI / SSE]
  B --> U[React panel]
  S[SDF tam geometri] --> D[Yalnızca dashboard.data]
  D --> U
```

`dashboard.monitor` Gazebo tarayıcı görünümü için salt okunur sensör aboneliği açar. MAVSDK bağlantısı yalnızca görev işçisindedir; dashboard MAVLink UDP portunu ele geçirmez. İşçi telemetriyi 5 Hz atomik dosyaya yazar, SSE 2 Hz sunar. Kararlar en fazla 24, olaylar 12, tarayıcı izi 1800 örnek saklar. 1080 LiDAR ışını kontrol katmanında korunur; polar çizimde yalnızca her üçüncü ışın çizilir.

## İzolasyon ve görev sahipliği

Tam SDF duvar geometrisi `/api/geometry` yanıtında yalnızca görsel amaçla bulunur. Navigasyon modülleri dashboard'u import etmez. Görev ve seçim istekleri fazladan alanları reddeden Pydantic modelleridir; rota, duvar ve hedef eklemek HTTP 422 üretir. LLM yalnızca LiDAR sektörlerini, gözlenen yerel hafızayı ve yapılabilir eylemleri alır. Hedef yalnızca başarı değerlendiricisindedir.

API kilidi ve mevcut `mission.lock` / `demo.lock` aktif görevleri korur. Görev sırasında model/labirent değişimi, reset ve simülasyon kapatma reddedilir. Güvenli durdurma `mission.stop` isteği üretir; işçi hover ve gerçek PX4 inişini uygular. `kill` uçuş durdurma yöntemi değildir. Proje simülasyonunun PID başlangıç kimliği doğrulanır; başka süreçler hedef alınmaz.

## Ölçüm ve geçmiş

Bağlantı tazeliği doğrulanmazsa değerler `null` olur. Geçmiş kayıt haritası açıkça **KAYIT İNCELEME · CANLI DEĞİL** etiketlidir. Son görev sonucu ayrı `LAST_RECORDED_STATUS_NOT_LIVE` alanında taşınır; eski konum canlı gösterilmez. Ölçülmeyen temas sıfır değildir.

Deneyler kaynak hash'i, başlangıç denetimi, sensör politikası, checkpoint ve prompt sürümüyle gruplanır. Karşılaştırmada aynı kaynak ailesinin satırları görülebilir; farklı checkpoint/prompt sonuçlarının istatistikleri birleştirilmez. Phase3'ün 34 kaydı aynen korunur. Eğitim ekranı seçili çalışmanın veri sürümünü ve gerçek CSV/JSON metriklerini kullanır.

Phase4 karşılaştırmasındaki güvenlik sayacı, canlı panelle aynı tanımı kullanır: reddedilmiş model kararları + kaydedilmiş yürütme güvenlik ihlalleri. Böylece Hard'daki bir sensör abort'u, ham kayıtta `safety_violations=1` iken karşılaştırmada yanlışlıkla sıfır görünmez. Eski kaynakların ölçüm kapsamı kendi kayıtlarında değerlendirilir.

`/api/system`, Linux `/proc` üzerinden WSL toplam bellek, CPU farkı ve süreç RSS ölçer. RSS toplamı paylaşılan sayfaları çift sayabilir; model dosya boyutu çalışma belleği değildir. Ollama tahsis raporu Windows GPU kullanım yüzdesiyle eşdeğer değildir.

## Final masaüstü sunumu

`dashboard.viewer` mevcut Gazebo sunucusuna yalnızca ayrı GUI süreci (`gz sim -g`) bağlar. Fizik sunucusu ve sabit uçuş kaynağı değişmez; tam geometri bu süreçten modele aktarılmaz. Proje GUI'si PID başlangıç kimliğiyle izlenir; ikinci GUI açılmaz, güvenli simülasyon kapanışı sonrasında sadece bu GUI süreç grubu kapatılır. GUI kamera ayarları eski asset'in logs altında üretilmiş kopyasıdır; özgün asset değiştirilmez. Eski `<start_paused>true>` ayarı bu kopyada false yapılır; GUI açılışı telemetriyi durduramaz. Gerçek final Easy uçuşları WSLg Gazebo penceresiyle birlikte yürütüldü.

V5 Medium: JSONL'de 39 gerçek inference ve 39 uygulanan komut; CSV'de 7444 örnek. Native ULog son arming state 1 (DISARMED), landed true, hedefe en yakın NED mesafesi yaklaşık 0,020 m. `native-completion-*.json` ham kaynak hash'lerine bağlanır. Final Easy görevlerinde açık logger dosyası ayrıca tam proje PX4 `/proc/<pid>/fd` üzerinden salt okunur eşleştirilir; MAVLink portuna ikinci dinleyici eklenmez.
