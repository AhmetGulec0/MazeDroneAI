# Mimari ve güvenlik

```mermaid
flowchart LR
  G[Gazebo fizik ve sensörler] --> P[PX4 SITL stabilizasyon]
  G --> S[Sensör işleme ve kapsam]
  P --> T[MAVSDK telemetri]
  T --> C[Görev kontrolü]
  S --> C
  H[Konum ve ziyaret geçmişi] --> C
  C --> L[Yerel Ollama / Gemma]
  L --> J[Katı JSON doğrulama]
  J --> V[Hareket doğrulama ve çarpışma önleme]
  S --> V
  V --> M[Hareket yürütme / gelecekte]
  M --> P
  C --> B[Klasik algoritma karşılaştırması]
  T --> D[Günlükler ve panel]
```

## Phase 1 uygulaması

`src/safety/decision.py`: altı eylem, tür ve uzunluk sınırı; fazla ve yinelenen anahtarlar, Markdown kod blokları, bozuk JSON reddedilir.
`src/llm/client.py`: yalnızca yerel HTTP; proxy kullanılmaz, şema ve zaman sınırı uygulanır. Çıktı bir hareket komutuna çevrilmez.
`src/sensors/coverage.py`: taze ve sonlu ölçüm için muhafazakâr yön sorgusu. Tüm araç hacmi, fren mesafesi, tarama dönüşümü ve hareket hacmi güvenlik kontrolü değildir.
`scripts/check_telemetry.py`: izin verilen proje SITL süreci kontrolü ve salt okunur konum alımı. Yalnızca simülasyon ağında kullanılır; loopback'te çalışan diğer MAVLink yönlendiricilerini devre dışı tutun.

## Gelecek bileşenler

`drone`: doğrulanmış eylemi kısa mesafe/heading hedefine çevirme.
`sensors`: gerçek Gazebo LaserScan alımı, sensör-gövde dönüşümü, zaman ve kapsam takibi.
`navigation`: görev durum makinesi ve BFS/A*/duvar izleme karşılaştırması.
`memory`: konum ve ziyaret geçmişi.
`safety`: bağımsız sınır, timeout ve çarpışma engeli.
`telemetry`: konum, hız ve sağlık kayıtları.
`dashboard`: Streamlit değerlendirme ekranı.

LLM zaman aşımı veya geçersiz karar yeni hareket üretmemelidir. Hareket yürütme geldiğinde bağımsız watchdog, güvenli bekleme ve PX4 failsafe birlikte tasarlanmalıdır. LAND da serbest metinden doğrudan uygulanmaz.

## LiDAR sınırları

Kesin yatay FoV, örnek sayısı, montaj pozisyonu ve menzil, sabitlenmiş PX4 Gazebo alt modülünün SDF dosyasından okunmalıdır. Çalışan gerçek scan mesajındaki `angle_min`, `angle_max`, `angle_step`, `range_min`, `range_max` ile karşılaştırılır. Dikey olarak yalnızca tek düzlem ölçülür; üst/alt engeller gözlenemez. Montaj yaw/pitch dönüşümü uygulanmadan tarama açısı dünya yönü kabul edilmez. Ölçülmeyen arka yön ve sonsuz dönüşler açık alan değildir.

Gazebo Transport topic'leri başlangıç için yeterlidir. ROS 2 Jazzy ve `ros_gz_bridge` ancak tüketici gerektirdiğinde eklenir; MAVSDK tam 2D scan verisi için Gazebo Transport yerine geçmez.

### Sabitlenmiş SDF incelemesi

PX4 v1.16.0 alt modülü `e05f4312d3f28aa621157610584a4870406cb6d3` üzerinde `lidar_2d_v2/model.sdf`: yatay -2.356195..+2.356195 rad (yaklaşık 270 derece), 1080 örnek, 30 Hz, 0.1..30 m ve 0.001 m Gaussian standart sapma. Arka tarafta yaklaşık 90 derece kör bölge vardır. X500 üzerindeki include pozu `0.12 0 0.26 0 0 0`, sensörün link içindeki pozu `0 0 0.055 0 0 0` olarak tanımlıdır. `always_on=0` nedeniyle gerçek bir scan abonesiyle üretim ayrıca sınanmalıdır. Bunlar kaynak tanımlarıdır; gerçek çalışma ölçümü yerine geçmez.
