# Fine-tuned TinyStories 260K model kartı

Amaç: gerçek yerel sensör ve gözlenen topolojik hafızadan tek yüksek seviyeli drone hareketi üretmek. Fiziksel drone üzerinde kullanılmadı. Ana proje modunda gerçek autoregressive LLM'dir; classical mod ayrı akademik karşılaştırmadır.

| Mimari / biçim | Doğrulanan değer |
|---|---|
| Benzersiz öğrenilebilir parametre | 260.032; embedding/output ağırlığı paylaşımlı |
| Boyut / katman | 64 / 5 |
| Attention / KV heads | 8 / 4, grouped query |
| Feedforward hidden boyutu | 172 |
| Vocab / context | 512 / 512; tokenizer değişmedi |
| Checkpoint | PyTorch `model` + `model_args`; strict state loading |
| Orijinal .pt / .bin | 1.061.090 / 1.056.540 bayt |
| Eğitilmiş .pt | 1.056.055 bayt |
| Çalışma ortamı | CPU PyTorch 2.7.1+cpu, ayrı Linux worker |

`.bin` başlığı `[64,172,5,8,4,512,512]` şeklindedir. Binary içindeki ek RoPE sabitleri öğrenilebilir parametre değildir. Orijinal .pt SHA256: `eec953f9d0f139e894ef8996302680e64b24813c7a98425424f5c85f7cf4abb1`. Tokenizer SHA256: `dfff07d929db979913f166ec94a6f5ecad4c70cfed8eb5c9cbe7e464455e46f5`. Bütün dosyalar ve HF LFS eşleşmeleri `results/phase3/checkpoint-inspection.json`, tekrar indirme sabitleri `config/tinystories_sources.json` ve `config/tinystories_checksums.json` içindedir.

Seçilen v2 seed44 checkpoint SHA256: `c9f9954388e0b616510892e2f2f3b4813ef3efde0ce0d4f9ffe40ece51efd926`. Yol `models/tinystories/runs/20261210T122218_full_seed44/best.pt`. Doğrulama %99,9; görülmemiş topolojilerde test %99,5333, macro F1 0,995332. Serbest decoding testinde aynı doğruluk ve %0 geçersiz çıktı; orijinal modelde serbest geçersiz çıktı %100'dür. Bu ölçüm beş sınıflı sentetik görev protokolüne aittir; genel dil becerisi veya uçuş başarı oranı değildir.

Sağlayıcı `src/llm/trained_provider.py`, public uyumluluk export'u `src/llm/tiny_stories.py` içindedir. Açılışta dosya ve hash kontrol edilir; eksik/uyumsuz checkpoint arm öncesi hata verir. Worker gerçek tokenizer ve ağırlıkları yükler. Ham üretilen etiket, token ID'leri, süre, dosya yolu ve hash loglanır. Geçersiz yanıt HOVER/hata yönetimine gider. Gemma'ya veya classical'a fallback yoktur.

Lisans ve kaynaklar: [karpathy/tinyllamas](https://huggingface.co/karpathy/tinyllamas/tree/main/stories260K) model deposu MIT metadatası ve [llama2.c MIT lisansı](https://github.com/karpathy/llama2.c/blob/master/LICENSE) kaynak alınmıştır; kopyası `vendor/llama2c/LICENSE` içindedir. Sabitlenen upstream commit'ler konfigürasyondadır. Upstream `tokenizer.py` kopyalanmadı; doğrudan SentencePiece arayüzü kullanıldı. [Orijinal model notu](https://github.com/karpathy/llama2.c/blob/master/doc/stories260K.md) mimariyi açıklar.

[Öğretmenin Medium kaynağı](https://schuh.medium.com/language-model-inference-under-extreme-constraints-tinystories-260k-on-cortex-m7-7defa807670b) Cortex-M7 üzerinde ağırlık/state bellek ayrımını gösteren farklı bir donanım çalışmasıdır; oradaki token/s değerleri bu PC'ye taşınmadı. [BabyLM koleksiyonları](https://huggingface.co/BabyLM-community/collections) veri kısıtlı dil modeli bağlamı sağlar; bu checkpoint ile aynı model ailesi varsayılmadı ve ek büyük model indirilmedi. [HF arama bağlantısı](https://huggingface.co/models?search=stories260K) keşif içindir; doğrudan sabitlenmiş karpathy checkpoint'i kullanıldı.

Sınırlamalar: sentetik etiket taklidi, dar protokol ve sınırlı bellek özeti. Nadir/alışılmadık hafıza durumlarında yanlış seçim mümkündür. GPU uyarlaması ve gömülü cihaz deployment'ı doğrulanmadı. Güvenlik vetosu ve gerçek uçuş değerlendirmesi zorunludur. Gerçek sonuçlar [karşılaştırma belgesinde](COMPARATIVE_EXPERIMENTS.md) başarısız denemelerle birlikte yer alır.

Gerçek checkpoint Easy'de görev tamamlayan PX4/LiDAR uçuşları üretti. Aynı eğitilmiş modelin Medium ve Hard'daki üçer önceki gerçek uçuşu başarısızdır; sentetik %99,53 doğruluk bu sonucu değiştirmez. Medium offline replay incelemesinde 57 gerçek gözlemin 54'ünde görünür öğretmenle aynı eylem seçilmesine rağmen kapalı döngü görev tamamlanmadı. Hard'da ek ortak kısıt, 30 m LiDAR sınırının iki kritik koridorda UNKNOWN üretmesidir. Uçuş sonuçları ve kaynak sürümleri ayrı tablolardadır. Gerekçesiz yeniden eğitim veya checkpoint değişimi yapılmadı. Bu Python sağlayıcısı CPU'ya sabitlenmiştir; GPU çalışma seçeneği uygulanmadı ve GPU inference NOT MEASURED'dır.
