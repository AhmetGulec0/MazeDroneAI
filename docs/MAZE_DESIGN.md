# Labirent tasarımı

Üç dünya `worlds/easy.sdf`, `medium.sdf`, `hard.sdf` olarak üretilir. Hücre adımı 4 m, duvar kalınlığı 0,25 m, net koridor genişliği 3,75 m ve duvar yüksekliği 4 m'dir. X500 gövdesi ve güvenlik payına yer bırakılır. Yeşil başlangıç ve turuncu hedef zemin işaretleridir; uçuşa engel olmaz. Koyu duvarların visual/collision kutuları aynıdır. Gri zemin, atmosfer, ışık ve temel fizik doğrulanmış PX4 default dünyasından gelir.

Easy elle tanımlanmış koridorlar, dönüşler ve bir çıkmaz dal içerir. Medium seed=2402 ve Hard seed=2403; DFS bağlantılarına kayıtlı sayıda döngü eklenir. Bu üretim sadece offline dünya hazırlığıdır. LLM'e üretim grafiği verilmez.

Başlangıç dünya koordinatı (0,0), hedefler ve kamera pozları `config/mazes/*.json` içindedir. Otonom kontrol yalnızca yerel sensörler ve telemetriyi görür; ayrı değerlendirici hedef koordinatını kullanır. Üstten/perspektif kamera pozları config içinde saklanır; varsayılan GUI perspektiftir. Kamera servisi robot konumunu değiştirmez.

Üretim: `python -m src.navigation.mazes`. Doğrulama: Ubuntu'da `python3 scripts/validate_mazes.py`. Araç her SDF'yi `gz sdf -k` ile kontrol eder; fiziksel duvar kutularını ve visual tutarlılığını inceler. Şişirilmiş gövdeyle merkez çizgilerinin açık olduğunu örnekleyerek bağımsız bağlantı grafiği çıkarır ve BFS ile hedef erişimini kontrol eder. Bu çözüm rotası uçuşa aktarılmaz.

PX4'nin sabitlenmiş kaynakları değiştirilmez. `assets/px4_default_world.sdf` ve `px4_server.config`, Phase 1'de kullanılan v1.16.0 dosyalarının kopyalarıdır. İlk özel dünya denemesindeki attitude sorunu sonrasında bu temel yapılandırma korunmuştur; labirent rotaları değiştirilerek başarısızlık gizlenmemiştir.
