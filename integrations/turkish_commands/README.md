# Türkçe görev komutları

TR-Dron-Ek kaynağı **Savas Takan**, Model-v4 Ek2 seed 0, commit `e89970da2e42e74871c04e7f5a0be7fea82b3904`. [Sabit kaynak sürümü](https://github.com/savastakan/tr-dron-ek/tree/e89970da2e42e74871c04e7f5a0be7fea82b3904)

`vendor/tr-dron-ek/` C99 çalışma zamanını, 1.017.844 baytlık `v4_ek2_t0.tdk` modelini, Kural-v3 bağımlılıklarını ve MIT lisansını içerir. Ağırlık SHA-256 değeri `2ccde1ca8beb793f663287f42249f77a11c5c2a9e496f64a181a883a954ba4a2`. Yüzey ve sonek özellikleri upstream kodundan ayrılmıştır. WSL'de mevcut GCC yalnızca küçük C99 paylaşılabilir kitaplığı derler.

Panelde yazın veya Realtek mikrofonuyla dinleyin. Sesli metin Windows'taki BinaryLED-AI Vosk ortamından çevrimdışı gelir. Metin çözümlendikten sonra önerilen eylem gösterilir ve açık kullanıcı onayı istenir.

- **Kalkış yap**, **Havada bekle**, **Göreve devam et** ve **İniş yap**, Melez-v3'ün Kural-v3 önceliği ve güvenlik kilidi ile işlenir. Model yedek kararı yalnızca izinli tek eylemle eşleşirse kabul edilir. Modelden uçuş parametresi aktarılmaz.
- **Labirenti çöz** ve **Görevi durdur**, mevcut MazeDrone görev katmanının komutlarıdır. Çözme, TinyStories V5 rotalama görevini başlatır veya operatör beklemesinden çıkarır. Durdurma kontrollü iniş ister.
- Kalkış mevcut preflight ve hover denetimlerinden sonra operatör komutunu bekler. Havada bekleme, mevcut güvenli manevra sonundaki ilk karar sınırında uygulanır. Telemetri, LiDAR ve görev zaman aşımı denetimleri beklemede de geçerlidir.
- Onay kısa ömürlü ve tek kullanımlıktır. İzinli tam ifadeler dışındaki sözler eylem oluşturmaz. **İniş yapma** ve **İnme** buna dahildir.

Bu entegrasyonun kabul kapsamı komut çözümleme ve panel önizlemesidir. ArduPilot görev davranışı yeni bir uçuşla doğrulanmadı.
