# PX4 temel dünya kaynakları

`px4_default_world.sdf`, PX4 v1.16.0 tarafından sabitlenmiş Gazebo modellerinin `e05f4312d3f28aa621157610584a4870406cb6d3` revizyonundaki worlds/default.sdf kopyasıdır. Kaynak: https://github.com/PX4/PX4-gazebo-models .

`px4_server.config`, PX4-Autopilot v1.16.0, commit `6ea3539157ca358c70a515878b77077af7d4611d`, src/modules/simulation/gz_bridge/server.config kopyasıdır. Kaynak: https://github.com/PX4/PX4-Autopilot/tree/v1.16.0 .

Bu kopyalar fizik ve sensör temelini korumak için kullanılır. Labirent duvar/işaret geometrisi MazeDroneAI üreticisinden gelir; upstream PX4 çalışma ağacı değiştirilmez. Yeniden dağıtımda ilgili upstream lisans/bildirimleri korunmalıdır.

`gz_harmonic_gui.config`, makinede kurulu Gazebo Harmonic 8.16.0 paketinin `/usr/share/gz/gz-sim8/gui/gui.config` dosyasıdır. Dünya üreticisi yalnız temel sahne yöneticisi, kamera, etkileşim ve dünya kontrol eklentilerini alır; global kullanıcı GUI yapılandırmasını değiştirmez.
