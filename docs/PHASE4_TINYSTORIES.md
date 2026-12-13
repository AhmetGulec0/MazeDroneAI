# Phase 4 — TinyStories genelleme tanısı

Mimari 260.032 parametreli orijinal llama2.c Transformer'dır: dim64, 5 katman, 8 head, 4 KV head, vocab/context512, bağlı embedding/output ağırlığı. SentencePiece modeli ve orijinal ağırlık dosyaları korunur. Çıktı, LM token logits üzerinden autoregressive F/L/R/B/H + EOS üretimidir. Yeni classifier head veya model yerine çalışan gizli karar algoritması yoktur.

## Doğrulanan tanı

| Olasılık | Kanıt / sonuç |
|---|---|
| Ağırlık yükleme / tokenizer | Gerçek PyTorch strict yükleme, SHA256, 260032 parametre ve 512 vocabulary testleri geçer. |
| Eylem sırası | Train ve runtime maskesi kanonik FLRBH sırasındadır; yalnızca model logits'i seçenekler arasında seçim yapar. |
| Serileştirme farkı | V3 veri üretimi gerçek TopologicalMemory ve features fonksiyonunu kullanır. Ham inference prompt'ları kalıcı JSONL'dedir. |
| Hafıza / kavşak eşleştirme | Başarısız uçuşta aynı yaklaşık NED [8,8] kavşağında L/R tekrarları görülür; hareket yerine dönüş seçen modeldir. Tam SDF geometri modele aktarılmaz. |
| Yalnızca geçmiş/loop alanı | V4, c/h/s/d alanlarını model girdisinden çıkardı; V3 başarısız Medium kaydında model-teacher uyumu yine 32/54 kaldı. Geçmiş alanlarını kaldırmak tek başına çözüm değildir. |
| Geri izleme ve doygun edge mark'ları | `e1101 v1102 pB` ve `e1110 v1210 pL` türü genel gözlenen hafıza durumlarında, açık ve bir kez geçilmiş ön çıkışa ilerlemek yerine L/R döngüsü üretildi. Bunlar test dünyasına özel kural haline getirilmedi. |
| Topoloji çeşitliliği | V3 boyut/döngü yoğunluğunu genişletti. V4 501 eğitim ve 101+101 ayrı holdout topolojisi kullandı; yüksek satır doğruluğu nadir kritik mark birleşimlerini güvenceye almadı. |
| UNKNOWN | Rear/FOV dışı ve geçersiz veri açık sayılmaz. V4/V5 girdisinde gözlenen çıkışlar ve fiziksel izinli eylemler korunur. Güncel LiDAR sertifikası olmayan forward maskelenir. |

## Sürümler ayrı tutulur

- **V2:** Phase3'ün korunmuş `c9f995...` checkpoint'i. Eski veri sürümünde %99,53 test; aynı 10 sentetik kapalı döngü görevinde 9/10. Kaynak/kontrol sürümleri farklı gerçek uçuşlar ayrıca kayıtlıdır.
- **V3:** 400 adım seed45, eski V2 ağırlığından. V3 test %99,20 ve eski Medium replay 57/57; aynı 10 kapalı döngüde 8/10. Gerçek Medium `20261210T213744776181_navigate`: 54 model kararı, 115,34 m kayıtlı yol, minimum 1,57 m, sıfır temas, döngü sınırıyla başarısızlık ve doğrulanmış iniş. Bu bir hedef başarısı değildir.
- **V4:** 600 adım seed46, sadece e/v/p/a alanları. 20.000/4.000/4.000 örnek, 501/101/101 topoloji. Validation %99,55, test %99,50. Yeni 20 kapalı döngüde 16/20; bu 20 grafikte explicit klasik referans 20/20, orijinal TinyStories 3/20. Bu sonuçlar V3'ün eski 10 grafiğiyle birleştirilmez.
- **V5:** Aynı minimal protokol; V4'ün yalnızca eğitim topolojileri ve 4.325 genel geçerli gözlenen çıkış/mark/ebeveyn/izin birleşimiyle ek curriculum. Yeni 4.000+4.000 holdout örneği önceki topolojilerden ayrıdır. 400 adım seed47, 32 curriculum + 32 topoloji örneği; küçük cosine LR. Gerçek uçuş satırı, koordinat, hedef veya dünya geometrisi eğitim örneği değildir. Ölçümler ve seçili ağırlık `results/phase4/training` ve `config/phase4` altındadır; nihai gerçek uçuş sonucu Phase4 raporunda verilir.

V5 curriculum'u, nadir yerel hafıza durumlarının örnekleme olasılığını düzeltir. Eğitmenin görebildiği giriş yalnızca aynı dört gözlenebilir alanıdır; öğretmen/klasik kod runtime TinyStories sağlayıcısında çağrılmaz. Bütün eylemler yine gerçek LM token üretiminden geçer. Curriculum doğruluğu bağımsız test başarısı olarak etiketlenmez.

V5 ölçümleri: 24.325 eğitim, 4.000 validation ve 4.000 test örneği; validation %99,925, test %99,825, macro F1 0,998250. Aynı V5 test grubunda önceki uyumlu V4 checkpoint'i %99,425 verdi. Eğitim 108,29 saniye, peak RSS 454,0 MiB; validation ile seçilen adım 350'dir. Yeni ve önceki sentetik gruplardan ayrı seed200000 grubunda V5 20/20, orijinal TinyStories 1/20, açık klasik referans 20/20 tamamladı. Aktif SHA256 `16e1e45c4e554b20dc2637508f60795aafda4af78155341580069a5a1298de77`. Eski başarısız V3 Medium girdilerindeki sonradan yapılan replay 43/54'tür; bu ne eğitim verisi ne de gerçek hedef başarısıdır.

V3/V4 manifest ve ağırlıkları korunmuştur. V2'nin ana manifesti değiştirilmez. Phase4 aktif manifesti validation ile seçilir; test sonuçları checkpoint seçimine girmez. Protokolü değişen modellerin doğrulukları kendi veri/protokol sürümleriyle raporlanır. Yeni kapalı döngü topolojileri ve gerçek Medium ayrıca değerlendirilir; replay, sentetik ve Gazebo ölçümleri birbirinin yerine geçmez.

## Final gerçek uçuş kanıtı

V5 Medium `20261210T224945993250_navigate` hedefe ulaştı: 39 inference ve 39 uygulanan komut, 817,33 s, 128,93 m, minimum 1,645 m, sıfır temas. MAVSDK ve tamamlanmış native ULog disarm/landed sonucunda uyumludur. Bu tek gerçek Medium tekrarının sonucu, eski V3 başarısızlığıyla veya sentetik 20 grafikle tek bir başarı oranında birleştirilmez. Final Easy bağımsız tekrarları [Phase4 raporunda](PHASE4_REPORT.md) kendi sabit kaynak/900 s bütçe grubundadır. V5 sabitlendi; final tamamlama sırasında yeni eğitim yapılmadı.
