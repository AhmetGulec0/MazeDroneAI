# Kaynak ve lisans bildirimleri
Bu paket Ahmet Güleç'in Ankara Üniversitesi Yapay Zekâ ve Veri Mühendisliği akademik teslimi için hazırlanmıştır.
Özgün proje koduna bu paketle yeni bir açık kaynak lisansı atanmaz.
vendor/llama2c kodu Andrej Karpathy'nin MIT lisanslı llama2.c çalışmasından gelir. Özgün LICENSE ve README korunur.
TinyStories 260K ağırlıkları, tokenizer ve bunlardan türetilen V5 checkpoint kendi üst kaynak koşullarına tabidir. Kodun MIT lisansı otomatik olarak tüm model ağırlıklarına uygulanmaz. Orijinal model readme ve mevcut model kartları korunmuştur.
Gemma 3 ağırlıkları bu ZIP içinde yeniden dağıtılmaz. Mevcut yerel Ollama önbelleğinde tutulur ve Gemma kullanım koşullarına tabidir.
PX4, Gazebo, MAVSDK, PyTorch, SentencePiece, FastAPI, React ve diğer bağımlılıkların kurulu kopyaları bu pakette değildir. İlgili üst proje lisansları geçerlidir. Bağımlılık sürümleri config/requirements-*.lock ve package-lock.json içindedir.
Kaynaklar: https://github.com/karpathy/llama2.c ; https://huggingface.co/karpathy/tinyllamas ; https://arxiv.org/abs/2305.07759 ; https://docs.px4.io/ ; https://gazebosim.org/docs/harmonic/ ; https://mavsdk.mavlink.io/ ; https://ai.google.dev/gemma/docs/gemma-3
