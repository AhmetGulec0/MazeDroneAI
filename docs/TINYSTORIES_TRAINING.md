# TinyStories gerçek fine-tuning

Kayıt notu: ilk eğitim çalıştırıcısının yalnızca seed adı kullanan konsol logları v2 çalışmasında yenilendi; bu konsol dosyaları tarihsel kanıt olarak kullanılmaz. Her çalışmanın benzersiz run_id altındaki `metrics.json`, `history.csv`, veri sürümü ve `best.pt` dosyaları korunur. Güncel çalıştırıcı konsol dosyalarına da zaman damgası ekler. Raporlar kanonik run_id kayıtlarından üretilir; eksik eski stdout yeniden üretilmiş gibi sunulmaz.

Orijinal `stories260K.pt` güvenli `torch.load(weights_only=True)` ile yüklenir. `vendor/llama2c/model.py` içindeki orijinal Transformer mimarisi kullanılır; standart Hugging Face Transformers checkpoint'i varsayılmaz. 260.032 benzersiz parametrenin tamamı AdamW ile güncellenir. Yeni sınıflandırma başlığı veya eylem tablosu eklenmez.

Giriş orijinal SentencePiece BOS + kompakt gözlemdir. Hedef orijinal tokenizer ile kodlanan F/L/R/B/H ve EOS'tur. Loss yalnızca hedef eylem ve EOS tokenlarında hesaplanır; prompt tokenları −1 ile maskelenir. İleri üretim her adımda modelin logits değerlerinden gelir. Geçerli eylemlerin tokenizer token yolları bir prefix trie ile sınırlandırılır. Bu yapı yalnızca geçersiz tokenları eler; eylem seçimini öğretmen yapmaz. Serbest decoding sonuçları da ayrıca ölçülür.

| Ayar | Değer |
|---|---|
| Ortam | Ubuntu ayrı `training-venv`, Python 3.12 |
| Paketler | PyTorch 2.7.1+cpu, SentencePiece 0.2.1; `config/requirements-training.lock` |
| Donanım | CPU, 4 eğitim iş parçacığı; CUDA paketi kurulmadı |
| Batch / öğrenme oranı | 64 / 0,001 |
| Optimizer / weight decay | AdamW / 0,01 |
| Gradient clip | 1,0 |
| Tam eğitim sınırı | 1200 adım |
| Early stopping | 50 adımda bir 600 sabit doğrulama örneği; 8 ölçümde iyileşme yoksa dur |
| Tohumlar | 42, 43, 44 |
| Checkpoint seçimi | Tam 3000 doğrulama doğruluğu, sonra macro F1, sonra küçük seed |

Önce orijinal model ölçüldü ve v1 üzerinde 200 adımlık gerçek pilot çalıştırıldı. Pilot doğrulaması %97,67'ydi. Genel öğretmen hatası düzeltildikten sonra bağımsız v2 topolojilerinde üç tam eğitim orijinal ağırlıklardan yeniden başlatıldı. v1 pilotun test değerlendirmesi yapılmıştı; sonraki pilot kodu test açmaz. Checkpoint seçimi hiçbir sürümde test doğruluğunu kullanmaz. v2 eğitim öncesi karşılaştırması, değişmemiş orijinal ağırlıklarla aynı v2 testinde ayrıca ölçüldü.

`results/phase3/training/<run>/history.csv` training loss, validation loss, doğruluk, macro F1 ve geçen süreyi; `metrics.json` tam validation/test confusion matrix, geçersiz çıktı, süre ve süreç peak RSS ölçümlerini içerir. Süre eğitim ve son değerlendirmeyi kapsar. CPU eğitiminin VRAM tahsisi 0'dır. Peak RSS bütün PyTorch sürecine aittir, yalnızca parametre belleği değildir. GPU inference bu kurulumda NOT MEASURED.

Tekrar çalıştırma (mevcut sonuçları korumak için eğitim her seferinde yeni zaman damgalı klasör açar):

```bash
cd /mnt/c/ProjeX/MazeDroneAI
python3 scripts/fetch_tinystories.py
bash scripts/setup_training.sh
~/MazeDroneAI/training-venv/bin/python scripts/train_tinystories.py --stage baseline
~/MazeDroneAI/training-venv/bin/python scripts/train_tinystories.py --stage pilot --steps 200
bash scripts/train_phase3.sh
```

Veri yeniden üretimi mevcut v1 manifestini dışlama listesi olarak kullanır; veri dosyalarının mevcut sürümünün üstüne yazılmaması için önce yeni sürüm/dizin seçilmelidir. Seçili checkpoint yolu ve SHA256 `config/tinystories_active.json` içindedir; her gerçek görev kaydına da yazılır. Eğitim grafikleri ve seçilen test confusion matrix [karşılaştırma raporundan](COMPARATIVE_EXPERIMENTS.md) erişilir.
