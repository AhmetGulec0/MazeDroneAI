# Karşılaştırmalı deneyler

Bu belge yalnızca mevcut ham kayıtları yeniden okuyarak `scripts/report_phase3.py` ile üretildi. Son güncelleme (Türkiye): 2026-12-10T20:23:41.167188+03:00. Devam eden, henüz summary yazmamış görevler bu tabloda yoktur.

## Gerçek PX4 / Gazebo / LiDAR

| Model | Maze | Başarı/deneme | Ort. süre s | Ort. mesafe m | Karar toplam | Ort. karar s | Karar p95 s | Temas | Eylem veto | Tekrar ziyaret | Min LiDAR m | Döngü epizodu | Geçersiz model çıktı oranı |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| classical | easy | 3/3 | 120.341 | 28.670 | 24 | 3.839e-05 | 5.793e-05 | 0 | 0 | 0 | 1.655 | 0 | N/A |
| classical | hard | 0/1 | 331.411 | 71.276 | 44 | 3.563e-05 | 5.880e-05 | 0 | 0 | 6 | 1.646 | 1 | N/A |
| classical | medium | 3/3 | 474.693 | 129.354 | 117 | 4.044e-05 | 6.722e-05 | 0 | 0 | 39 | 1.604 | 0 | N/A |
| gemma | easy | 4/6 | 170.175 | 37.290 | 64 | 1.017 | 1.232 | 3 | 0 | 12 | 0.203 | 1 | 0.000 |
| gemma | hard | 0/3 | 413.542 | 86.967 | 126 | 0.773 | 0.902 | 0 | 0 | 31 | 1.693 | 9 | 0.000 |
| gemma | medium | 4/7 | 265.599 | 60.938 | 156 | 0.821 | 0.944 | 0 | 0 | 20 | 0.816 | 4 | 0.000 |
| tinystories | easy | 4/5 | 117.665 | 28.005 | 40 | 0.006 | 0.008 | 0 | 0 | 2 | 1.608 | 0 | 0.000 |
| tinystories | hard | 0/3 | 611.053 | 169.991 | 163 | 0.006 | 0.007 | 0 | 0 | 97 | 1.608 | 6 | 0.000 |
| tinystories | medium | 0/3 | 610.132 | 179.318 | 170 | 0.006 | 0.007 | 0 | 0 | 83 | 1.690 | 6 | 0.000 |

Yukarıdaki tablo bütün tarihi girişimlerin envanteridir; farklı sürümlerin final başarı oranı olarak kullanılmaz. Aşağıdaki kaynak grupları ayrı deneylerdir. FROZEN_FINAL_SOURCE yalnızca `config/phase3_final_runtime.json` SHA256 değeriyle birebir eşleşen görevleri içerir. Önceden çalışan deneylerde kaynak hash kaydı bulunmaması NOT RECORDED olarak gösterilir; geriye dönük hash uydurulmaz.

| Kaynak grubu | Kaynak SHA256 | Model | Maze | Başarı/deneme | Ort. karar s | p95 s | Döngü epizodu |
|---|---|---|---|---|---|---|---|
| DEVELOPMENT_OR_HISTORICAL_SOURCE | 344ec8e5e7c45fb3dd223f75e88580e22c336f28f3c01927126958455f641778 | gemma | medium | 1/2 | 0.811 | 0.974 | 1 |
| DEVELOPMENT_OR_HISTORICAL_SOURCE | 690723342bcc299e6ad90129bca99118c604aeb23b366b8604829468421398f9 | gemma | medium | 0/1 | 0.906 | 0.990 | 3 |
| DEVELOPMENT_OR_HISTORICAL_SOURCE | NOT RECORDED | classical | easy | 1/1 | 4.003e-05 | 5.793e-05 | 0 |
| DEVELOPMENT_OR_HISTORICAL_SOURCE | NOT RECORDED | classical | hard | 0/1 | 3.563e-05 | 5.880e-05 | 1 |
| DEVELOPMENT_OR_HISTORICAL_SOURCE | NOT RECORDED | classical | medium | 1/1 | 3.456e-05 | 6.637e-05 | 0 |
| DEVELOPMENT_OR_HISTORICAL_SOURCE | NOT RECORDED | gemma | easy | 1/1 | 1.328 | 5.690 | 0 |
| DEVELOPMENT_OR_HISTORICAL_SOURCE | NOT RECORDED | gemma | hard | 0/3 | 0.773 | 0.902 | 9 |
| DEVELOPMENT_OR_HISTORICAL_SOURCE | NOT RECORDED | gemma | medium | 2/3 | 0.726 | 0.933 | 0 |
| DEVELOPMENT_OR_HISTORICAL_SOURCE | NOT RECORDED | tinystories | easy | 2/3 | 0.006 | 0.008 | 0 |
| DEVELOPMENT_OR_HISTORICAL_SOURCE | NOT RECORDED | tinystories | hard | 0/3 | 0.006 | 0.007 | 6 |
| DEVELOPMENT_OR_HISTORICAL_SOURCE | NOT RECORDED | tinystories | medium | 0/3 | 0.006 | 0.007 | 6 |
| DEVELOPMENT_OR_HISTORICAL_SOURCE | b4e834388606a26dbbe7e9d3006b27cbb8cf82de823e96cd032d7c7bdc9e8bb1 | classical | easy | 2/2 | 3.757e-05 | 7.913e-05 | 0 |
| DEVELOPMENT_OR_HISTORICAL_SOURCE | b4e834388606a26dbbe7e9d3006b27cbb8cf82de823e96cd032d7c7bdc9e8bb1 | classical | medium | 2/2 | 4.338e-05 | 7.230e-05 | 0 |
| DEVELOPMENT_OR_HISTORICAL_SOURCE | b4e834388606a26dbbe7e9d3006b27cbb8cf82de823e96cd032d7c7bdc9e8bb1 | gemma | easy | 1/2 | 1.045 | 1.232 | 1 |
| DEVELOPMENT_OR_HISTORICAL_SOURCE | b4e834388606a26dbbe7e9d3006b27cbb8cf82de823e96cd032d7c7bdc9e8bb1 | tinystories | easy | 1/1 | 0.006 | 0.008 | 0 |
| FROZEN_FINAL_SOURCE | 6f63183705c2913788462e786f933a96850e30b70dcb72c0d8eee948f1cbdfc0 | gemma | easy | 2/3 | 0.791 | 0.945 | 0 |
| FROZEN_FINAL_SOURCE | 6f63183705c2913788462e786f933a96850e30b70dcb72c0d8eee948f1cbdfc0 | gemma | medium | 1/1 | 0.744 | 0.856 | 0 |
| FROZEN_FINAL_SOURCE | 6f63183705c2913788462e786f933a96850e30b70dcb72c0d8eee948f1cbdfc0 | tinystories | easy | 1/1 | 0.007 | 0.013 | 0 |

### Güncel model arayüzlerini aynı kalkış kontrol grubu içinde okuma

Bu tablo Gemma v6, aynı seçili TinyStories checkpoint/protokolü ve classical v2 kullanır. Heading-only kontrol ile son referans tutuşu birbirine eklenmez. Aynı kontrol etiketi içindeki farklı kaynak hashleri yukarıdaki kaynak tablosunda ayrıca görülebilir; bunlar aynı binary kaynak sürümü olarak sunulmaz.

| Kalkış kontrol grubu | Model arayüzü | Maze | Başarı/deneme | Temas | Ort. karar s | p95 s |
|---|---|---|---|---|---|---|
| legacy-heading-only-v1 | gemma | easy | 2/3 | 0 | 1.093 | 1.331 |
| legacy-heading-only-v1 | gemma | medium | 1/3 | 0 | 0.860 | 0.982 |
| legacy-heading-only-v1 | gemma | hard | 0/1 | 0 | 0.689 | 0.830 |
| legacy-heading-only-v1 | tinystories | easy | 3/3 | 0 | 0.006 | 0.007 |
| legacy-heading-only-v1 | tinystories | medium | 0/3 | 0 | 0.006 | 0.007 |
| legacy-heading-only-v1 | tinystories | hard | 0/3 | 0 | 0.006 | 0.007 |
| legacy-heading-only-v1 | classical | easy | 3/3 | 0 | 3.839e-05 | 5.793e-05 |
| legacy-heading-only-v1 | classical | medium | 3/3 | 0 | 4.044e-05 | 6.722e-05 |
| legacy-heading-only-v1 | classical | hard | 0/1 | 0 | 3.563e-05 | 5.880e-05 |
| onboard-reference-hold-v2 | gemma | easy | 2/3 | 3 | 0.791 | 0.945 |
| onboard-reference-hold-v2 | gemma | medium | 1/1 | 0 | 0.744 | 0.856 |
| onboard-reference-hold-v2 | tinystories | easy | 1/1 | 0 | 0.007 | 0.013 |

Görev süresi Recorder başlangıcından doğrulanmış iniş/disarm ve kapanışa kadar gerçek geçen süredir; yalnızca rota süresi değildir. Model yükleme/soğuk ilk üretim gecikmeleri çıkarılmadı. Simülasyonun gerçek zamana oranı bütün uçuşlarda sabit kabul edilmez; telemetry.csv üzerindeki iki saat ve son `coordinate-control-audit.json` dosyasındaki observed_sim_to_wall_ratio bu sınırı denetlemeye yarar. Tek makinedeki bu küçük örneklem donanımdan bağımsız performans sıralaması değildir.

Başarısız ve tanı için durdurulan bütün Phase 3 denemeleri paydaya dahildir. Ortalamalar başarısızları da kapsar; p95 tamamlanan ham karar sürelerinden hesaplanır. Classical kararları LLM kararı sayılmaz. Deneyler çoğunlukla headless; Windows demo doğrulaması GUI istenerek başlatıldı. Ortak sınırlar 1,5 m irtifa, 0,5 m/s hız, 4 m adım, aynı değiştirilmemiş dünyalar ve 600 s görev sınırıyla yürütüldü. İlk entegrasyon uçuşu hata tanısı sonrası erken durduruldu. Gemma v4/v5 komut üretimi ve v6 göreli çıkış etiketi ayrı sürümlerdir. v6 etiketinin komut adına sabit çevirisi yön seçmez; özgün model JSON yanıtı generated.raw_text içinde saklanır. Kalkış yönü oturmayan üçüncü Medium uçuşundan sonra Phase 3 başlangıcına fiziksel HOVER yerleşme kontrolü eklendi. Bu sürüm değişimleri nedeniyle sonuçlar tek sabit tedavinin istatistiksel güven aralığı olarak yorumlanmamalıdır.

| Model | Maze | Gerçek prompt sürümü | Kalkış kontrol sürümü | Başarı/deneme | İlk karardan önce hold doğrulaması |
|---|---|---|---|---|---|
| classical | easy | classical-observable-v2 | legacy-heading-only-v1 | 3/3 | 3/3 |
| classical | hard | classical-observable-v2 | legacy-heading-only-v1 | 0/1 | 1/1 |
| classical | medium | classical-observable-v2 | legacy-heading-only-v1 | 3/3 | 3/3 |
| gemma | easy | phase3-relative-exit-label-v6 | legacy-heading-only-v1 | 2/3 | 3/3 |
| gemma | easy | phase3-relative-exit-label-v6 | onboard-reference-hold-v2 | 0/1 | 0/1 |
| gemma | easy | phase3-relative-exit-label-v6 | onboard-reference-hold-v2 | 2/2 | 2/2 |
| gemma | hard | phase3-observed-exit-facts-reason-first-v5 | legacy-heading-only-v1 | 0/1 | 0/1 |
| gemma | hard | phase3-observed-exit-facts-reason-first-v5 | legacy-heading-only-v1 | 0/1 | 1/1 |
| gemma | hard | phase3-relative-exit-label-v6 | legacy-heading-only-v1 | 0/1 | 1/1 |
| gemma | medium | phase3-observed-exit-facts-reason-first-v4 | legacy-heading-only-v1 | 1/1 | 0/1 |
| gemma | medium | phase3-observed-exit-facts-reason-first-v5 | legacy-heading-only-v1 | 1/2 | 0/2 |
| gemma | medium | phase3-relative-exit-label-v6 | legacy-heading-only-v1 | 1/3 | 3/3 |
| gemma | medium | phase3-relative-exit-label-v6 | onboard-reference-hold-v2 | 1/1 | 1/1 |
| tinystories | easy | compact-v1-original-512-tokenizer | legacy-heading-only-v1 | 0/1 | 0/1 |
| tinystories | easy | compact-v1-original-512-tokenizer | legacy-heading-only-v1 | 3/3 | 3/3 |
| tinystories | easy | compact-v1-original-512-tokenizer | onboard-reference-hold-v2 | 1/1 | 1/1 |
| tinystories | hard | compact-v1-original-512-tokenizer | legacy-heading-only-v1 | 0/3 | 3/3 |
| tinystories | medium | compact-v1-original-512-tokenizer | legacy-heading-only-v1 | 0/3 | 3/3 |

| Görev (ham kayıt) | Model | Maze | Sonuç / sınıf | Süre s | Karar | Min m | İniş |
|---|---|---|---|---|---|---|---|
| [20261210T122828801816_navigate](../results/phase3/flights/20261210T122828801816_navigate/summary.json) | tinystories | easy | FAILED / Yanlış yön kararı / Diğer | 107.785 | 8 | 1.698 | True |
| [20261210T123048609803_navigate](../results/phase3/flights/20261210T123048609803_navigate/summary.json) | gemma | medium | COMPLETED / YOK | 172.994 | 12 | 1.553 | True |
| [20261210T123416666074_navigate](../results/phase3/flights/20261210T123416666074_navigate/summary.json) | gemma | medium | COMPLETED / YOK | 169.946 | 12 | 1.562 | True |
| [20261210T123741516591_navigate](../results/phase3/flights/20261210T123741516591_navigate/summary.json) | gemma | medium | FAILED / Konum hatası | 29.173 | 0 | 0.826 | True |
| [20261210T123833568450_navigate](../results/phase3/flights/20261210T123833568450_navigate/summary.json) | gemma | hard | FAILED / Döngü | 329.367 | 35 | 1.693 | True |
| [20261210T124453118143_navigate](../results/phase3/flights/20261210T124453118143_navigate/summary.json) | gemma | hard | FAILED / Döngü | 301.739 | 33 | 1.699 | True |
| [20261210T125045131058_navigate](../results/phase3/flights/20261210T125045131058_navigate/summary.json) | gemma | hard | FAILED / Görev zaman aşımı | 609.520 | 58 | 1.693 | True |
| [20261210T130215266539_navigate](../results/phase3/flights/20261210T130215266539_navigate/summary.json) | tinystories | medium | FAILED / Görev zaman aşımı | 610.377 | 57 | 1.690 | True |
| [20261210T131346087614_navigate](../results/phase3/flights/20261210T131346087614_navigate/summary.json) | tinystories | medium | FAILED / Görev zaman aşımı | 609.647 | 57 | 1.708 | True |
| [20261210T132512520925_navigate](../results/phase3/flights/20261210T132512520925_navigate/summary.json) | tinystories | medium | FAILED / Görev zaman aşımı | 610.374 | 56 | 1.717 | True |
| [20261210T133642364223_navigate](../results/phase3/flights/20261210T133642364223_navigate/summary.json) | tinystories | hard | FAILED / Görev zaman aşımı | 611.390 | 54 | 1.608 | True |
| [20261210T134813534417_navigate](../results/phase3/flights/20261210T134813534417_navigate/summary.json) | tinystories | hard | FAILED / Görev zaman aşımı | 610.612 | 54 | 1.675 | True |
| [20261210T135943780137_navigate](../results/phase3/flights/20261210T135943780137_navigate/summary.json) | tinystories | hard | FAILED / Görev zaman aşımı | 611.156 | 55 | 1.677 | True |
| [20261210T141114286948_navigate](../results/phase3/flights/20261210T141114286948_navigate/summary.json) | tinystories | easy | COMPLETED / YOK | 112.124 | 8 | 1.703 | True |
| [20261210T141335122382_navigate](../results/phase3/flights/20261210T141335122382_navigate/summary.json) | tinystories | easy | COMPLETED / YOK | 112.028 | 8 | 1.668 | True |
| [20261210T141558807979_navigate](../results/phase3/flights/20261210T141558807979_navigate/summary.json) | gemma | easy | COMPLETED / YOK | 120.125 | 8 | 1.666 | True |
| [20261210T141827772024_navigate](../results/phase3/flights/20261210T141827772024_navigate/summary.json) | classical | easy | COMPLETED / YOK | 111.970 | 8 | 1.655 | True |
| [20261210T142051606703_navigate](../results/phase3/flights/20261210T142051606703_navigate/summary.json) | classical | medium | COMPLETED / YOK | 443.711 | 39 | 1.640 | True |
| [20261210T142917413603_navigate](../results/phase3/flights/20261210T142917413603_navigate/summary.json) | classical | hard | FAILED / Döngü | 331.411 | 44 | 1.646 | True |
| [20261210T160439057237_navigate](../results/phase3/flights/20261210T160439057237_navigate/summary.json) | gemma | medium | FAILED / Görev zaman aşımı | 611.607 | 56 | 0.816 | True |
| [20261210T161507450985_navigate](../results/phase3/flights/20261210T161507450985_navigate/summary.json) | gemma | medium | FAILED / Döngü | 216.939 | 28 | 0.862 | True |
| [20261210T161901156924_navigate](../results/phase3/flights/20261210T161901156924_navigate/summary.json) | gemma | medium | COMPLETED / YOK | 329.831 | 24 | 1.572 | True |
| [20261210T162447903544_navigate](../results/phase3/flights/20261210T162447903544_navigate/summary.json) | tinystories | easy | COMPLETED / YOK | 126.394 | 8 | 1.699 | True |
| [20261210T162711422440_navigate](../results/phase3/flights/20261210T162711422440_navigate/summary.json) | classical | easy | COMPLETED / YOK | 125.659 | 8 | 1.684 | True |
| [20261210T162933885640_navigate](../results/phase3/flights/20261210T162933885640_navigate/summary.json) | classical | easy | COMPLETED / YOK | 123.394 | 8 | 1.689 | True |
| [20261210T163154248388_navigate](../results/phase3/flights/20261210T163154248388_navigate/summary.json) | classical | medium | COMPLETED / YOK | 488.034 | 39 | 1.663 | True |
| [20261210T164018853627_navigate](../results/phase3/flights/20261210T164018853627_navigate/summary.json) | classical | medium | COMPLETED / YOK | 492.335 | 39 | 1.604 | True |
| [20261210T164848436636_navigate](../results/phase3/flights/20261210T164848436636_navigate/summary.json) | gemma | easy | COMPLETED / YOK | 142.660 | 8 | 1.616 | True |
| [20261210T165128188813_navigate](../results/phase3/flights/20261210T165128188813_navigate/summary.json) | gemma | easy | FAILED / Konum hatası / Döngü | 365.246 | 32 | 1.163 | True |
| [20261210T170017845550_navigate](../results/phase3/flights/20261210T170017845550_navigate/summary.json) | gemma | easy | COMPLETED / YOK | 153.051 | 8 | 1.278 | True |
| [20261210T170307937843_navigate](../results/phase3/flights/20261210T170307937843_navigate/summary.json) | gemma | easy | COMPLETED / YOK | 133.075 | 8 | 1.375 | True |
| [20261210T170537799841_navigate](../results/phase3/flights/20261210T170537799841_navigate/summary.json) | gemma | easy | FAILED / Çarpışma | 106.895 | 0 | 0.203 | True |
| [20261210T170742188166_navigate](../results/phase3/flights/20261210T170742188166_navigate/summary.json) | gemma | medium | COMPLETED / YOK | 328.701 | 24 | 1.585 | True |
| [20261210T171327843307_navigate](../results/phase3/flights/20261210T171327843307_navigate/summary.json) | tinystories | easy | COMPLETED / YOK | 129.995 | 8 | 1.608 | True |

İlk TinyStories başarısız uçuşunda gerçek izinli eylem sırası eğitim sırasından farklıydı; sıralama sabitlendi. Kaydı ve gerçek hata değişmedi. [Analiz JSONL](../results/phase3/flight-analysis.jsonl), [CSV](../results/phase3/flight-analysis.csv) ve deney başlatma manifestleri `results/phase3/experiments/` içindedir.

## Hard sensör kısıtı ve başarısızlık nedenleri

[Sensör kısıtı analizi](../results/phase3/sensor-limit-analysis.json), değiştirilmemiş Hard dünyasında başlangıç kuzeyi ve (east=8,north=8) doğu koridorunda yaklaşık 33,755 m merkez ışını duvar uzaklığı bulur. LiDAR sınırı 30 m olduğundan katı sektör indirgeme UNKNOWN verir ve ileri güvenlik vetosu sürer. Bu iki geçiş çıkarıldığında iyimser hücre merkezi erişilebilir küme yalnızca 7 hücredir ve hedef içermez. Bu uçuş sonrası geometri analizi yalnızca teşhistir; runtime/model bunu okumaz. Gerçek görevlerde aynı yönlerde 14 UNKNOWN gözlemi kayıtlıdır. Bu nedenle Hard zaman aşımı/döngüsü yalnızca model kalitesi olarak yorumlanmaz. Dünyalar, menzil ve UNKNOWN güvenlik kuralı başarı için değiştirilmedi; aynı fiziksel engelin yeni zaman aşımı tekrarları kaynak tasarrufu için yapılmadı.

TinyStories Medium: aynı checkpoint ile üç gerçek uçuş başarısızdır. İlk başarısız Medium kaydının offline replay karşılaştırmasında 57 kararın 54'ü görünür öğretmenle eşleşir; az sayıdaki farklı seçim kapalı döngü hatasını büyütür. Döngü bayrağını eğitimdeki dar spinning anlamına indirgeme replay eşleşmesini artırmadı; gerekçesiz yeniden eğitim yapılmadı. Bu bir gerçek model genelleme sınırıdır. İlk iki Gemma Hard v5 denemesinde LEFT/RIGHT gerekçesine TURN_AROUND komutu eşlik etti; v6 gerçek göreli etiket ve uygulanan komutu ayrı kaydetti, fakat Hard sensör engelini aşamadı. Kalkış yönü kararsız üçüncü eski Medium uçuşu ise model kararı öncesi güvenli inişle bitti.

Arm öncesi başlatma/lock reddi: 10; bunlar uçuş değildir ve uçuş başarı paydasına eklenmez. Ayrı deney manifesti ve stdout logları korunur. Başlangıç yarışından sonra demo kilidi simülasyon hazırlığını da kapsar; [kilit kontrolünde](../results/phase3/startup-lock-check.json) ikinci başlatıcı reddedildi ve mevcut simülasyon kimliği değişmedi.

## Sentetik görülmemiş topoloji değerlendirmesi

| Sürüm | Seed | Validation accuracy | Test accuracy | Test macro F1 | Serbest geçersiz oran | Süre s | Peak RSS MiB |
|---|---|---|---|---|---|---|---|
| v2 orijinal | 42 | 0.545 | 0.555 | 0.460 | 1.000 | 14.410 | NOT MEASURED |
| v2 fine-tuned | 42 | 0.998 | 0.989 | 0.989 | 0.000 | 116.636 | 513.625 |
| v2 fine-tuned | 43 | 0.998 | 0.989 | 0.989 | 0.000 | 118.966 | 514.504 |
| v2 fine-tuned | 44 | 0.999 | 0.995 | 0.995 | 0.000 | 142.632 | 510.996 |

Bu tablo uçuş değildir. Train/validation/test 15000/3000/3000, topoloji ayrımı 149/32/32; her sınıf dengelidir. Seçim yalnızca validation kullanır. v1 pilot ve öğretmen hatası bulunan eski sonuçlar ayrı klasörlerde korunur. Altı elle yazılmış zor gözlemde gerçek TinyStories üretimi 4/6 olduğundan, yüksek test doğruluğu evrensel politika doğruluğu sayılmaz.

Bağımsız, veri kümeleri ve final dünyalar dışındaki 10 yeni sentetik topolojide kapalı döngü sonuçları (fiziksel uçuş DEĞİL):

| Model | Hedef / deneme |
|---|---|
| original | 0/10 |
| finetuned | 9/10 |
| classical | 9/10 |

## Kaynak kullanımı

Gemma metadata parametre sayısı 3,880,101,888; yerel model paket boyutu 3,350,272,403 bayt (Ollama metadata; vision bileşeni dahil paket). Ollama `size_vram` 2,882,482,994 bayt, ölçüm anındaki model tahsisidir. Gerçek llama-server working set snapshot 1,858,715,648 bayt; modelin tek başına peak RAM değeri değildir. Ölçüm zamanları JSON kaynaklarında bulunur. TinyStories 260032 parametre, checkpoint 1056055 bayt; eğitim peak RSS 514.504 MiB, bütün PyTorch sürecini içerir. CPU VRAM 0; GPU inference NOT MEASURED. Classical öğrenilmiş parametre/model dosyası yok, model-only RAM/VRAM uygulanamaz; bütün uçuş süreci RAM NOT MEASURED.

Gerçek TinyStories uçuş worker peak RSS: 217.520 MiB (Python/PyTorch dahil).

| Model | Parametre | Dosya bayt | RAM gözlemi / türü | VRAM gözlemi / türü |
|---|---|---|---|---|
| Gemma 3 4B | 3880101888 | 3350272403 | 1858715648 B llama-server working-set snapshot | 2882482994 B Ollama tahsisi |
| Fine-tuned TinyStories | 260032 | 1056055 | 217.520 MiB inference worker peak RSS | 0 B CPU tahsisi; GPU inference NOT MEASURED |
| Classical Baseline | N/A | N/A | NOT MEASURED uçuş süreci | N/A öğrenilmiş model |

RAM sütunundaki snapshot ve peak ölçümleri aynı metrik değildir; yalnızca model ağırlık belleği diye yorumlanmaz. Döngü epizodu, yapılandırılmış döngü işaretinin pasiften aktife geçişidir; benzersiz grafik çevrimi sayısı değildir. Geçersiz çıktı oranı yanıt/hata istekleri üzerinden hesaplanır; hiç model yanıtı olmayan görevlerde NOT MEASURED kalır.

Yeniden devam edilen oturumun zaman damgalı kaynak snapshotları `results/phase3/resource-snapshots/` içindedir. Her frozen görev, ZIP kaynak kopyası ve manifestine bağlanır; arşivler `results/phase3/frozen/` altında korunur.

Eski classical summary kayıtlarında checkpoint alanı ortak varsayılan metinden dolayı Ollama olarak yazılmıştı; bu bir metadata hatasıdır. Gerçek provider classical, digest null, llm_decisions 0 ve karar olayı baseline_raw olarak kayıtlıdır. Algoritma Gemma kullanmadı. Yeni kayıtta checkpoint null; analizde uygulanamaz olarak normalize edilir ve checkpoint_raw özgün değeri korur. Bu metadata düzeltmesinin kaynak hash değişimi de ayrı gruptur.

Son heading-only Gemma Easy denemesinde kalkış sonrası tutulan yaklaşık 0,9 m konum kayması, ilk 4 m adımın kavşak merkezini aşmasına ve gerçek ileri açıklığın güvenlik eşiğinin altında kalmasına yol açtı. Deneme tanı sonrası güvenli durduruldu. Son genel kontrol düzeltmesi onboard-reference-hold-v2, yalnızca kalkış öncesi gerçek MAVSDK konumunu referans alır; harita/hedef kullanmaz. 1,25 m üzeri başlangıç kayması otomatik toparlanmaya çalışılmadan inişle sonlandırılır. Referans tutuşu gerçek offboard HOVER ile doğrulanır. Yeni kontrol ve önceki heading-only sonuçları ayrı sürüm gruplarıdır.

Başlangıç telemetrisinde aşırı konum ve hız kestirimi uç değerleri de görüldü; bunlar fiziksel olarak o mesafenin uçulduğunun kanıtı değildir. Temaslı kalkış denemesinde yakalanan onboard referans north=424,96 / east=1635,01 m, maksimum yatay hız kestirimi yaklaşık 86,8 m/s idi. Başlangıç konumu henüz güvenilir olmadan referans yakalanması açık engeldir; son toparlanma eşiği bu hatalı referansa uçmayı reddetti, fakat otomatik kalkıştaki önceki temasları önleyemedi. Harita ölçekli iz grafiği açıkça sabit görüntü penceresi kullanır ve pencere dışı örnek sayısını gösterir; tam ham kapsam ayrı grafikte korunur. CSV/JSONL, metrikler ve ham örnekler kırpılmadı. 0,5 m/s değeri offboard komut sınırıdır; önceki standart otomatik kalkışın bütününü sınırladığı iddia edilmez.

Önemli gerçek başarısızlık: 1 görevde ilk LLM kararından önce kalkış/yerleşme aşamasında toplam 3 temas kaydedildi. Üçüncü yeni Gemma Easy girişiminde 1,25 m toparlanma sınırı aşıldı; hareketi geri toparlama reddedildi ve iniş/disarm doğrulandı, fakat temaslar daha önce otomatik kalkış sırasında olmuştu. Bu sınır otomatik kalkışın tümünü güvenceye almaz. Toparlanma vetosu sayısı 1; eylem vetosundan ayrı tutulur. Kayıt başarı paydasından çıkarılmadı. Kalkış/estimatör güvenilirliği çözülmeden sistem güvenilir otonomi kabulü almış sayılmaz.

## Grafikler

![Gerçek CPU eğitim eğrileri](../results/phase3/figures/training-v2.png)

![Sentetik test confusion matrix](../results/phase3/figures/confusion-v2.png)

![Gerçek telemetri izleri; kesikli çizgi başarısız](../results/phase3/figures/real-trajectories.png)

![Gerçek uçuş başarıları, kaynak sürümleri ayrı](../results/phase3/figures/model-comparison.png)

![Gerçek karar gecikmeleri](../results/phase3/figures/decision-latency.png)

![Başlangıç uç değerleri dahil ham telemetri kapsamı](../results/phase3/figures/real-telemetry-extents.png)

<!-- PHASE4_FINAL_COMPARISON -->

## Phase 4 final — ayrı kaynak ve model grupları

Yukarıdaki Phase3 bölümü tarihsel envanterdir. Güncel sonuçlar o toplamlara eklenmez. [Tam Phase4 raporu](PHASE4_REPORT.md).

Aktif V5 kendi test grubunda %99,825; yeni 20 sentetik kapalı döngüde V5 20/20, orijinal 1/20, klasik 20/20. Sentetik sonuçlar gerçek uçuş değildir. Kaynak `d2d575f606695ab08e28a6291a57aa8708eea31e00052cf7aa8531ea58c628dd`.

| Model / labirent | Son kaynakta gerçek sonuç | Kapsam |
|---|---|---|
| V5 Easy | 3/4 | Sıfır temas ve disarm doğrulanmış hedef başarısı; yalnızca kendi checkpoint/bütçe grubu |
| V5 Medium | 1/1 | Sıfır temas ve disarm doğrulanmış hedef başarısı; yalnızca kendi checkpoint/bütçe grubu |
| Gemma Easy | 0/1 | Sıfır temas ve disarm doğrulanmış hedef başarısı; yalnızca kendi checkpoint/bütçe grubu |
| Gemma Hard | 0/1 | 257,6 s / 24,45 m / sıfır temas; UNKNOWN nedeniyle güvenli iniş |

Gemma Medium Phase3 final kaynağında 1/1 idi; son Phase4 kaynağında ayrıca ölçülmediyse bu sonuç güncel başarı gibi sunulmaz. V3 Medium başarısızlığı V5 sonucundan ayrıdır.
