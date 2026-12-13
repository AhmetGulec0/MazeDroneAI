# Phase 4 — Güvenlik düzeltmeleri

## Kalkışta üç temas: doğrulanan neden zinciri

Phase3 `20261210T170537799841_navigate` kaydı, ilk model kararı öncesinde üç gerçek temas gösterir. Eski denetleyici, sağlık ve kestirim oturmadan önce başlangıç referansını alıyor; native `action.takeoff()` tamamlanana kadar yeni yatay sapma denetimi uygulanmıyordu. Sonradan çalışan 1,25 m geri kazanım kapısı bu erken teması önleyemedi. Kaydedilen yaklaşık NED `[425,1635]` ve 86,8 m/s değerleri **arm öncesi kestirim aykırılıklarıdır**; drone'un fiziksel olarak 1700 m uçtuğu anlamına gelmez.

Gözlenen başlangıç LiDAR açıklığı yaklaşık 1,87 m'dir. Başlangıç hücresi ve drone çarpışma geometrisi değiştirilmedi. Kayıtlar geometriyi kesin kök neden olarak göstermiyor. Kanıtlanan yazılım kusuru, geçersiz/oturmamış kestirimin kalkış referansı olarak kullanılabilmesi ve native kalkışın bu korumayı kapsamamasıdır. PX4'teki her geçici estimator hatasının fiziksel nedeninin çözüldüğü iddia edilmez.

`src/phase4/flight.py` ayrı güvenli denetleyicidir. Güncel telemetri, LiDAR ve PX4 sağlığı; en az beş saniyelik sonlu, durağan konum/yön penceresi; başlangıçta yeterli açıklık aranır. Yerel başlangıç `[0,0]` çevresinde 0,4 m içinde, yer irtifası 0,3 m içinde ve hız 0,15 m/s altında olmalıdır. Doğu başlangıç yönü, mevcut topolojik hafızanın 18° kardinal toleransıyla kontrol edilir; farklı kardinal yön yanlışlıkla kabul edilmez. Yönün pencere içi sürüklenmesi ayrıca 2,5° ile sınırlıdır. Sağlık denetimleri bypass edilmez.

Referans yalnızca bu kapıdan sonra alınır. Offboard önce yerde hazırlanır. Son sürümde PX4 konum kontrolüne sabit yatay referans ve 0,35 m/s kademeli irtifa hedefi gönderilir. İlk sabit 0,45 m sınırı, bir Medium denemesinde minimum duvar açıklığı hâlâ 1,52 m iken NED kestirim sapması nedeniyle abort üretti. Son sürüm başlangıçta en az 1,5 m açıklık ister; yatay sapma sınırını `min(0,75 m, başlangıç minimumu − 0,85 m süpürülen güvenlik yarıçapı − 0,25 m rezerv)` olarak hesaplar. Böylece tolerans başlangıçta ölçülmüş boşluğu tüketemez. 1,2 m/s üzeri hız ve sürekli gerçek LiDAR güvenlik denetimi ayrıca abort ve iniş üretir. Hover iki saniye doğrulanmadan LLM navigasyonu başlamaz. Navigasyonda önceki 0,5 m/s sınırlı hız denetimi devam eder. Bu katman rota seçmez.

İlk sürümün üç bağımsız kalkış–hover–iniş kaydı sıfır gerçek temasla tamamlandı. Kademeli konum yükselişinin sonraki kayıtları, ayrı kaynak hash'leriyle Phase4 raporundadır. Başarısız veya kalkmadan durdurulan denemeler başarı hesabına katılmaz. Temas ölçülemezse sonuç `null` olur.

Üçlü E/M/H testinin `37471441092d...` kaynağında Easy ve Hard geçti, Medium arming sonrasında native `NO_SETPOINT_SET` ile durdu. Son sürüm, doğrulanmış arm sonrasında güncel sensör/güvenlik denetimi altında beş yerde konum setpoint'i gönderir ve Offboard'u başlatır. Yalnızca aynı `NO_SETPOINT_SET` için bir kez yeniden seed denemesi vardır; başka hata yeniden denenmez. İki denemede de başarısız olursa normal iniş yolu çalışır. Bu, native Offboard örneğindeki arm → ilk setpoint → start sırasını açıkça uygular; güvenlik kapısı atlanmaz.

Son `d2d575f60669...` kaynağında, aynı 300 s güvenlik ayarlarıyla üç ayrı dünya başlangıcı Easy/Medium/Hard **3/3** tamamlandı. Kayıtlar `20261210T223753596296`, `20261210T223918179991`, `20261210T224036701622` kontrol görevleridir: her birinde gerçek hover, iniş, disarm ve sıfır temas ölçümü vardır. Önceki kaynakların oranları bu gruba eklenmez. Ayrı 120 s kontrol görevinde panelden havadayken durdurma sınandı; `acceptance-safe-stop.json` beklenen operatör abort'unu navigasyon başarısı saymadan hold/iniş/disarm kanıtına bağlar.

## Estimator deneyleri

Bazı yeni başlangıçlarda fiziksel araç yerde sabitken PX4 yönü sürüklendi. ULog incelemesinde ham gyro Z yaklaşık 0,00007 rad/s iken estimator gyro bias Z yaklaşık 0,082 rad/s görüldü. Manyetik heading ayarı ve online gyro bias öğrenmesini kapatan iki deneysel profil denendi; biri kalkış kapısını geçemedi, diğeri yükselişte sapma abort'u üretti. İkisi de kabul edilmedi. Özgün estimator ile yapılan tekrarlar da ayrı v3 profilinde korunur.

Son v4 profilinde yalnızca `EKF2_GBIAS_INIT=0.001 rad/s` başlangıç belirsizliği kullanılır. PX4'ün donanım varsayılanı 0,1 rad/s'dir; bu SITL modelinde gyro beyaz gürültüsü 0,0008727 rad/s, kalibre edilmiş sabit offset yaklaşık 0,00006 rad/s'dir ve modellenen switch-on bias yoktur. Bu nedenle donanım için geniş prior yerine simülatöre uygun prior denenir; online bias öğrenimi açık kalır. Bu ayar fiziksel drone için öneri değildir. v4 ile gerçek Medium kalkış/hover/iniş kontrol testi sıfır temasla tamamlandı; sonraki kaynakların gerçek navigasyon sonuçları raporda ayrı tutulur. Başlangıç hatalarının tamamının ortadan kalktığı iddia edilmez. Script özgün iki BSON kalibrasyon dosyasını kapanışta hash doğrulamasıyla geri getirir. Deney profilleri ve ham tanılar `results/phase4/estimator*` altındadır.

Kalıcı ULog denetimi `20261210T224424806569_18_16_55.json`, eski prior 0,1 altında gyro Z ham ortalamasını 0,0000597 rad/s ve son bias kestirimini 0,0820983 rad/s olarak kaydeder. `20261210T224422865359_22_37_59.json`, başarılı son Easy kontrolünün gerçek native parametrelerini (`EKF2_GBIAS_INIT≈0.001`, `EKF2_IMU_CTRL=7`) ve son Z bias'ını −0,0003325 rad/s olarak içerir. Bunlar iki ayrı denemenin gözlemleridir; tek başına bütün estimator sorunlarının giderildiğini kanıtlamaz.

## 30 m LiDAR sınırı

Phase3'te menzil dışı `+inf`, bütün geçersiz değerlerle aynı UNKNOWN yoluna giriyordu. Hard'daki yaklaşık 33,8 m duvar mesafeleri nedeniyle bu durum erişilebilir gözlem grafiğini kesiyordu. Menzil 30 m olarak korundu; duvarlar ve labirentler değiştirilmedi.

Gazebo GPU LiDAR, far clipping ötesini REP117 biçiminde pozitif sonsuz döndürür. Bu, **o ışın boyunca 30 m içinde dönüş bulunmadığına dair sınırlı kanıttır**; sonsuz açık alan veya hedefe giden koridor kanıtı değildir. Phase4 şu türleri ayırır:

| Ham veri / kapsama | Anlam | Hareket etkisi |
|---|---|---|
| Menzil içi sonlu dönüş | Ölçülen engel mesafesi | Süpürülen hacim kontrol edilir |
| Sonlu maksimum menzil | MAX_RANGE / AMBIGUOUS_MAX_RANGE | Gazebo Clamp, NaN'ı max'a dönüştürebildiğinden hareket sertifikası verilmez |
| Güvenilir Gazebo kaynağında +inf | CENSORED_NO_HIT / RANGE_LIMIT | Yalnızca 4 m + güvenlik payı kadar yerel adım sertifikası |
| NaN, −inf, sıfır, negatif, max üzeri | INVALID | Açık alan kabul edilmez |
| Arka 90° / görüş dışı | OUTSIDE_FOV | UNKNOWN; önce dönüp tekrar gözlem gerekir |
| Eksik örnek | MISSING | Hareket açıklığı kanıtı değildir |

Model her adımda yeniden karar verir. Uygulayıcı modelin seçtiği yönü değiştirmez. Hareket sırasında yerel açıklık 0,3 m ilerisi için tekrar kontrol edilir. Tam harita sadece dashboard'dadır. Sınırlı ilerleme, gerçek Hard hedef başarısı ile eşdeğer değildir; gerçek deneme sonucu ayrıca raporlanır.

Kaynaklar: [Gazebo GPU LiDAR kaynak kodu](https://github.com/gazebosim/gz-sensors/blob/gz-sensors8/src/GpuLidarSensor.cc), [REP117](https://www.ros.org/reps/rep-0117.html), [MAVSDK Offboard](https://mavsdk.mavlink.io/main/en/cpp/guide/offboard.html), [Offboard konum örneği](https://github.com/mavlink/MAVSDK-Python/blob/main/examples/offboard_position_ned.py). Manyetik birim/çerçeve uyumluluğu için [Gazebo PR2460](https://github.com/gazebosim/gz-sim/pull/2460) incelendi; bu inceleme tek başına kestirim hatasının kesin nedenini kanıtlamaz.

## Güvenli durdurma

Model inference beklenirken bile durdurma isteği 50 ms kontrol çevriminde görülür. Görev işçisi model beklemesini iptal eder. Offboard etkinse önce sıfır NED hız komutları gönderilir; güncel telemetri ve LiDAR altında hızın 0,12 m/s altında 0,4 saniye kalması aranır. Bu bekleme en çok üç duvar saati saniyesidir. Veri eskirse veya açıklık/irtifa güvenliği bozulursa bekleme uzatılmadan native iniş istenir. Olay kaydı, doğrulanan duruş ile yalnızca bekleme sınırının dolmasını ayırır.

Bekleme kanalındaki hata native LAND çağrısını engelleyemez: iniş `finally` bloğundadır. Gerçek native MAVSDK değer tipleriyle, UDP bağlantısı açmadan yapılan iki komut sözleşmesi testi sıfır hızın LAND'den önce geldiğini ve enjekte edilen Offboard hatasında da LAND'in çağrıldığını doğrular. Bu birim testler gerçek uçuş yerine sayılmaz. Gerçek disarm telemetrisi ayrıca beklenir. Uçuş devam ederken dashboard simülasyonu kapatmaz. İniş doğrulanmazsa otomatik süreç öldürme yapılmaz.

## Canlı kayıt ve kapanışta bulunan entegrasyon kusurları

Gerçek Gemma Hard uçuşunda, Windows okuyucusunun hedef JSON'u tuttuğu anda WSL `os.replace` işlemi PermissionError üretti. Eski örnekleme task'i durmasına rağmen uçuş işçisi karar vermeyi sürdürüyordu. Deneme kontrollü indirildi, son disarm ayrı native telemetriyle doğrulandı. Eksik son temas/mesafe/süre değerleri `null` bırakılarak açıkça `RECOVERED_INCOMPLETE_REAL_SITL` etiketli kayıt oluşturuldu; ham olaylar değiştirilmedi.

Son sürümde kısa dosya kilidi canlı kanal yazımını bir sonraki örneğe erteler; CSV örneklemesi sürer. Diğer örnekleyici hataları hold ve iniş gerektiren flight fault üretir. Task hatası final kayıt yazımını atlayamaz. Bu arıza ve sonraki yazımın toparlanması testte enjekte edilir.

SSE bağlantısı kesilirse panel eski sayısal değerleri/yeşil bağlantıları canlı göstermez. Uvicorn kapanışında açık SSE'nin sonsuza kadar beklememesi için üç saniyelik HTTP graceful shutdown sınırı vardır; uçuşun kontrollü iniş yaşam döngüsü ayrıca korunur. Simülasyon kapanışı öncesi doğrudan native DISARMED yoklaması yapılır. PX4 kapandıktan sonra geride kalan yalnızca tam proje dünya yoluna eşleşen Gazebo sunucuları temizlenir; global `pkill` kullanılmaz. Kapanış auditleri ve kalibrasyon geri yükleme hash'leri kalıcıdır.
