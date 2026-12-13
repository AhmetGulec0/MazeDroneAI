# Gerçek LLM entegrasyonu

`src/llm/navigation.py` içindeki LLMProvider, OllamaProvider, NavigationObservation, NavigationDecision, PromptBuilder ve DecisionValidator ortak sınırı oluşturur. Aktif sağlayıcı Ollama, aktif model sabit digest ile gemma3:4b'dir. Yeni ücretli servis yoktur. [Ollama JSON Schema](https://docs.ollama.com/capabilities/structured-outputs) formatı kullanılır.

Gözlem: gerçek ön/sol/sağ sektörleri, UNKNOWN arka sektör, gerçek NED konum/yaw, izinli eylemler, son hareketler, yakındaki ziyaret sayıları. Arka sektör 270° sensörde ölçülmediğinden null'dır. Sonsuz/NaN menzil OPEN kabul edilmez. Yerinde dönüş, arka alanı yeni gerçek taramayla gözleme olanağı verir.

Son v4 prompt, sayısal gözlem nesnesini doğrudan uzun JSON olarak modele göndermek yerine gerçek mesafeleri OPEN/BLOCKED/UNKNOWN sektör etiketlerine sıkıştırır ve ileri/sol/sağ aday ziyaret sayılarını ekler. Tam sayısal gözlem, prompt sürümü ve modele gönderilen tam metin son görev günlüklerinde korunur. Bu dönüşüm sensör kodlamasıdır; eylem seçmez. Önceki v1-v3 sayısal prompt deneyleri başarısızlıklarıyla raporda ayrı tutulur.

Tam harita, hücre listesi, duvar koordinatları ve çözüm rotası provider'a verilmez. Prompt açık koridoru sensör mesafesinden yorumlamasını, ziyaretleri kullanarak keşfetmesini ister. Rota kararını Gemma verir; deterministik katman yalnızca izin/veto üretir. Her LLM ham yanıtı, gecikmesi, doğrulanmış karar ve gerçek telemetriyle tamamlanan uygulama ayrı event'tir.

Navigasyon eylemleri MOVE_FORWARD, TURN_LEFT, TURN_RIGHT, TURN_AROUND, HOVER'dır. Phase 1 sözleşmesindeki LAND uçuş görev yöneticisinin sorumluluğuna bırakılmıştır; navigasyon doğrulayıcısı LAND'i reddeder. Fazladan/yinelenen JSON anahtarı ve geçersiz eylem reddedilir. LLM yoksa hata kaydedilir, hareket başlatılmaz, güvenli bekleme ve iniş denenir.

Windows Ollama 127.0.0.1:11434 üzerinde kalır. WSL köprüsü 127.0.0.1:11435 üzerinden Windows interop/stdin/stdout kullanır. Doğrudan NAT bağlantısı diye sunulmaz. 20 saniyelik çağrı sınırı vardır; kontrol coroutine'i bu sırada bağımsızdır. İlk model yüklemesi gecikmeli olabilir; demo öncesi Phase 1 `check_llm.py` ile ısıtılabilir.

TinyStoriesProvider etkin değildir. Teknik plan [TINYSTORIES_FEASIBILITY](TINYSTORIES_FEASIBILITY.md) içindedir; eğitim başarısı iddiası yoktur.
