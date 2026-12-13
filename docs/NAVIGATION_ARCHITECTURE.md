# Navigasyon mimarisi

Uçuş kontrolü, gerçek sensör aboneliği ve LLM çağrısı ayrıdır. `Flight.control()` yaklaşık 20 Hz duvar saatiyle MAVSDK Offboard hız/yaw setpoint akışını sürdürür. Yerel model HTTP isteği `asyncio.to_thread` içinde çalışır; LLM beklenirken kontrol coroutine'i durmaz. JSONL kaydındaki `setpoints_during_llm` bunu gerçek görevde ölçer.

Durumlar: INITIALIZING → TAKEOFF → OBSERVING → THINKING → EXECUTING; gerektiğinde HOVERING, ardından GOAL_REACHED → LANDING → COMPLETED. Hata FAILED olarak kaydedilir ve iniş denenir. İniş başarısı zaman tahmininden değil `armed=false` telemetrisinden doğrulanır. PX4 sağlık kontrolleri devre dışı bırakılmaz.

Gazebo ENU x=east, y=north; MAVSDK NED north/east/down kullanır. Gövde LiDAR FLU çerçevesinde pozitif açı soldur; NED yaw pozitif saat yönündedir. Bu nedenle sola dönüş yaw-90°, sağa +90°'dir. Gerçek sensör-telemetri karşılaştırması `scripts/diagnose_sensors.py` ile kaydedilir. İleri hareket `sin(yaw)` east, `cos(yaw)` north dönüşümünü kullanır. Drone sadece PX4 motor/fizik kontrolüyle hareket eder; pose-set veya teleport çağrısı yoktur.

`SafetyGuard` rota seçmez. Hız 0,5 m/s ile sınırlandırılır, irtifa hedefi 1,5 m ve sınırı 2,2 m'dir. Duvar yüksekliği 4 m'dir. Sektörler ve ileri süpürülen şişirilmiş koridor, eski sensör, telemetri kaybı, görev süresi ve durdurma isteği veto üretir. Bir karar verildikten sonra gerçek hareket başlatılmadan tekrar kontrol edilir. Şema, izinli eylemler ve sensör güvenliği bağımsızdır. LLM hatası başka algoritmayla gizlice telafi edilmez.

Yerel ziyaret geçmişi yalnızca gerçekten gözlenen/uçulan koordinat ve yönleri tutar. Hedef değerlendiricisi sadece hedef yarıçapına girildiğini kontrol eder; komut veya rota üretmez. LLM gözlem nesnesine maze cells, duvar koordinatları veya goal_world geçirilmez. BFS yalnızca offline SDF kabul aracındadır.

Kayıtlar `results/phase2/<mission_id>/` altında JSONL, CSV ve summary.json olarak ayrılır. Gerçek fizik temas sayımı desteklenmediyse null kalır; LiDAR güvenlik mesafesi ihlali çarpışma diye adlandırılmaz. Mock testleri ayrı tests dosyalarındadır.

Temaslar Gazebo Contact sisteminin her duvar için yayımladığı `/world/<maze>/model/wall_*/link/link/sensor/contact/contact` topic'lerinden alınır. Aynı temasın 0,5 simülasyon saniyesi içindeki tekrarları tek temas olayıdır. Sadece x500 içeren temaslar drone çarpışması sayılır. `scripts/check_contacts.py` ayrı gerçek düşen kutuyla enstrümantasyonu doğrular; bu kutunun teması uçuş çarpışma sayısına eklenmez. `minimum_m`, LiDAR sensörünün yüzeye menzilidir; drone gövdesi yüzeyinden mesafe diye yorumlanmamalıdır.
