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
