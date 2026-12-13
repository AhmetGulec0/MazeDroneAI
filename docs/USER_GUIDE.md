# MazeDrone AI — Kullanım kılavuzu

PowerShell'de:

```powershell
cd C:\ProjeX\MazeDroneAI
.\scripts\start_dashboard.ps1
```

Tarayıcı `http://127.0.0.1:8765` adresinde açılır. İkinci başlatma aynı paneli kullanır. Tarayıcı açmadan çalıştırmak için `-NoBrowser` kullanın. İlk kurulumda ayrı WSL dashboard ortamı `scripts/setup_dashboard.sh`, frontend ise `npm ci` ve `npm run build` ile hazırlanır; normal demoda yeniden kurulum yapılmaz.

Başlatıcı Windows ile WSL arasındaki yerel panel köprüsünü de yönetir; ek port yönlendirme veya Windows/WSL ayarı yapmanız gerekmez. `-Stop`, gerçek görev kapanışından sonra proje köprüsünü kapatır ve backend kilidinin bırakılmasını bekler.

Masaüstünde **MazeDrone AI** kısayolu oluşturulmuştur. Hedefi aynı başlatma scriptidir; dizin taşınmadı. Kısayolun hedefi doğrulandı, panel doğrudan scriptle çalıştırıldı. Otomatik kısayol açma denemesi otomatik onay denetiminde `blocked by policy` ile reddedildi.

## Görev

1. Easy, Medium veya Hard labirentini seçin.
2. TinyStories veya Gemma'yı seçin. Classical Baseline akademik karşılaştırmadır; LLM ana demosu yerine geçmez.
3. **Simülasyonu Başlat** ile gerçek Gazebo/PX4'ü açın. LiDAR ve Gazebo yeşil olana kadar bekleyin. PX4 bağlantısı görev işçisi bağlanınca doğrulanır.
4. **Görevi Başlat** gerçek işçiyi başlatır. Açık simülasyon yoksa otomatik başlatılır. Başlangıç sensör/telemetri/hover kontrolleri geçmeden navigasyon başlamaz.
5. Haritada gerçek PX4 konumu ve iz; LiDAR panelinde sensör ölçümleri; karar panelinde gerçek model girdisi, ham çıktı, güvenlik sonucu ve uygulanan hareket gösterilir.

Sunumun başlangıç seçimi **Easy + TinyStories V5**'tir. Gerçek Easy ve Medium hedef görevleri doğrulanmıştır; güncel tekrar sayıları Phase4 raporundadır. Simülasyon başlatılınca WSLg üzerinden gerçek Gazebo GUI de açılır. Arka planda/minimize açılırsa görev çubuğundan Gazebo penceresini öne alın. Uçuş sırasında Gazebo'nun pause/reset veya araç taşıma araçlarını kullanmayın; görev kontrolünü panelden yapın. GUI kamera hareketi uçuş rotasını değiştirmez.

Hard, hedef başarısı doğrulanmış sunum olarak etiketlenmez. Son Gemma Hard görevi, geçici UNKNOWN ön sektör nedeniyle sıfır temasla güvenli iniş yaptı. Classical Baseline yalnızca akademik karşılaştırmadır.

Kalkış kontrolünde takılan bir görev başarı değildir. Olay panelindeki neden ve Deney geçmişindeki hata kaydı incelenmelidir. Bilinmeyen arka sektör açık kabul edilmez. TinyStories gerekçe cümlesi üretmez; panelin sistem notu model açıklaması değildir.

Bağımsız bir görev tekrarı için iniş/disarm sonrasında **Simülasyonu Kapat → Simülasyonu Başlat → Görevi Başlat** sırasını kullanın. **Görevi Sıfırla** yalnızca panel görünümünü temizler; drone'u fiziksel başlangıca taşımaz. Hedefteyken yeniden Görevi Başlat seçilirse başlangıç konumu güvenlik kapısı kalkışı reddeder; bu kayıt başarı sayılmaz.

Panelin görev süre sınırı Easy için 900, Medium için 1200, Hard için 1800 duvar saati saniyesidir. Yavaş simülasyonda fiziksel uçuş zamanı daha kısa olabilir. Süre sınırı ve diğer güvenlik ayarları deney kaydına hash ile eklenir; farklı bütçeli deneyler aynı karşılaştırma grubunda birleştirilmez.

## Güvenli kapatma

**Güvenli Durdur** veya **İniş Yap**, kontrollü duruş ve iniş ister. DISARMED doğrulanmadan simülasyon kapatılamaz. Sonra **Simülasyonu Kapat** düğmesini kullanın. Paneli de kapatmak için:

```powershell
.\scripts\start_dashboard.ps1 -Stop
```

Bu komut aktif görev varsa önce iniş ister ve bekler. İniş doğrulanmazsa süreçleri aniden sonlandırmaz. **Görevi Sıfırla** geçmiş dosyalarını silmez; yeni görev için panel durumunu temizler.

## Sonuçlar

Model karşılaştırması ekranında kaynak grubu seçilir. Sentetik başarı ve gerçek Gazebo görevleri farklı bölümlerdedir. Eğitim sonuçlarında V1–V5 çalışmaları, loss eğrileri, test doğruluğu, confusion matrix ve checkpoint hash'i bulunur. Deney geçmişinde model, labirent, sonuç, tarih, deney grubu ve tam kaynak hash'i ile filtreleyin; bir kayda tıklayıp CSV veya JSONL indirin. Dosyalar gerçek ham kayıtların tamamıdır.

Kısayolu tekrar oluşturmak gerekirse `scripts/create_dashboard_shortcut.ps1` kullanılır; yalnızca yerel `.lnk` oluşturur. Kaynak ölçümü için GUI'siz kullanım gerektiğinde WSL backend ortamında `MAZEDRONE_DASHBOARD_HEADLESS=1` seçilebilir; normal masaüstü sunumunda varsayılan GUI'dir.
