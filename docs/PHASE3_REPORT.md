# Phase 3 raporu

Üst tablo güncel onboard-reference-hold-v2 kalkış kontrolü, navigasyon arayüzü ve checkpoint gruplarını özetler. Önceki heading-only kontrol sonuçları bu yeni kontrolün deneylerine eklenmez. Tam kaynak SHA256 grupları ve bütün eski başarısızlıklar aşağıda ayrı verilir.

| İstenen başlık | Doğrulanan sonuç |
|---|---|
| 1. Easy regresyon | Legacy Phase 2 COMPLETED; 140.559 s, 8 gerçek Gemma kararı, 0 temas, iniş doğrulandı |
| 2. Medium başarı | Güncel arayüz grupları: Gemma v6 1/1; TinyStories NOT MEASURED; classical v2 NOT MEASURED |
| 3. Hard başarı | Güncel arayüz grupları: Gemma v6 NOT MEASURED; TinyStories NOT MEASURED; classical v2 NOT MEASURED |
| 4. Navigasyon hafızası | Gözlenen düğüm/kenar/yön/ziyaret/ebeveyn/sonuç; 1 m ve 18 derece tolerans |
| 5. Döngü / çıkmaz | Yapılandırılmış sinyaller, geçmiş sonuçlar, tekrar sınırında güvenli iniş; gizli rota yok |
| 6. TinyStories parametre | 260032 benzersiz öğrenilebilir parametre |
| 7. Orijinal checkpoint | HF LFS SHA256 eşleşti; orijinal dosyalar korunuyor; strict gerçek PyTorch yükleme |
| 8. Veri | v2 15000/3000/3000; 149/32/32 ayrık topoloji, final dünyalar ve v1 dışlandı |
| 9. Fine-tuning | Gerçek autoregressive LM; tüm parametreler, 3 seed, AdamW, early stopping |
| 10. Önce / sonra test | %55.5333 → %99.5333 |
| 11. Test / macro F1 | 0.995333 / 0.995332; sentetik, uçuş değil |
| 12. Eğitim süresi | seed 42: 116.64 s; seed 43: 118.97 s; seed 44: 142.63 s |
| 13. Drone entegrasyonu | Gerçek checkpoint/tokenizer/CPU worker → ortak MAVSDK kontrolü ve güvenlik |
| 14. TinyStories uçuş | Son kontrol: Easy 1/1, Medium NOT MEASURED, Hard NOT MEASURED. Önceki heading-only: 3/3 / 0/3 / 0/3 (Easy/Medium/Hard) |
| 15. Gemma uçuş | v6 arayüz grubu: Easy 2/3, Medium 1/1, Hard NOT MEASURED; v4/v5 önceki tabloda ayrı |
| 16. Classical karşılaştırma | Açık ayrı mod v2, önceki heading-only kontrol: Easy 3/3, Medium 3/3, Hard 0/1; son kalkış kontrolünde yeniden uçurulmadı |
| 17. Model boyutları | TinyStories orijinal pt 1061090 B, seçili 1056055 B; Gemma yerel GGUF metadata resources-windows.json |
| 18. Karar gecikmeleri | Ham model bazında ortalama/p95 COMPARATIVE_EXPERIMENTS tablosunda; classical ayrı |
| 19. Temas / güvenlik | Phase 3 toplam temas 3, eylem vetosu 0; minimumlar görev bazında |
| 20. RAM / VRAM | CPU eğitim peak RSS ve Ollama VRAM gerçek ölçüm; model-only RAM/GPU Tiny inference NOT MEASURED |
| 21. Testler | Windows: 86 geçti, 0 hata, 2 atlandı; Ubuntu: 89 geçti, 0 hata, 1 atlandı; ayrı gerçek model: 3 geçti, 0 hata, 0 atlandı |
| 22. Dosyalar | 6 Türkçe belge, modüler hafıza/provider/eğitim, veri/checkpoint manifestleri, JSONL/CSV ve grafikler |
| 23. Windows demo | start_demo.ps1 -Maze easy/medium/hard -Mode navigate -Model gemma/tinystories/classical; varsayılan legacy korunur |
| 24. Kalan engeller | Kalkış/estimatör kararsızlığı ve LLM öncesi temas; Hard 30 m LiDAR / yaklaşık 33,8 m koridor UNKNOWN engeli; TinyStories Medium genellemesi |
| 25. Phase 4 | PARTIAL; karar gerçek Gemma Medium/Hard üçer başarılı uçuş ölçütüne dayanır. TinyStories başarısı ayrı raporlanır. |

Bütün gerçek denemeler, başarısızlıklar ve model karşılaştırmaları [COMPARATIVE_EXPERIMENTS](COMPARATIVE_EXPERIMENTS.md) belgesindedir. Veri ve checkpoint SHA256 değerleri yerel manifestlerle doğrulanır. Dashboard geliştirilmedi; gerçek donanıma bağlanılmadı; uzak Git deposuna gönderim yapılmadı.

## Phase 2 koruması ve kapsam

Git geçmişi silinmedi; başlangıç deposunda commit yoktu ve dosyalar untracked durumdaydı. Mevcut Phase 2 kaynak/sonuçlarının doğrulanan arşivi `backups/phase2-source-results-20261210T120206.zip` içindedir. Kilitli canlı loglar arşiv dışında, yerinde korunur. İlk eksik ZIP de silinmedi. Orijinal `results/phase2/` ve raporların üstüne yazılmadı. Yeni legacy Easy regresyon kaydı aynı dizine yeni görev kimliğiyle eklendi. Easy/Medium/Hard dünyaları başarı için değiştirilmedi. Eğitim ayrı CPU ortamındadır; uçuş/PX4 bağımlılıkları ve Windows/WSL bellek ayarları değiştirilmedi.

## Teknik sınırlamalar ve yorum

Üçer deneme küçük örneklemdir; belirsizlik ve sürüm farkları karşılaştırma belgesinde açıklanır. Sentetik doğruluk, kapalı döngü uçuş ve fiziksel güvenlik farklı ölçütlerdir. İlk TinyStories biçim hatası ve eski öğretmenin kapalı döngü hatası saklandı. Test dünyasına özel rota, teleport, dünya üzerinden uçuş veya çalışma anında öğretmen seçimi yoktur. Görselleştirme betiğinin dünya geometrisini okuması yalnızca uçuş sonrası çizim içindir.

Hard hedefi mevcut 30 m menzil ve katı UNKNOWN güvenlik kuralıyla yapılan hücre merkezi erişilebilirlik analizinde erişilemiyor; gerçek gözlem kayıtları da iki kritik yönde UNKNOWN gösteriyor. Güvenlik veya dünya değiştirilmedi. TinyStories Medium üç başarısız gerçek deneme olarak korunur. Bu engeller nedeniyle Phase 3 deney ve entegrasyon çalışması tamamlanabilir, bütün labirentlerde otonom başarı kabulü sağlanmış sayılmaz.

## Sabitlenmiş sürüm ve geliştirme kayıtları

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

Tam prompt sürümü, başlangıç hold kontrolü, checkpoint hash ve kaynak SHA256 değerleri ayrı tutulur. Kaynak hash kaydı olmayan eski deneyler final kaynak grubuna eklenmez. Başlatma reddi gerçek uçuş gibi sayılmaz. Bütün başarısız gerçek uçuşlar ait oldukları grubun başarı oranına dahildir.

## Belgeler

[Navigasyon hafızası](NAVIGATION_MEMORY.md), [eğitim](TINYSTORIES_TRAINING.md), [veri kartı](DATASET_CARD.md), [model kartı](MODEL_CARD.md), [demo](DEMO_GUIDE.md).
