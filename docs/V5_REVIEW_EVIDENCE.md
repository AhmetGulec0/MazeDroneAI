# TinyStories V5 akademik inceleme kanıtları

## Eğitim ve checkpoint zinciri

Çalışma kimliği `20261210T220548_v5_warmstart_seed47`. [Ham eğitim geçmişi](../results/phase4/training/20261210T220548_v5_warmstart_seed47/history.csv), [eğitim sonu metrikleri](../results/phase4/training/20261210T220548_v5_warmstart_seed47/metrics.json) ve [eğitim öncesi baseline](../results/phase4/training/20261210T220548_v5_warmstart_seed47_baseline/metrics.json) mevcut dosyalardan alınmıştır.

| Rol | Arşivdeki dosya | SHA-256 |
|---|---|---|
| Başlangıç, V4 seed 46 | [V4 best.pt](../models/tinystories/phase4-runs/20261210T215609_v4_warmstart_seed46/best.pt) | `a1af77d2bbbde5808df5dcf676af42cff85fe777c027d988de43a3b10c0578d0` |
| Eğitimden seçilen V5 seed 47 | [V5 best.pt](../models/tinystories/phase4-runs/20261210T220548_v5_warmstart_seed47/best.pt) | `16e1e45c4e554b20dc2637508f60795aafda4af78155341580069a5a1298de77` |
| V5 eğitim veri manifesti | [manifest.json](../data/phase4/v5/manifest.json) | `347f4b5128cd8196acbd1d9dbcc92d0056c55ca44b9895b68d9c89d412ffeac4` |

Baseline aynı V5 doğrulama ve test bölümlerinde V4 ağırlıklarıyla ölçüldü. V5 checkpoint metadata'sındaki `source_sha256` V4 dosya hash'iyle, `dataset_sha256` V5 veri manifestiyle eşleşir. Eğitim 400 adım sürdü. [Aktif model manifestindeki](../config/phase4/tinystories_active.json) `best.pt`, doğrulamada seçilen 350. adımın ağırlıklarıdır. Seçim doğruluk, macro F1 ve kayıp sırasını izler. Başlangıç manifesti [tinystories_v4.json](../config/phase4/tinystories_v4.json) dosyasıdır.

### Eğitim komutu ve ayarlar

Depo kökünden WSL'deki eğitim ortamında giriş komutu şöyledir. Komut, [eğitim betiğinin](../scripts/train_phase4.py) `--v5` dalından ve kayıtlı çalışma ayarlarından doğrulandı. Ayrı bir terminal komut kaydı bulunamadı.

```bash
~/MazeDroneAI/training-venv/bin/python scripts/train_phase4.py --v5
```

- CPU, 4 PyTorch iş parçacığı, seed 47, 260.032 parametre, 400 adım.
- AdamW, weight decay 0,01, gradyan norm sınırı 1, kosinüs öğrenme oranı 0,0001 → 0,00002.
- Her 64 örneklik batch'te 32 döngüsel müfredat örneği ve rastgele örneklenen 32 topoloji satırı. Her 50 adımda tam doğrulama. CSV'deki `validation_loss` ilk 64 doğrulama satırından hesaplanır.
- Kullanılan protokol `phase4-edge-marks-parent-allowed-v4`. Baseline → V5 test doğruluğu %99,425 → %99,825, macro F1 0,994249 → 0,998250. Bu sayılar sentetik eylem sınıflandırması ölçümleridir.

### V5 veri ayrımı

| Ayrım | Satır | Topoloji | Kaynak |
|---|---:|---:|---|
| [Eğitim](../data/phase4/v5/train.jsonl) | 24.325 | 501 | V4 eğitim bölümünden 20.000 satır ve 4.325 soyut gözlem-hafıza örneği |
| [Doğrulama](../data/phase4/v5/validation.jsonl) | 4.000 | 102 | Eğitimden ayrı topolojiler |
| [Test](../data/phase4/v5/test.jsonl) | 4.000 | 101 | Eğitim ve doğrulamadan ayrı topolojiler |

Dosya hash'leri [manifestle](../data/phase4/v5/manifest.json) eşleşir. Manifest yeni holdout üretiminde başlangıç seed değerini 60000 olarak kaydeder. Son demo dünyaları ayrım dışında bırakıldı. Gerçek uçuşlardan eğitim satırı kullanılmadı.

## ArduPilot + Gazebo ham kararları

| Kabul uçuşu | Ham olay akışı | Özet | Tam karar dizisi |
|---|---|---|---:|
| Easy V2 | [events.jsonl](../results/ardupilot/flights/20261213T081733479353_navigate/events.jsonl) | [Kabul özeti](../academic-delivery/DENEY_SONUCLARI/ArduPilot-V2/easy_v2/summary.json) | 21 |
| Medium V2 | [events.jsonl](../results/ardupilot/flights/20261213T084156995837_navigate/events.jsonl) | [Kabul özeti](../academic-delivery/DENEY_SONUCLARI/ArduPilot-V2/medium_v2/summary.json) | 49 |

Her dosyada `model.digest` bir kez V5 SHA-256 değerini kaydeder. Her karar bloğunda `llm_raw.prompt` ve `llm_raw.generated.token_ids` model girdisini ve üretilen token kimliklerini verir. Ardından `validated` güvenlik kararını, `command_started` komut başlangıcını, `applied.action` ise uygulanan eylemi gösterir. `mission_id` ve olay sırası bu kayıtları eşler. Bu iki kaydın 70 kararında alanlar mevcut. Token üretimi LLM logitlerini kullanır ve izinli eylem dizileriyle sınırlandırılır.

## Temiz klonda tarihsel test girdileri

| Test veya denetim | Önceden Git'te eksik olan girdi | Bu inceleme teslimi |
|---|---|---|
| [Phase 3 gerçek model](../tests/test_phase3_real_model.py) ve [Phase 4 checkpoint koruması](../tests/test_phase4_real_model.py) | [V2 seed 44 best.pt](../models/tinystories/runs/20261210T122218_full_seed44/best.pt) ve [orijinal dosya denetimi](../results/phase3/checkpoint-inspection.json) | Eklendi. V2 SHA-256 `c9f9954388e0b616510892e2f2f3b4813ef3efde0ce0d4f9ffe40ece51efd926`. V3, V4 ve V5 checkpoint'leri önceki commit'te mevcuttu. |
| [Phase 3 veri sözleşmesi](../tests/test_phase3.py) | [Phase 3 V2 manifest ve üç JSONL ayrımı](../data/phase3/v2/) | Eklendi. |
| [Phase 4 topoloji ayrımı](../tests/test_phase4_real_model.py) | [Phase 3 V1](../data/phase3/v1/manifest.json), [Phase 4 V3](../data/phase4/v3/manifest.json) ve [Phase 4 V4](../data/phase4/v4/manifest.json) manifestleri | Eklendi. Bu testler V1, V3 ve V4 ham satırlarını okumaz. Bu sürümlerin tam tarihsel eğitim arşivleri Git dışında. |
| [Panel geçmişi ve ham dışa aktarım](../tests/test_dashboard.py) | `results/phase3/flights/*/summary.json` altındaki 34 tarihsel kayıt ve dışa aktarımların ham verileri | Bu inceleme kapsamı dışında. Temiz klonda tarihsel panel testleri için ayrıca gerekir. |

Kontroller mevcut dosyaların SHA-256 değerleri, metadata ve olay dizileri üzerinde yapıldı. Yeni eğitim, uçuş veya test paketi çalıştırılmadı.

## Easy V2 temiz klon zaman karşılaştırması

Karşılaştırılan kayıtlar, 277,66 saniyede tamamlanan `20261213T081733479353_navigate` uçuşu ve temiz GitHub klonundan 314,80 saniyede güvenli inişle biten `20261214T100452512659_navigate` uçuşudur. İki uçuşta 21 prompt, model etiketi, token dizisi ve başlatılan komut aynıydı. İlk 20 hareketin tamamı iki uçuşta da uygulandı. Son ileri hareket temiz klonda zaman sınırına takıldı.

| Ölçüm | Başarılı Easy V2 | Önceki temiz klon |
|---|---:|---:|
| İlk komutun başlangıcı | 45,14 sn | 52,57 sn |
| İlk 20 hareketin toplam icra süresi | 193,55 sn | 229,86 sn |
| Aynı hareketlerin toplam simülasyon süresi | 130,56 sim sn | 129,41 sim sn |
| İlk komuttan 20. hareketin sonuna, Gazebo saati / duvar saati | 0,675× | 0,563× |
| 21. komutun başlangıcı | 245,88 sn | 289,66 sn |
| Hedef veya zaman aşımı | Hedef 259,06 sn | Zaman aşımı 290,07 sn |
| İniş başlayışından disarm doğrulamasına | 18,13 sn | 23,49 sn |

Klon uçuşu ilk komuta 7,43 saniye geç başladı. İlk 20 hareket yaklaşık aynı Gazebo süresini gerektirdi, fakat duvar saatiyle 36,30 saniye daha uzun sürdü. Ortalama inference 8,94 ms'den 10,18 ms'ye çıktı. Gözlenen gecikmenin ana kısmı, Gazebo simülasyon saatinin daha yavaş ilerlemesiyle biriken hareket süresiydi. Gazebo'nun bu koşuda neden daha yavaş çalıştığı ölçülmedi. Son komutun hemen önceki aynı tür harekete yakın sürmesi halinde yaklaşık 305. saniyede tamamlanması beklenirdi. Easy V2 başlatıcısındaki 325 saniyelik kesim ve 35 saniyelik iniş rezervi bu ölçümlere dayanır.

Aşağıdaki süreler her komut için `command_started` ve `applied` olaylarından alınmıştır. Son satırda temiz klon için uygulama kaydı yoktur.

| Karar | V5 etiketi | Başarılı başlangıç / süre (sn) | Temiz klon başlangıç / süre (sn) |
|---:|---|---:|---:|
| 1 | F | 45,14 / 14,39 | 52,57 / 15,05 |
| 2 | L | 59,89 / 3,58 | 67,98 / 3,75 |
| 3 | F | 63,84 / 12,76 | 72,09 / 15,52 |
| 4 | F | 76,96 / 12,07 | 87,97 / 14,90 |
| 5 | R | 89,39 / 3,11 | 103,24 / 3,70 |
| 6 | F | 92,85 / 12,76 | 107,30 / 15,62 |
| 7 | F | 105,97 / 12,22 | 123,28 / 14,73 |
| 8 | L | 118,55 / 3,12 | 138,38 / 3,70 |
| 9 | F | 122,03 / 12,70 | 142,44 / 15,57 |
| 10 | B | 135,09 / 5,64 | 158,37 / 6,80 |
| 11 | F | 141,09 / 12,86 | 165,53 / 15,38 |
| 12 | F | 154,31 / 12,81 | 181,28 / 15,39 |
| 13 | F | 167,48 / 12,76 | 197,02 / 15,25 |
| 14 | B | 180,60 / 5,54 | 212,64 / 6,52 |
| 15 | F | 186,50 / 12,82 | 219,53 / 15,35 |
| 16 | R | 199,68 / 3,18 | 235,24 / 3,69 |
| 17 | F | 203,21 / 12,40 | 239,29 / 14,64 |
| 18 | L | 215,97 / 3,18 | 254,29 / 3,70 |
| 19 | F | 219,50 / 12,89 | 258,36 / 15,32 |
| 20 | F | 232,76 / 12,76 | 274,03 / 15,26 |
| 21 | F | 245,88 / 12,88 | 289,66 / kesildi |
