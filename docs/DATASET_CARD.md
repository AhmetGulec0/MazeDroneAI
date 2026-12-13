# Navigasyon veri seti kartı

Üretici: `scripts/build_navigation_dataset.py`. Etiketleyici yalnızca satırda bulunan `s,e,v,p,d,c,h,a` özelliklerini alan `src/navigation/classical.py:teacher` fonksiyonudur. Hedef veya en kısa yol girdisi yoktur. Eğitim verisi SENTETİKTİR; gerçek drone telemetrisi değildir.

| Sürüm v2 | Örnek | Topoloji | F/L/R/B/H başına |
|---|---:|---:|---:|
| Eğitim | 15.000 | 149 | 3.000 |
| Doğrulama | 3.000 | 32 | 600 |
| Test | 3.000 | 32 | 600 |

Rastgele 3–8 boyutlu ızgara graflarında spanning tree ve ek döngüler üretilir. Sensör görünümü ve gözlenen hafıza üzerinde yerel yürüyüşlerden örnekler alınır. Satırların yaklaşık %16'sında sensör kaybı ve yalnızca HOVER seçeneği simüle edilir; sınıf kotası son örnek sayısını dengeler. Son dağılım ve dosya SHA256 değerleri `data/phase3/v2/manifest.json` içindedir.

Ayırma satır bazında yapılmaz. Kenar grafının öteleme, sekiz dönüş/yansıma varyantı tek kanonik SHA256 grubuna alınır. Bir topolojinin bütün örnekleri tek ayrımda kalır. Easy/Medium/Hard son değerlendirme topolojileri dışlanır. v2, v1'deki bütün topoloji kimliklerini de dışlar; seed başlangıcı 20000'dir. Testler grupların kesişmediğini ve her etiketin yalnızca görünür özelliklerle yeniden üretildiğini kontrol eder.

Protokol örneği: `s010? e0101 v0001 pB d0 c0 hF aLRBH =` → `L`. Sıra F,L,R,B'dir; `s` güncel sensör, `e` öğrenilmiş çıkış, `v` 0/1/2 ile sınırlandırılmış kenar geçişi, `p` gözlenmiş ebeveyn, `d` çıkmaz, `c` döngü, `h` son eylem, `a` fiziksel olarak izinli kümedir. Eylem kümesi her zaman F,L,R,B,H sırasıyla yazılır. Bu sabitleme ilk gerçek uçuşta görülen eğitim/çalışma biçim farkını giderdi.

v1 veri, checkpoint ve eğitim sonuçları korunur. İlk öğretmenin tükenmiş ebeveyn kenarını gereksiz tekrar seçebildiği, ayrı kapalı döngü QA emülasyonunda bulundu. Genel Trémaux kuralı, iki kez kullanılan ebeveynden önce bir kez kullanılan kenarı kapatacak şekilde düzeltildi. v2 sıfırdan orijinal checkpoint ile eğitildi. Bu değişiklik final dünya geometrisine özel bir kural değildir; değerlendirme ortamında hata ayıklama yapılmış olduğu açıkça belirtilmelidir. Final dünyalar eğitim örneği kaynağı değildir.

Sınırlamalar: rastgele grafların fiziksel LiDAR gürültüsü, menzil dışı koridorlar, kısmi hareket ve odometri sürüklenmesini temsil etmesi sınırlıdır. Yüksek satır doğruluğu kapalı döngü uçuş başarısını garanti etmez. Ayrı altı elle yazılmış zor gözlemde seçilen v2 model 4/6 üretim eşleşmesi gösterdi; bu küme eğitime eklenmedi. Sonuçlar `results/phase3/provider-tinystories-*.json` içinde korunur.

Orijinal 512 vocabulary tokenizer ile 15.000 eğitim prompt'unun BOS dahil uzunluğu 29–33, ortalaması 31,657 ve p95'i 33 tokendır. Eylem+EOS yolları F=[410,453,2], L=[307,2], R=[410,461,2], B=[368,2], H=[320,2]; ayrıntı `results/phase3/tokenization-stats.json` içindedir. Tokenizer değiştirilmediğinden embedding/checkpoint uyumluluğu korunur.

Ek bağımsız sentetik kapalı döngü değerlendirmesinde seed90000 sonrası, eğitim/doğrulama/test/final dünya topolojileri dışlanan 10 yeni graf kullanıldı. Orijinal model 0/10, fine-tuned model 9/10, aynı gözlemleri kullanan classical 9/10 hedef buldu. Bir kez kullanılan kenarı önceleme kuralı bütün döngülü graflarda tamlık garantisi vermez. Adım izleri `results/phase3/synthetic-rollouts/` içindedir. İlk QA çalışması bir topoloji çakışmasını yakalayan sızıntı kontrolünde durdu; izi korunur, çakışan graf atlanarak yeni kimlikli tam çalışma yapıldı. Bunlar fiziksel uçuş değildir ve eğitimde kullanılmadı.
