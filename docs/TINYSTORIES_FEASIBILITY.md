# TinyStories 260K teknik fizibilitesi

10 Aralık 2026 incelemesi. Sonuç: dar, sembolik bir gözlem-eylem görevi için araştırılabilir; mevcut hikâye modeli navigasyon yeteneği kanıtı değildir. Ana model Gemma 3 4B olarak korunur. Bu aşamada model indirme, fine-tuning veya kapsamlı eğitim başlatılmadı.

## Checkpoint ve tokenizer

[Karpathy tinyllamas/stories260K](https://huggingface.co/karpathy/tinyllamas/tree/main/stories260K) altında `stories260K.pt`, `stories260K.bin`, `tok512.model` ve `tok512.bin` var. `.pt` eğitim durumunu incelemek, `.bin` llama2.c çıkarımı içindir; Ollama'ya doğrudan yüklenebilir HF Transformers checkpoint'i varsayılmamalı. Model kartı MIT lisansı bildiriyor. Model, tokenizer kodu, eğitim verisi ve MCU bağımlılıklarının lisansları ayrı kaydedilmeli; upstream tokenizer.py Llama 2 lisans bildirimi içeriyor. [Model kartı](https://huggingface.co/karpathy/tinyllamas), [tokenizer kaynağı](https://github.com/karpathy/llama2.c/blob/master/tokenizer.py).

512 sözcüklü SentencePiece tokenizer küçük İngilizce gözlem biçimine uygundur; Türkçe serbest metin veya JSON için güvenilirlik varsayılamaz. Sabit eylem dizelerinin token ayrışması, BOS/EOS ve boşluk normalizasyonu eğitimden önce test edilmeli. Her checkpoint tokenizer dosyasıyla birlikte commit ve SHA256 ile sabitlenmeli.

## Araçlar ve uygulanabilirlik

[llama2.c](https://github.com/karpathy/llama2.c) PyTorch eğitim/export ve C inference araçları sağlar. 260K gibi küçük bir modelde LoRA altyapısı eklemek yerine tam parametre fine-tuning araştırılabilir. Bu proje ortamına PyTorch/Transformers eklenmedi. Gerekli olursa ayrı eğitim venv'i kullanılmalı; simülasyon paketleri değiştirilmemeli.

Öğretim üyesinin [Medium yazısı](https://schuh.medium.com/language-model-inference-under-extreme-constraints-tinystories-260k-on-cortex-m7-7defa807670b) ve [EmbedLlama deposu](https://github.com/schuhandreas/embedllama-stm32h7a3), STM32H7A3 için 512 bağlam/vocabulary ve yaklaşık 1,06 MB FP32 ağırlıkla çıkarım bildiriyor. 512 bağlamda KV cache yaklaşık 640 KiB; bağlamı azaltmak RAM gereksinimini düşürür. Bildirilen MCU hızları üçüncü taraf ölçümleridir; MazeDroneAI üzerinde ölçülmedi. Firmware/üçüncü taraf lisansları ayrıca incelenmelidir.

## Veri ve görev biçimi

`src/llm/tiny_stories.py` provider sınırını ve encoder'ı tanımlar. TinyStoriesProvider bilerek etkin değildir; çağrılırsa NotImplementedError verir.

```text
FRONT=BLOCKED LEFT=OPEN RIGHT=BLOCKED BACK=UNKNOWN
ACTION=LEFT
```

Kısa süreli hafıza için devamında `RECENT=FORWARD VISITS_F=2 VISITS_L=0 VISITS_R=1` eklenebilir. Belirsiz/geçersiz sensör asla OPEN yapılmamalı. Modelin çıktı sözlüğü FORWARD, LEFT, RIGHT, AROUND, HOVER ile sınırlandırılabilir. Provider bunu ortak NavigationDecision sözleşmesine çevirir; aynı deterministik güvenlik veto katmanı korunur.

Eğitim verisi gerçek Gemma karar/uygulama günlüklerinden ve açıkça ayrı etiketlenen kontrollü offline öğretmen senaryolarından üretilebilir. Bir güvenlik onayı doğru rota kanıtı değildir; öğretmen etiketleri sonuç/çıkmaz döngü analiziyle gözden geçirilmeli. Red kararları, UNKNOWN sektörler, eski veri ve bağlantı hataları negatif örnek olarak ayrı tutulmalı. Mock veri gerçek uçuş kanıtı sayılmaz.

## Bölme ve değerlendirme planı

En az 100 farklı labirent seed'i ile aile, boyut ve topoloji çeşitlendirilmeli. Bütün görev ve geçişler aynı maze seed bölmesinde tutulmalı; satır bazlı rastgele bölme komşu gözlemlerden veri sızıntısı üretir. Öneri: seed gruplarıyla %70 eğitim, %15 doğrulama, %15 kapalı test. Aynalanmış/döndürülmüş aynı labirentler de aynı grupta tutulmalı. Hiperparametreler doğrulamada seçilip test bir kez açılmalı.

Önce offline action doğruluğu, geçerli çıktı oranı ve güvensiz öneri oranı; sonra görülmemiş Gazebo labirentlerinde görev başarı oranı, süre, mesafe, döngü sayısı, çarpışma, güvenlik ihlali ve gecikme karşılaştırılmalı. Gemma 4B aynı gözlem ve güvenlik koşullarında temel model olmalı. Mikrodenetleyiciye aktarım ancak kapalı test başarısı sonrası; uçuş kontrolü yine PX4'te kalır. Bu aşamada fiziksel donanıma bağlantı yoktur.

## Paylaşılan diğer kaynaklar

[Webots yarışması](https://webots.cloud/competition) alternatif simülasyon/benchmark bağlamı sağlar; Gazebo yerine geçirilmedi. [BabyLM koleksiyonları](https://huggingface.co/BabyLM-community/collections) düşük veriyle dil modeli araştırmaları, [BabyBabelLM](https://huggingface.co/collections/BabyLM-community/babybabellm) ise çok dilli gelişimsel veri bağlamıdır; hazır drone navigasyon modelleri değildir. [stories260K araması](https://huggingface.co/models?search=stories260K) aday keşfi için kullanıldı; bu aşamada doğrulanan somut checkpoint Karpathy deposudur.
