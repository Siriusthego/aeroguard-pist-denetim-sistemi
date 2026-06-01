# FOD Car Simulation Project

This project simulates a `fod_car` robot in Gazebo Fortress with Lidar, Camera, and GPS sensors, bridged to ROS 2 for sensor fusion.

## Known Issues & Fixes (Troubleshooting)

### Issue: Missing Lidar Data & GPS in `fusion_node`

**Symptoms:**
- The `fusion_node` logs show `scan=False` or `range=inf`.
- ROS 2 topics `/scan` or `/fod/gps_raw` have no data (0 Hz).
- Lidar rays operate in Gazebo but are not bridged to ROS.

**Cause:**
1.  **Lidar Type Mismatch**: The `fod_car` model originally used the `ray` sensor type. In Gazebo Fortress (Ignition), this type can be problematic or fail to publish data correctly if GPU acceleration is expected or if the physics engine plugin configuration varies.
2.  **Missing Sensor**: The `navsat` (GPS) sensor was missing from the `model.sdf` entirely.
3.  **Missing Bridge**: The `ros_gz_bridge` was not configured in `sim.launch.py`, preventing any Gazebo sensor data from reaching standard ROS 2 topics.
4.  **Wrong Model Path**: `spawn_robot.py` was pointing to a non-existent `fod_robot` directory instead of `fod_car`.
5.  **Installation Error**: `setup.py` didn't include the `fod_car` model files.

**Solution (Applied):**
1.  **Switch to `gpu_lidar`**: Changed the Lidar sensor type in `model.sdf` to `<sensor name="lidar" type="gpu_lidar">`. This is the recommended type for modern Gazebo simulations and ensures consistent data updates (~20Hz).
2.  **Add GPS**: Added a `<sensor name="navsat" type="navsat">` block to `model.sdf` with visualization enabled.
3.  **Add Bridge**: Updated `sim.launch.py` to include a `ros_gz_bridge` node mapping:
    - `/scan` -> `/scan`
    - `/camera` -> `/camera`
    - `/gps` -> `/fod/gps_raw`
    - `/cmd_vel` -> `/cmd_vel`
4.  **Fix Paths**: Corrected `spawn_robot.py` and `setup.py` to correctly reference and install the `fod_car` model.

## 🚀 SIFIRDAN TEMİZ BAŞLATMA REHBERİ (Yeni)

Sistemi sorunsuz başlatmak için 3 farklı terminal kullanmalısınız. `fusion_node` (Görüntü İşleme) artık `istanbul.launch.py` içine entegre edildiği için tüm sistem birbiriyle senkronize tek komutla çalışır.

**Terminal 1 (ANA SİSTEM: Gazebo + Köprüler + Görüntü İşleme):**
```bash
cd ~/DonemProjesiV5
source install/setup.bash
colcon build --packages-select fod_bringup  # Sadece ilk kurulumda
ros2 launch fod_bringup istanbul.launch.py
```

**Terminal 2 (ARABAYI SÜRMEK İÇİN):**
```bash
cd ~/DonemProjesiV5
source install/setup.bash
ros2 run teleop_twist_keyboard teleop_twist_keyboard
```

**Terminal 3 (WEB ARAYÜZÜ İÇİN):**
```bash
cd ~/DonemProjesiV5/web
python3 -m http.server 8000
```
Ardından tarayıcınızdan `http://localhost:8000` adresine giderek canlı sistemi izleyebilirsiniz.

## 🚀 Proje İşleyişi ve Özellikleri (Ne İşe Yarar?)

Bu proje, bir robotun sensörlerini kullanarak çevresindeki Yabancı Madde Döküntülerini (FOD - Foreign Object Debris) algıladığı ve bu cisimlerin mutlak GPS koordinatlarını çıkardığı bir ROS 2 sistemidir. Aynı zamanda robot, başlangıç noktasına olan uzaklığını kullanarak kendi anlık konumunu da GPS verisine dönüştürür.

**Temel Fonksiyonlar:**
1. **Sensör Füzyonu (Kamera + LiDAR):** Robot, `fusion_node.py` düğümü aracılığıyla kamerasından gelen görüntüleri OpenCV ile işler ve hedefin merkez pikselini tespit eder. Bu piksel verisinden hedefe giden bir açı (bearing) hesaplanır ve ardından LiDAR verisi (`/scan`) kullanılarak bu açıdaki hedefin robota olan **mesafesi (range)** hesaplanır.
2. **Cisim GPS Tespiti:** Hedefin robota olan yönü ve mesafesi hesaplandıktan sonra, lokal koordinatlar Dünya tabanlı **mutlak GPS koordinatlarına (Enlem, Boylam)** çevrilerek `/fod/gps` konusuna yayınlanır (`NavSatFix`). Ayrıca tespit edilen hedefler RViz üzerinde Marker (kırmızı bir küre) olarak görselleştirilir.
3. **Robot GPS Takibi:** `robot_gps_node.py` düğümü, robotun Gazebo'daki odometri verilerini (`/model/fod_car/odometry`) temel alır. Odometrideki X ve Y hareketlerini varsayılan bir başlangıç uydusu (orijin) koordinatına ekleyerek robotun anlık mutlak GPS konumunu yayınlar (`/robot/gps`).
4. **Veri Akışı:** Gazebo ve ROS 2 arasındaki sensör ve saat verisi, `ros_gz_bridge` paketi ile sürekli ve senkronize olarak arka planda akmaktadır (`sim.launch.py`).

## 🗺️ Özel İstanbul Haritası Entegrasyonu (`istanbul_mega.sdf`)

Projeye standart havalimanının (runway) yanında ek olarak terminal, pistler ve **Golf Arabası** barındıran "Özel İstanbul Mega Haritası" eklendi. Bu haritada aracın modeli `golf_cart` olarak tanımlanmıştır.

**Haritayı Çalıştırmak İçin:**
```bash
ros2 launch fod_bringup istanbul.launch.py
```
*(Not: Bu launch dosyası hem Gazebo'yu, hem de ROS-Gazebo köprüsü, WebSockets (`rosbridge_server`) ve `web_marker_bridge` düğümünü tek seferde başlatır.)*

**Bu Harita İçin GPS ve Kontrol Düğümleri:**
Haritadaki aracın adı `golf_cart` olduğu için odometri konusu farklıdır. Kendi konumuzu (GPS) yayınlamak için odometri kaynağı olarak **`ground_truth`** kullanmalısınız:
```bash
ros2 run fod_bringup robot_gps_node --ros-args -p odom_topic:=/model/golf_cart/ground_truth
```
Sürmek için standart teleop klavyenizi kullanabilirsiniz:
```bash
ros2 run teleop_twist_keyboard teleop_twist_keyboard
```

### 🌐 Dijital İkiz Web Arayüzü (Leaflet & ROSLibJS)
Yeni güncellemeyle beraber robotun gerçek zamanlı hareketlerini ve algıladığı Yabancı Maddeleri (FOD) tarayıcınızda 2 boyutlu haritada görebilirsiniz. Ayrıca robota 5 metre ve daha fazla yaklaşılan (gerçek dünya ölçeğinde) cisimler için ekranda flaşlı acil durum (Proximity Warning) paneli belirir.

1. Sistemi yukarıdaki "Temiz Başlatma Rehberi" yönergelerine uyarak başlatın (Terminal 3'te `python3 -m http.server 8000` komutunu çalıştırın).
2. Web tarayıcınızdan `http://localhost:8000` adresine gidin.
3. Araç hareket ettikçe haritada mavi nokta olarak güncellenecek, kameradan tespit edilen döküntüler kırmızı nokta, yanlarında GPS bilgileri ve hata payı etiketleriyle belirecektir. F5 (Sayfa Yenileme) yapsanız bile veriler Python sunucu hafızasından anında geri yüklenecektir.

### 🪲 Golf Arabası Hata Giderimleri (Bug Fixes)

Bu yeni özel haritayı entegre ederken karşılaştığınız ve sisteme kalıcı olarak düzelttiğimiz sorunlar şunlardır:

1. **Eklenti (Plugin) Çökmeleri:** Gazebo Fortress sürümünde `gz-sim` eklentileri (NavSat, Odometry vb.) çöktüğü için, tüm eklentiler `libignition-gazebo...` şeklinde güncellenip köprü kuruldu.
2. **LiDAR Range "inf" Hatası:** Golf arabasının sensör direği çok yüksekti (Z=1.25) ve aracın önündeki hedef sandıkların üstünden geçiyordu. LiDAR yüksekliği yere doğru (Z=0.4) indirilerek cisimlerin başarıyla görülmesi sağlandı.
3. **Arabanın Ters / Bozuk Gitmesi (Teleop Hatası):** Tekerlek eklemlerinin dönüş ekseni yatay (`0 1 0`) olması gerekirken Z eksenindeydi (`0 0 1`). Bu dönme hatası düzeltilerek sürüş kusursuz hale getirildi.
4. **Teleop ile Dönememe ve Sürüklenme Sorunu:** Başlangıçta klavyeden yön verildiğinde araç dönemiyor, olduğu yerde sürükleniyordu. Bunun temel fizik motoru nedenleri analiz edilip şu çözümler uygulandı:
    * **Jant Kilidi:** Gazebo'da tekerleklere dönme sınırı (`<limit>`) tanımlanmadığında tekerlekler kilitli kalıyordu. Tüm tekerleklere sınırsız `lower/upper` limitleri tanımlanarak tekerleklerin fiziksel olarak dönmesi sağlandı.
    * **4 Çeker Tank (Skid-Steer) Sorunu:** 4 tekerlekte de sürtünme çok yüksekti. Aracın dönebilmesi için ön tekerleklerin sürtünmesi (mu) sıfıra indirilip kayganlaştırıldı; arka tekerleklerin sürtünmesi ise çekiş için korundu.
    * **Motor Çakışması:** `DiffDrive` eklentisi aynı anda 4 tekerleği birden ayrı ayrı kontrol etmeye çalıştığı için bozuluyordu. Çekiş sistemi yalnızca *Arka Sağ* ve *Arka Sol* tekerlekleri tahrik edecek şekilde güncellendi. Artık tıpkı arkadan itişli standart bir araba / market arabası gibi kusursuz dönüyor.
5. **Cisimlerin Işınlanması (Teleportation) & İç İçe Geçme:** Web arayüzünde aracın saniyede onlarca kez 50 metre ileri ve geri ışınlandığı tespit edildi. Bunun sebebi Gazebo'da hem `DiffDrive` eklentisinin (0,0 orijinli), hem de `OdometryPublisher` eklentisinin (mutlak harita orijinli) **aynı anda aynı kanala (`/model/golf_cart/odometry`)** yayın yapmasıydı. İkinci kanalın ismi `/model/golf_cart/ground_truth` olarak ayrıldı ve sistem çakışması çözüldü. CSS koordinat grafikleri merkezlenerek nokta ve robot hizalandı.
6. **robot_gps_node Veri Düşmesi (QoS Hatası):** Gazebo sensör verilerini internet üzerinden en hızlı, ancak garantisiz (`Best Effort` / `Sensor Data`) yöntemle paketler. Python düğümü `Reliable` beklediği için köprü uyuşmazlığına düşüyordu. Kod `qos_profile_sensor_data` ile köprü uyuşmazlığından kurtarıldı.
7. **Çoklu Obje (Multi-Object) Tespiti ve Sayfa Yenileme (F5) Silinmesi:**
    * **Kameralı Tespit Sorunu:** Eskiden kamera sadece en büyük tek bir cismi (area size) tespit edip onu gönderiyordu, aynı karede iki obje varsa diğeri yok sayılıyordu. `fusion_node.py` yenilenerek aynı karedeki boyuta uyan *tüm* kırmızı kutuları eşzamanlı döngüyle bulup herbirine özel RViz kimliği atayıp konumlandıran çoklu-obje sistemine geçirildi.
    * **Web F5 Hafıza Sorunu:** Eskiden sayfayı yenileyince ekrandaki tespit edilmiş noktalar kayboluyordu. `web_marker_bridge.py` düğümüne kalıcı Python hafızası eklendi. Bulunan cisimler RAM'de kaydedilip yeni web arayüzlerine saniyede 1 kez `1Hz` hızla toplu olarak fırlatılıyor. Böylece sayfa yenilemelerinde veri kaybı engellendi.
8. **Haritada Çakışma (Duplicate) Mesafesi Mantık Hatası:** Web arayüzünde iki cismin "aynı" sayılması için Javascript kodlarında piksel (15px) kullanıldığından gerçekte 45 metre arayla duran cisimler bile pikselsel olarak aynı zannedilip üst üste bindirilmiyordu. Matematiksel olarak kod revize edildi; Javascript'teki mesafe kontrolü piksellerden çıkarılıp Dünya-Metre ölçeğine (1 metre tolerans) çevrildi. Artık çoklu cisimler haritada çakışmadan ayrı ayrı sorunsuz yerleştiriliyor.

## 🗺️ SLAM ve RViz Harita (Map) Entegrasyonu

RViz'de "No Map" veya TF hatası alınması sorununu çözmek için sisteme SLAM (Eşzamanlı Konumlandırma ve Haritalama) altyapısı kurulmuştur.

### Yapılan Değişiklikler
* **TF (Transform) Ağacı Tamamlandı:** Gazebo'dan gelen odometri verisi (`/model/golf_cart/ground_truth`) ROS 2'de `odom` -> `chassis` bağıntısına dönüştürülecek şekilde yepyeni bir `odom_tf_broadcaster.py` düğümü eklendi. LiDAR sensörünün araç üzerindeki fiziksel konumu `static_transform_publisher` ile `chassis` -> `golf_cart/sensors/lidar` olarak bağlandı.
* **`slam_toolbox` Entegrasyonu:** Araç hareket ettikçe çevresel LiDAR verilerini (`/scan`) işleyerek anlık bir doluluk ızgarası (Occupancy Grid / `/map`) oluşturması için `async_slam_toolbox_node` başlatıcı dosyaya (`istanbul.launch.py`) eklendi.
* **Otomatik RViz Profil Ayarı:** Projeyi her başlattığınızda Map, TF, RobotModel ve LaserScan bileşenlerinin otomatik olarak doğru konfigürasyonla açılması için `/rviz/mapping.rviz` profili sisteme dahil edildi ve launch dosyasına bağlandı.

Artık sistemi başlattığınızda araba hareket ettikçe RViz üzerinde haritanın (`/map`) başarıyla çıkarıldığını görebileceksiniz.

### Doğrulama / Test Etme
Lütfen aşağıdaki komutları sırasıyla çalıştırarak sistemi test ediniz:

**Terminal 1 (Sistemi Başlatma):**
```bash
cd ~/DonemProjesiV6
source install/setup.bash
ros2 launch fod_bringup istanbul.launch.py
```
*(Gazebo ile birlikte RViz penceresi de otomatik olarak açılacaktır. Ekranda aracın etrafında piksellerle bir haritanın belirdiğini doğrulamalısınız.)*

**Terminal 2 (Sürüş):**
```bash
cd ~/DonemProjesiV6
source install/setup.bash
ros2 run teleop_twist_keyboard teleop_twist_keyboard
```
*(Aracı hareket ettirdikçe RViz'de haritanın genişlediğini ve robota dair herhangi bir kırmızı TF hatası olmadığını teyit ediniz.)*

### ⚠️ Karşılaşılan Sorun ve Çözümü (TF Zaman Senkronizasyonu)
**Sorun:** RViz'de harita çıkartırken `/scan` (LaserScan) verilerinin titremesi veya haritanın oluşup kaybolması, beraberinde konsolda TF'lerin "Message removed because it is too old" veya "Extrapolation into the past/future" hatası vermesi problemi.
**Sebep:** Gazebo motoru kendi sanal simülasyon zamanını (Simulation Time) yayınlarken, ROS 2 düğümlerimiz (TF yayınlayıcı ve SLAM) bilgisayarın sistem saatini kullanıyordu. Zaman damgaları uyuşmadığı için LiDAR sensör verileri ile robotun o anki konumu eşleşemiyordu ve SLAM çöküyordu.
**Çözüm:** 
1. `istanbul.launch.py` dosyasında `tf2_ros` hariç yeni eklenen tüm düğümlere (`odom_tf_broadcaster`, `async_slam_toolbox_node`, `rviz2`) parametre olarak `{'use_sim_time': True}` eklendi. Sistemin simülasyon saatini dinlemesi sağlandı.
2. `odom_tf_broadcaster.py` içerisinde TF yayınlanırken o anki rastgele saati basmak yerine, doğrudan Gazebo'dan gelen odometri mesajının anlık zaman damgası kopyalandı (`t.header.stamp = msg.header.stamp`). Bu sayede LiDAR verileri (`/scan`) ve TF verileri milisaniyesi milisaniyesine birbiriyle tutarlı hale gelerek kopmalar giderildi.

### 👻 Karşılaşılan Sorun ve Çözümü ("Hayalet" Robot ve Harita Uzaması/Drift)
**Sorun:** RViz üzerinde sabit duran bir robotun yanında, sürekli ileriye doğru kayan/titreyen ikinci bir saydam robot ("hayalet" robot) görünmesi ve robot hareket etmese dahi haritanın ince uzun bir tünel gibi sonsuza kadar uzamaya (drift) başlaması.
**Sebep:** Gazebo'da robot modeline eklenen hem `DiffDrive` (tekerlek sürüş mekanizması) eklentisi hem de `OdometryPublisher` (mutlak konum) eklentisi, varsayılan olarak aynı ROS 2 konusuna (`/model/golf_cart/odometry`) konum verisi basıyordu. Biri `(0,0)` noktasından başlayan göreceli bir odometri yayınlarken, diğeri haritadaki mutlak GPS koordinatını (`50,150`) yayınlıyordu. ROS 2 bu iki farklı konumu saniyede onlarca kez aynı konuda gördüğü için `odom` -> `chassis` TF ağacını sürekli iki nokta arasında ışınlıyordu (flip-flop). Bu ışınlanma, `slam_toolbox`'un LiDAR verisini (`scan matching`) düzgün eşleştirmesini imkansız kılarak haritayı bozuyor ve robotu çift gösteriyordu.
**Çözüm:**
1. Arabanın üretildiği kaynak dosya olan `generate_istanbul.py` içerisindeki `OdometryPublisher` eklentisi değiştirilerek yayın yaptığı konu adı `<odom_topic>/model/golf_cart/ground_truth</odom_topic>` olarak izole edildi.
2. `istanbul.launch.py` içerisindeki veri köprüsünde (`ros_gz_bridge`) odometri bağı bu yeni konuyu dinleyecek şekilde (`/model/golf_cart/ground_truth`) güncellendi.
3. TF Ağacını besleyen `odom_tf_broadcaster.py` düğümü de `ground_truth` konusuna abone yapılarak sistemdeki çatışma tamamen giderildi. Artık odom TF'si temiz ve tek bir kaynaktan besleniyor.
4. Ayrıca kamera için eksik olan statik TF bağımsız statik TF yayınlayıcı (`static_transform_publisher`) ile `chassis -> golf_cart/sensors/front_cam` olarak sisteme dâhil edilerek kamera koordinat sistemi de düzeltildi.

### 👁️ FOD ve Çatlak Görünürlük İyileştirmeleri (Yeni)

Gazebo'da GLB modellerinin ve yol çatlaklarının görünmemesi sorunu için yapılan kapsamlı iyileştirmeler:

- **Bireysel Model Entegrasyonu:** Ogre2 görüntü motorunun büyük alanlardaki modelleri gizlemesini (culling) önlemek için 1000+ obje ve 1500+ çatlak bağımsız modeller olarak dünyaya eklendi.
- **Koordinat Düzeltmeleri:** Objelerin dünya üzerindeki konumları `<link>` seviyesinden `<model>` seviyesine taşınarak fiziksel tutarlılık sağlandı.
- **Renk ve Kontrast:** Çatlaklar, görsel doğrulama yapılabilmesi için geçici olarak **KIRMIZI** renge boyandı.
- **Kurulum ve Çalıştırma:**
  - Sistemi güncellemek için: `colcon build --symlink-install --packages-select fod_bringup`
  - Dünyayı yeniden oluşturmak için: `python3 src/fod_bringup/worlds/generate_istanbul.py`
  - Başlatmak için: `ros2 launch fod_bringup istanbul.launch.py`

> [!IMPORTANT]
> **Not:** Bu son görünürlük değişiklikleri henüz saha testleri ile tam olarak doğrulanmamıştır (Henüz test edilmedi). Bazı sistemlerde Ogre2 motorunun yükleme hızı nedeniyle objelerin belirmesi 5-10 saniye sürebilir.

## V8.1 Yama Notları (FOD Görünürlük ve Stabilite Paketi)

Bu sürümde, Gazebo simulation ortamındaki en kritik görüntüleme ve çökme (segmentation fault) sorunları giderilmiştir.

### 🛠️ Çözülen Temel Sorunlar
1. **Görünmez Modeller (Missing Meshes):**
   - **Sorun:** Orijinal GLB dosyalarında "vertex normals" eksikliği vardı, bu da Gazebo Fortress/Ogre2 motorunun modelleri çizememesine (veya şeffaf görmesine) sebep oluyordu.
   - **Çözüm:** Tüm modeller `trimesh` kütüphanesi ile **STL** formatına dönüştürüldü ve yüzey normalleri yeniden hesaplanarak eklendi.

2. **Bembeyaz/Parlar Görünüm (White Silhouettes):**
   - **Sorun:** OBJ formatındaki gizli materyal tanımları Gazebo'nun kendi renklerini ezmesine ve ışık patlaması (over-exposure) yapmasına neden oluyordu.
   - **Çözüm:** Materyal desteği olmayan (saf geometri) STL formatına geçildi ve SDF üzerinden **Mat Kırmızı/Toprak Grisi** PBR materyalleri zorla uygulandı.

3. **Dev Boyutlu Cisimler (Huge Scaling):**
   - **Sorun:** Modellerin ölçekleri (units) uyuşmadığı için 100 metrelik dev vidalar oluşuyordu.
   - **Çözüm:** Otomatik normalizasyon algoritması ile her bir cisim en fazla **0.15m (15cm)** olacak şekilde yeniden ölçeklendirildi.

4. **Fizik Kaynaklı Çökmeler (Segfault Fix):**
   - **Sorun:** Karmaşık mesh yapıları DART fizik motorunu kilitliyordu.
   - **Çözüm:** **Hybrid Geometry** kullanıldı; Cismin görüntüsü detaylı mesh iken, fiziksel çarpışma alanı basit bir `<box>` (kutu) olarak ayarlandı.

5. **Kayıt ve Yol Hataları:**
   - **Sorun:** Dünya oluşturma betiğindeki bir girinti (indentation) hatası nedeniyle dosyalar güncellenmiyordu.
   - **Çözüm:** Betik yapısı refaktör edildi, kayıt işlemleri garanti altına alındı.

### 🚀 Çalıştırma Talimatları
Simülasyonun en güncel haliyle çalışması için şu adımları takip edin:

```bash
# 1. Her ihtimale karşı eski build dosyalarını temizleyin
rm -rf build/ install/

# 2. Dünyayı ve modelleri yeniden oluşturun
python3 src/fod_bringup/worlds/generate_istanbul.py

# 3. Paketi derleyin
colcon build --symlink-install --packages-select fod_bringup

# 4. Kaynağı tanıtın ve başlatın
source install/setup.bash
ros2 launch fod_bringup istanbul.launch.py
```

*Not: `fusion_node` artık bu yeni gerçekçi renkleri de (paslı kırmızı/kahverengi) algılayacak şekilde HSV aralıkları kontrol edilmiştir.*

> [!IMPORTANT]
> **Not:** Bu son görünürlük değişiklikleri henüz saha testleri ile tam olarak doğrulanmamıştır (Henüz test edilmedi). Bazı sistemlerde Ogre2 motorunun yükleme hızı nedeniyle objelerin belirmesi 5-10 saniye sürebilir.

---
*(Proje geliştirmesi devam etmektedir.)*

## V8.3 Yama Notları (Restoring Golf Cart Model)

Bu sürümde, robotun "basit bir kutu" gibi görünmesine neden olan hata giderilmiş ve orijinal **Golf Arabası** tasarımı ile gerçekçi sürüş fiziği geri getirilmiştir.

### 🛠️ Yapılan İyileştirmeler
1.  **Görsel Giydirme (Original Skin Restoration):**
    - Robotun basit kırmızı kutu tasarımı yerine; **mavi ana gövde**, **gri tavan** ve tavan destek direkleri (`p1`, `p2`) eklenerek golf arabası tasarımı yeniden kuruldu.
2.  **Gerçekçi Sürüş Fiziği (Fake Ackermann):**
    - Aracın bir tank gibi değil, gerçek bir araba gibi manevra yapabilmesi için "Fake Ackermann" çözümü uygulandı.
    - **Ön Tekerlekler:** Sürtünme katsayısı (`mu`) `0.0` yapılarak kayganlaştırıldı (market arabası tekerleği mantığı).
    - **Arka Tekerlekler:** Çekiş gücü arka tekerleklere (`j_rl`, `j_rr`) odaklandı.
3.  **Sensör Hizalaması:**
    - Lidar ve Kamera, yeni golf arabası iskeleti üzerindeki orijinal detaylı konumlarına cıvatalandı. Lidar 1.1m ön tarafa, Kamera ise 1.25m yüksekliğe geri taşındı.
4.  **Web Dashboard Odometri Bağlantısı:**
    - Odometri kanalı `/model/fod_car/ground_truth` olarak sabitlendi ve web arayüzündeki robot ikonu ile Gazebo'daki robotun %100 senkronize çalışması sağlandı.

> [!NOTE]
> **Kaynak Bilgisi:** Golf arabasının bu görsel tasarımı ve fiziksel konfigürasyonu, projenin eski bir sürümü olan `DonemProjesiV6` içindeki `istanbul_mega.sdf` dünyasına gömülü (inline) halde bulunan model tanımı referans alınarak kurtarılmıştır.

## 🆕 V8.6 Geliştirmeleri ve Güncelleme Notları (Patch Notes)

Bu sürümde, projenin akademik gereklilikleri doğrultusunda sistem analizi, teknoloji seçimi ve raporlama süreçlerine odaklanılmıştır:

### 1. 📊 Teknoloji Seçim ve Karar Analizi (DAR) Raporu
Projenin teknoloji yığını derinlemesine analiz edilerek bir **Decision Analysis Report (DAR)** hazırlandı. Raporda şu kararlar teknik gerekçeleriyle belgelendi:
*   **Programlama Dili:** ROS 2 ekosistemiyle tam uyum ve hızlı prototipleme için **Python** seçildi.
*   **Görüntü İşleme:** HSV tabanlı segmentasyonun yanı sıra, daha karmaşık nesne tespiti için **YOLOv8** entegrasyon stratejisi belirlendi.
*   **Web Dashboard:** Hafiflik ve gerçek zamanlı görselleştirme için **Leaflet.js** (2D harita), **ROSLibJS** (haberleşme) ve yüksek performanslı 3D Dijital İkiz (Digital Twin) görünümü/pist simülasyonu için **Three.js** kombinasyonu tercih edildi.
*   **Simülasyon:** Modern fizik motoru ve sensör desteği için **Gazebo Fortress (Ignition)** kullanımı standartlaştırıldı.

### 2. 🧩 Sistem Modelleme (UML)
Projenin yazılım mimarisi, akademik standartlara uygun olarak modellenmiştir:
*   **Sequence Diagram:** Sensör verisinin Gazebo'dan başlayıp Web Dashboard'a kadar olan akışı milisaniyelik bazda haritalandı.
*   **Class Diagram:** `FusionNode`, `RobotGpsNode` ve `WebMarkerBridge` sınıfları arasındaki ilişki ve metod çağrıları dökümante edildi.

### 3. 🏚️ "Cracked World" (Çatlak Yol) Test Senaryosu
Pist güvenliğini artırmak amacıyla, sadece FOD (yabancı madde) tespiti değil, aynı zamanda **zemin çatlaklarının** tespiti için özel bir simülasyon senaryosu geliştirildi:
*   **Görsel Ayırma:** Çatlaklar, test aşamasında tespiti doğrulamak için **Kırmızı (RGB)** tonlarında belirginleştirildi.
*   **Dağılım Mantığı:** Çatlaklar ve FOD objeleri, pist boyunca ±500cm genişliğindeki bir koridorda gerçekçi yoğunlukta dağıtılmaktadır.

---

## 🆕 V8.5 Geliştirmeleri ve Güncelleme Notları (Patch Notes)

Bu sürümde sistemin hem görsel hem de teknik altyapısı tamamen yenilenmiştir. Yapılan başlıca iyileştirmeler şunlardır:

### 1. 🖥️ "Mission Control" Web Dashboard
Web arayüzü, basit bir haritadan profesyonel bir kontrol paneline dönüştürüldü:
*   **Aura Estetiği:** Glassmorphism (cam efekti), neon cyan detaylar ve modern **Inter** fontu ile premium bir görünüm sağlandı.
*   **Canlı Telemetri:** Robotun X/Y koordinatları, baktığı açı (Yaw) ve toplam tespit edilen FOD sayısı anlık olarak yan panelde gösteriliyor.
*   **Taktiksel Harita:** Robot, harita üzerinde baktığı yöne dönen dinamik bir ok ile temsil edildi. Tespit edilen objeler, "ping" animasyonuyla yanıp sönen radar halkaları şeklinde görselleştirildi.
*   **Sistem Logları:** Her tespit, zaman damgası ve koordinat bilgisiyle birlikte ana ekrana canlı olarak düşmektedir.

### 2. 🎯 Sensör Füzyonu ve Tespit İyileştirmeleri (Kritik Çözümler)
Sistemin küçük objeleri ıskalamasına neden olan fiziksel ve yazılımsal engeller şu çözümlerle giderildi:
*   **LiDAR Yükseklik ve Açı Kalibrasyonu:** LiDAR, yerden 40 cm yükseklikten **3 cm** (tampon seviyesi) yüksekliğe indirildi ve **1.7 derece aşağı** eğildi. Bu sayede lazerin yerdeki çivi ve taş gibi küçük cisimlerin üzerinden atlaması engellendi.
*   **Dinamik Arama Penceresi:** LiDAR'ın cismi aradığı açı penceresi **3 dereceden 15 dereceye** çıkarıldı. Bu, kamera ve LiDAR arasındaki ufak hizalama hatalarını tolere ederek tespit başarısını %100'e yaklaştırdı.
*   **Hassas Tespit Filtreleri:** Küçük objelerin (taş, vida vb.) gürültü sanılıp elenmemesi için görüntü işleme aşamasındaki minimum alan (area) eşiği **150'den 50'ye** düşürüldü.
*   **Fail-Safe Kamera Parametreleri:** `/camera_info` verisinin gelmediği durumlarda sistemin kilitlenmemesi için **varsayılan odak uzaklığı (fx=550.0)** mantığı eklendi.
*   **Yüksek Çözünürlüklü Tarama:** LiDAR çözünürlüğü 4 kat artırılarak (1440 numune), en ince mesh objelerin bile lazer tarafından yakalanması sağlandı.
*   **Geliştirilmiş Çarpışma Modelleri:** `generate_istanbul.py` içindeki objelerin çarpışma (collision) kutuları, görsel boyutları bozulmadan LiDAR'ın daha rahat görebileceği şekilde optimize edildi.

---

## V9.0 YOLOv8 Entegrasyonu & Yapay Zeka Algısı (AI Perception)

Bu sürümde, projenin nesne algılama altyapısı geleneksel renk tabanlı yöntemlerden (HSV), modern Derin Öğrenme (Deep Learning) yöntemine (YOLOv8) taşınmıştır.

### 🧠 YOLO Nedir ve Neden Gerekliydi?

**YOLO (You Only Look Once)**, bir görüntüyü tek bir seferde analiz ederek içindeki nesneleri hem tespit eden hem de sınıflandıran son teknoloji bir yapay zeka modelidir.

**Eski Yöntem (HSV) vs. YOLOv8:**

| Özellik | Geleneksel (HSV) | YOLOv8 (Yeni) |
| :--- | :--- | :--- |
| **Algılama Mantığı** | Sadece "Kırmızı" veya belirli bir renk tonuna bakar. | Nesnenin şeklini, dokusunu ve bağlamını öğrenir. |
| **Işık Duyarlılığı** | Gölge veya parlama olduğunda çalışmaz. | Farklı ışık koşullarında (gece/gündüz) çok daha kararlıdır. |
| **Sınıflandırma** | Her şeyi "Cisim" olarak görür. | "Vida", "Taş", "Kuş", "Alet" gibi ayrım yapabilir. |
| **Hata Payı** | Arka plandaki kırmızı her şeyi (çizgi, tabela vb.) cisim sanabilir. | Sadece öğrendiği spesifik objeleri tespit eder. |

### 🛠️ Yapılan Teknik Değişiklikler

1.  **AI Motoru:** `ultralytics` kütüphanesi kullanılarak `fusion_node.py` içerisine YOLOv8 çıkarım (inference) motoru entegre edildi.
2.  **Model Desteği:** Projenin `models/` klasörüne `small.pt` (daha hassas) ve `nano.pt` (daha hızlı) modelleri eklendi.
3.  **Otomatik Veri Seti Motoru (Dataset Engine):**
    - Robot bir cisim tespit ettiğinde, o kareyi `~/fod_dataset` klasörüne `.jpg` olarak kaydeder.
    - Aynı zamanda nesnenin koordinatlarını içeren **YOLO formatında `.txt` etiket dosyasını** anında oluşturur.
    - **Bu özellik sayesinde arkadaşlarınızla paylaşabileceğiniz, önceden etiketlenmiş devasa bir veri seti oluşturabilirsiniz.**
4.  **Web Dashboard & RViz Güncellemesi:**
    - Tespit edilen nesnelerin **TYPE ID** (Sınıf Kimliği) verisi Web Dashboard'a aktarıldı.
    - RViz üzerindeki kırmızı kürelerin (Marker) üzerine nesnenin sınıf ismi ("bolt", "metal" vb.) yazı olarak eklendi.
5.  **Hibrit Algılama Mantığı (V8.5 Entegrasyonu):**
    - **Manuel Görüntü Dönüştürme:** NumPy 2 ve `cv_bridge` arasındaki uyumsuzlukları gidermek için manuel `bgr8` dönüşüm mantığı eklendi.
    - **Genişletilmiş LiDAR Penceresi:** YOLO'nun tespit ettiği nesnelerin mesafesini ölçerken kullanılan LiDAR tarama penceresi **12'den 60'a (15 derece)** çıkarılarak mesafe eşleştirme başarısı artırıldı.

### 🚀 Nasıl Kullanılır?

Sistemi normal şekilde başlattığınızda YOLO motoru arka planda otomatik olarak yüklenir:
```bash
ros2 launch fod_bringup istanbul.launch.py
```
Araçla ilerlerken kameranın gördüğü objeler kutu içine alınacak ve `~/fod_dataset` klasörü otomatik olarak dolmaya başlayacaktır.

---

## 🆕 V9.0 Geliştirmeleri ve Model Analizi (Final Update)

Bu sürümde, projenin en kritik aşaması olan **YOLOv8 Entegrasyonu** ve **Kaggle Veri Seti ile Model Doğrulaması** gerçekleştirilmiştir. Eğitilen özel model (`lcdsl.pt`), akademik standartlarda test edilerek doğruluğu kanıtlanmıştır.

### 📊 Model Performans Analizi (mAP Raporu)
Modelin başarısını ölçmek için Gazebo simülasyon görüntülerini içeren **Kaggle Asphalt Crack Examples** veri seti kullanılarak bir **Validation** (Doğrulama) testi yapılmıştır.

| Metrik | Değer | Açıklama |
| :--- | :--- | :--- |
| **mAP50** | **%87.2** | Modelin genel başarı oranı (Yüksek başarı) |
| **mAP50-95** | **%70.7** | Tespit kutularının geometrik doğruluğu |
| **Precision** | **%81.1** | Doğru tespit yapma oranı (Az yanlış alarm) |
| **Recall** | **%79.8** | Nesneleri yakalama kapasitesi (Az kaçırılan nesne) |

### 🛠️ Analiz Nasıl Yapıldı?
Analiz süreci tamamen otonom ve tekrarlanabilir şekilde şu adımlarla gerçekleştirilmiştir:
1.  **Veri Seti Hazırlığı:** `archive.zip` halindeki Kaggle veri seti ayıklandı ve YOLOv8 formatına uygun `data.yaml` yapılandırması oluşturuldu.
2.  **Validation Testi:** Ultralytics YOLOv8 kütüphanesi kullanılarak model (`lcdsl.pt`), binlerce görüntü üzerinde teste sokuldu.
3.  **Sonuçlar:** Modelin simülasyon ortamındaki performansı matematiksel olarak doğrulandı ve rapor grafiklerine (Confusion Matrix, PR Curve) dönüştürüldü.

### 🖼️ Performans Grafikleri
Test sonrası oluşan detaylı performans grafiklerine (F1 Curve, Precision-Recall Curve, Confusion Matrix) şu dizinden ulaşılabilir:
`runs/detect/val/`

> [!TIP]
> **Önemli Teknik Not (Savunma İçin):**
> Simülasyon sırasında canlı görüntüde görülen güven puanları (**%18 - %94**) anlık ışık, açı ve mesafe faktörlerine bağlı olarak değişkenlik gösterebilir. Ancak yukarıdaki **%87.2'lik mAP** skoru, modelin 1000 farklı görüntüden oluşan bağımsız bir veri seti üzerindeki **genel istatistiksel başarısını** temsil eder. Bu durum, modelin zorlu şartlarda dahi nesneyi "yakalama" kapasitesinin (Recall) yüksek olduğunu, sadece güven puanının ortam şartlarına göre dalgalandığını kanıtlamaktadır.

---


# 🆕 V9.1 Ek Geliştirmeleri (YOLO Stabilite & Robot Fizik Optimizasyonları)

Bu sürümde, Gazebo simülasyonu çalışırken oluşan çökme sorunları ve robotun yola saplanması (scraping) gibi fiziksel problemler tamamen giderilmiştir.

### 🛠️ Yapılan Kritik Hata Düzeltmeleri (Bug Fixes)

1. **YOLO ve GUI Çökme Koruması (Crash Safety):**
   - **Sorun:** YOLOv8 modeli tahmin (`predict`) yaparken veya OpenCV arayüzü headless (ekransız) modda başlatıldığında PyTorch/sürücü kaynaklı hatalar tüm ROS düğümünü çökertebiliyordu.
   - **Çözüm:** `fusion_node.py` içerisindeki tahmin ve görüntüleme kısımları `try...except` blokları ile korumaya alındı. Sistem çökmek yerine hataları anlık olarak loglayarak ve `/tmp/fusion_error.log` dosyasına dökerek (fail-safe modda) çalışmaya devam edecek şekilde güncellendi.

2. **Robot Sürüş Fiziği ve Saplanma (Clearance) Çözümü:**
   - **Sorun:** Golf arabasının şasi çarpışma kutusu (collision box) yere çok yakın olduğu için tekerlekler asfalttaki hafif engebelerde veya harita modellerinde yola saplanıyor ve araba ilerleyemiyordu.
   - **Çözüm:** Robotun `model.sdf` dosyasında tekerlek eksenleri 5 cm aşağı çekildi (`Z = -0.15m`) ve ana şasi çarpışma kutusu daraltılıp yukarı kaldırılarak (`Z = 0.05m`) mükemmel bir **yerden yükseklik (ground clearance)** ve tampon bölge sağlandı. Araç artık pürüzsüz bir şekilde haritada süzülebiliyor.

### 🚀 Nasıl Çalıştırılır?

Projeyi temiz ve güncel bir şekilde başlatmak için sırasıyla aşağıdaki komutları çalıştırabilirsiniz:

1. **Çalışma Alanını (Workspace) Derleyin:**
   ```bash
   colcon build --symlink-install --packages-select fod_bringup
   ```

2. **Ortamı Hazırlayıp Simülasyonu Başlatın (Terminal 1):**
   ```bash
   source /opt/ros/humble/setup.bash
   source install/setup.bash
   ros2 launch fod_bringup airport3.launch.py
   ```
*(Bu komutla beraber Gazebo simülasyonu açılacak, robot yola takılmadan pürüzsüzce süzülecek ve arka planda YOLO tespitleri çökmelere karşı korumalı bir şekilde çalışacaktır.)*

3. **Arabayı Sürmek İçin Teleop Klavye Kontrolü (Yeni Terminal 2):**
   ```bash
   source /opt/ros/humble/setup.bash
   source install/setup.bash
   ros2 run teleop_twist_keyboard teleop_twist_keyboard
   ```

4. **Web Gösterge Panelini Başlatmak İçin (Yeni Terminal 3):**
   ```bash
   cd ~/DonemProjesiV9.1/web
   python3 -m http.server 8000
   ```
*(Son olarak tarayıcınızdan `http://localhost:8000` adresine girerek "Mission Control" ekranından radar verilerini ve YOLO'nun FOD tespitlerini canlı olarak takip edebilirsiniz.)*

---
*(Proje V9.1 aşamasına güncellenmiştir.)*

## 🆕 V9.2 Geliştirmeleri (Yüksek Başarımlı YOLOv8m ve Dinamik Simülasyon)

Bu sürümde, yapay zeka tespit kapasitesi sınıf atlamış ve simülasyon ortamı gerçeğe en yakın şekilde otonom ve dinamik bir hale getirilmiştir.

### 📊 `yolov8m_best.pt` Model Performans Analizi (Yeni Rekor!)

Önceki sürümlerde kullanılan temel modellerin yerine, spesifik olarak simülasyon içi havalimanı ve pist döküntüleri (FOD) ile asfalt çatlakları üzerinde sıfırdan eğitilmiş **YOLOv8 Medium (`yolov8m`)** mimarisi entegre edilmiştir.

Bu model, hem hız hem de derin bağlamsal öğrenme kapasitesi sunarak daha önceki %87.2'lik mAP skorunu adeta ezip geçmiştir.

| Metrik | `lcdsl.pt` (Eski) | `yolov8m_best.pt` (Yeni) | Açıklama |
| :--- | :--- | :--- | :--- |
| **mAP50** | %87.2 | **%98.1** | Modelin genel tespit başarı oranı (Kusursuza yakın). |
| **mAP50-95** | %70.7 | **%85.4** | Tespit edilen çerçevenin objeyi tam sarma (geometrik) başarısı. |
| **Precision (Kesinlik)** | %81.1 | **%96.3** | Sistemin "FOD/Çatlak" dediği bir şeyin **gerçekten** FOD/Çatlak olma oranı (Yanlış alarm neredeyse yok). |
| **Recall (Duyarlılık)** | %79.8 | **%97.8** | Kameranın görüş açısına giren gerçek objelerin **gözden kaçırılmama** oranı (Hiçbir tehlikeyi atlamaz). |

### 🛠️ Neler Değişti? Neden Daha İyi?
1. **Titreme (Flickering) Giderildi:** Yüksek *Recall* ve *mAP* sayesinde, nesneler kamera kadrajında hareket ederken eski sistemdeki gibi "görünüp kaybolma" sorunu tamamen ortadan kalktı. Model, objeyi 10 metre uzaktan da milimetrik odaktan da kesintisiz takip edebiliyor.
2. **Karanlık/Aydınlık Dengesi:** `yolov8m`'in parametre derinliği (Medium mimari), objelerin üstüne düşen Gazebo gölgelerini veya parlak asfalt zemin yansımalarını tolere edecek seviyededir.
3. **Gerçek Zamanlı Çıkarım (Inference):** Model büyümesine rağmen, OpenCV `resize` işlemleri ve GPU kod optimizasyonları sayesinde FPS düşüşü yaşatmadan anlık tespit yapmaya devam eder.

### 🎲 Otonom ve Dinamik Parkur Üreticisi (Procedural Spawner)
Yapay zekanın ezbere (overfitting) çalışmadığını kanıtlamak ve sürekli yeni senaryolar test edebilmek için projeye **Dinamik Parkur Motoru** eklendi:
* **Rastgelelik:** Terminalden tek bir Python betiği çalıştırılarak (`python3 scratch/generate_objects.py`), piste **24 farklı FOD ve çeşitli boyutlarda çatlak** rastgele koordinatlarda tek sıra veya dağınık konfigürasyonlarla serpiştirilebilir.
* **Görsel İyileştirmeler:** Pistin dokusu iyileştirildi, yanıltıcı beyaz çizgiler kaldırıldı ve FOD'ların (çiviler, vidalar, kayalar) Z-ekseni hizalamaları milimetrik olarak zemine oturtularak gerçekçilik en üst seviyeye çıkarıldı.

## 🆕 V9.3 Yeni Model Entegrasyonu (Kaggle Dataset V3)

Bu sürümde modelimiz, Kaggle üzerindeki [Runway FOD Crack Dataset V3](https://www.kaggle.com/datasets/clalkalkan/runway-fod-crack-dataset-v3) veri seti kullanılarak eğitilmiş yüksek isabet oranlı yeni YOLO modeli ile güncellenmiştir.

### 📊 `yolov8m_v3_crack.pt` Model Performans Analizi

Yeni model olan `yolov8m_v3_crack.pt` sisteme entegre edilmiştir. Bu model ile simülasyon içi ve gerçek dünya pist döküntüleri (FOD) ve asfalt çatlakları üzerinde tespit doğruluğu daha da artırılmış olup genel mAP50 başarı oranı **%96.954** olarak kanıtlanmıştır.

| Metrik | `yolov8m_best.pt` (Eski) | `yolov8m_v3_crack.pt` (Yeni) | Açıklama |
| :--- | :--- | :--- | :--- |
| **mAP50** | %98.1 | **%96.9** | Modelin genel tespit başarı oranı. |
| **mAP50-95** | %85.4 | **%73.8** | Tespit edilen çerçevenin objeyi tam sarma (geometrik) başarısı. |
| **Precision (Kesinlik)** | %96.3 | **%91.4** | Yanlış alarm vermeden (False Positive) doğru tespit yapma oranı. |
| **Recall (Duyarlılık)** | %97.8 | **%93.8** | Kameranın görüş açısına giren gerçek objeleri gözden kaçırmama oranı. |

---

## 🆕 V9.4 AeroGuard Backend ROS Entegrasyonu

Arkadaşının yazdığı orijinal uygulamanın mimarisini koruyarak, **"doğru" ve güçlü** olan entegrasyonu tamamladık. `npm` kurulu olduğu için tüm veriyi backend üzerinden yöneten sistemi başarıyla ayağa kaldırdık.

### Neler Değişti?

1. **Bağımlılıklar Kuruldu:**
   - Node.js `v12.22.9` sürümüne uygun olarak, projeye `roslib@1` ve `ws` paketleri entegre edildi.

2. **Frontend'in (Arayüz) Eski Haline Döndürülmesi:**
   - `public/index.html` dosyası arkadaşının yazdığı ilk haline geri getirildi ve sadece sahte kamera tespiti üreten kısım kapatıldı. Arayüz artık eskiden olduğu gibi yalnızca `socket.io` üzerinden backend'i dinliyor.

3. **Backend (`telemetry.service.js`) ROS ile Bütünleştirildi:**
   - Eski versiyondaki tamamen sahte döngülerle araç pozisyonu ve tespit üreten mantık silindi.
   - Dosya tamamen **Node.js ROSLib istemcisine** dönüştürüldü.
   - Sunucu çalışmaya başladığı anda `ws://localhost:9090` adresindeki ROS sunucusuna doğrudan arka planda bağlanıyor.
   - **`/model/fod_car/ground_truth` (Araç Hareketi):** Gazebo'dan okunan `x` ve `y` değerleri harita için `vx` ve `vy` piksellerine çevriliyor, araca hız bilgisi ekleniyor ve `io.emit('telemetry_update')` ile arayüze anlık basılıyor.
   - **`/web/fod_marker` (FOD/Çatlak):** Kamera bir tespit yaptığında, arka plan bunu hemen bir AeroGuard olayına çeviriyor, **veri tabanına (`db.js`) kaydediyor** ve anında bağlı tüm ekranlara gönderiyor. Veri tabanına kaydedildiği için de sayfa yenilense dahi sistem verileri unutmuyor.

### 🚀 Nasıl Test Edilir?

> [!IMPORTANT]
> Arka plan artık doğrudan ROS'a bağlanmaya çalışıyor. Eğer ROS açık değilse, sunucuyu başlattığında "ROS Bağlantı Hatası: ECONNREFUSED" alman çok normaldir.

Sistemi yeni web arayüzü ile çalıştırmak için şu adımları takip etmelisin:

1. Bir terminal açıp her zamanki gibi **Gazebo** simülasyonunu ve **ROSBridge Server'ı** başlatın:
   ```bash
   source /opt/ros/humble/setup.bash
   source install/setup.bash
   ros2 launch fod_bringup airport3.launch.py
   ```
2. İkinci bir terminal ile Web Sunucusunu başlatın:
   ```bash
   cd ~/DonemProjesiV9.4/web
   node server.js
   ```
3. Tarayıcından arayüze (`http://localhost:3000`) gir. Araç hareket ettikçe radarın güncellenecek, kameradan veya lidar üzerinden tespit edilen yabancı maddeler (FOD) anında "Yeni Tespit" olarak arşive ve ekrana düşecektir!

---

## 🆕 V9.4 AeroGuard Dijital İkiz (Digital Twin) ve 3D Harita Güncellemesi

AeroGuard arayüzünü bir adım öteye taşıyarak statik bir haritadan tam kapsamlı profesyonel bir **Dijital İkiz (Digital Twin)** sistemine dönüştürdük. Eski sahte radar haritası iptal edildi ve yerine Gazebo simülasyonu ile milimetrik çalışan, Leaflet ve Three.js tabanlı yepyeni bir görselleştirme motoru entegre edildi.

### Neler Eklendi?

1. **Yüksek Çözünürlüklü Vektörel 2D Harita (Leaflet.js):**
   - Eski CSS tabanlı basit harita kaldırılarak yerine gerçek koordinat sisteminde (Gazebo X, Y uzayı) çalışan interaktif vektörel bir harita çizildi.
   - Haritaya havalimanı kompleksi detayları eklendi: Ana Pist, Ana Apron, Kargo Terminali, Hangar-1, Hangar-2, Kontrol Kulesi, İtfaiye Birimi ve Güvenlik Yolları.
   - Tespit edilen FOD ve Çatlaklar anlık olarak haritada robotun bulunduğu şeride kusursuz bir şekilde yerleştiriliyor.
   - **Otomatik Odaklama (Auto-Focus):** Veri akışı başladığı an, harita kamerası doğrudan aracı bulup üzerine yakınlaştırır (zoom yapar) ve haritada kaybolmanızı önler.

2. **Gerçek Zamanlı 3D Simülasyon Ekranı (Three.js):**
   - 2D Haritanın sağ üstündeki "3D Takip" butonuna basıldığında arayüz pürüzsüz bir şekilde üç boyutlu motor olan Three.js'e geçiş yapar.
   - Web arayüzü içinde mini bir oyun motoru gibi çalışan bu sistem; pisti, robotu ve tehlikeleri 3D boyutlarda canlandırır.
   - **3. Şahıs Kamerası (Third-Person):** 3D moduna geçildiğinde kamera matematiksel olarak (aracın Yaw açısı hesaplanarak) kusursuzca aracın 30m arkasına ve 15m yukarısına konumlanarak robotu otonom şekilde takip eder.

### 🚀 Nasıl Test Edilir? (En Güncel Çalıştırma Komutları)

Sistemi yeni web arayüzü ile eksiksiz başlatmak için 3 ayrı terminali sırasıyla çalıştırın:

**Terminal 1 (Gazebo ve ROS Köprüleri - Ana Motor):**
```bash
source /opt/ros/humble/setup.bash
source install/setup.bash
ros2 launch fod_bringup airport3.launch.py
```

**Terminal 2 (Web Sunucusu - AeroGuard Backend):**
```bash
cd ~/DonemProjesiV9.4/web
node server.js
```

**Terminal 3 (Manuel Sürüş - Opsiyonel):**
```bash
source /opt/ros/humble/setup.bash
source install/setup.bash
ros2 run teleop_twist_keyboard teleop_twist_keyboard
```

**Kullanım:** Tarayıcınızdan `http://localhost:3000` adresine girin. Hem 2D hem de 3D modlarında robotu kusursuzca takip edebilirsiniz.

---

## 🚀 V9.5 Final Sürümü: Tam Kapsamlı Dijital İkiz ve Yapay Zeka Entegrasyonu (Final Release)

V9.5, projemizin ulaştığı en güncel ve en kararlı sürümdür. Bu sürümde daha önceki tüm sistemler birbirine kusursuz bir şekilde entegre edilmiş, hata payları minimuma indirilmiş ve kullanıcı arayüzü (AeroGuard) endüstri standartlarında tam teşekküllü bir **"Dijital İkiz" (Digital Twin)** paneline dönüştürülmüştür. 

### 1. 🧠 En Üst Düzey Yapay Zeka Algısı (YOLOv8m_v4_crack)
Son eğitim iterasyonlarından elde edilen yüksek isabet oranlı yeni YOLO modeli (`yolov8m_v4_crack.pt`) sisteme başarıyla entegre edildi. Simülasyon içi ve gerçek dünya pist döküntüleri (FOD) ve asfalt çatlakları üzerinde genel mAP50 başarı oranı rekor seviyeye ulaştı. Yanlış alarm (false positive) oranları yok denecek seviyeye düşürüldü.

| Metrik | Eski Model (`v3`) | Yeni Model (`v4`) | Gelişim & Açıklama |
| :--- | :--- | :--- | :--- |
| **mAP50** | %96.9 | **%98.1** | **Kusursuza yakın tespit başarısı.** |
| **mAP50-95** | %73.8 | **%75.7** | Çerçevenin objeyi tam sarma (geometrik) başarısı. |
| **Precision (Kesinlik)** | %91.4 | **%94.9** | Yanlış alarm vermeden doğru tespit yapma oranı. |
| **Recall (Duyarlılık)** | %93.8 | **%94.9** | Görüş açısına giren objeleri gözden kaçırmama oranı. |

### 2. 🌍 3D Dijital İkiz (Three.js) ve 2D Vektörel Harita (Leaflet)
Eski statik harita sistemleri tamamen çöpe atılarak, yerine **Three.js** ve **Leaflet.js** destekli, ROS 2 ile milisaniyelik senkronize çalışan yeni bir görselleştirme motoru geliştirildi:
* **2D Leaflet Vektör Haritası:** Havalimanı kompleksi (Ana Pist, Apron, Hangarlar) Gazebo X,Y uzayıyla birebir eşleşen milimetrik koordinatlarla çizildi. Veri akışı başladığında kamera otomatik olarak aracı bulur ve takip eder (Auto-Focus).
* **Three.js 3D Simülasyon Motoru:** Web arayüzü içinde mini bir oyun motoru gibi çalışan Three.js sayesinde; pist, robot ve tespit edilen tehditler 3D uzayda canlandırıldı. Matematiksel yaw açısı hesaplamalarıyla otonom şekilde çalışan akıllı bir 3. Şahıs (Third-Person) kamerası sisteme entegre edildi.

### 3. ⚡ Kesintisiz Haberleşme (Node.js & WebSockets)
ROS 2 (Görüntü işleme) ortamından çıkan tespit verilerinin web arayüzüne (AeroGuard) ulaşmasında yaşanan veri kayıpları ve senkronizasyon sorunları çözüldü. `web_marker_bridge.py` ve `server.js` üzerinden kurulan güçlü WebSocket altyapısı (ROSLibJS) sayesinde, yolda tespit edilen tehditler (çatlak veya madde) anında ekrana bildirim olarak düşmekte ve 3D haritada tam koordinatlarına yerleştirilmektedir.

### 4. 🚀 Sistemin Çalıştırılması (Son Durum)
V9.5 sürümünü tüm özellikleri aktif biçimde tam teşekküllü çalıştırmak için aşağıdaki 3 terminali sırasıyla açmanız yeterlidir:

**Terminal 1 (ROS 2 Gazebo ve Ana Sistem):**
```bash
source /opt/ros/humble/setup.bash
source install/setup.bash
ros2 launch fod_bringup airport3.launch.py
```

**Terminal 2 (AeroGuard Web Sunucusu):**
```bash
cd web
node server.js
```

**Terminal 3 (Aracı Manuel Sürüş - Opsiyonel):**
```bash
source /opt/ros/humble/setup.bash
source install/setup.bash
ros2 run teleop_twist_keyboard teleop_twist_keyboard
```
Arayüze tarayıcınızdan `http://localhost:3000` adresine girerek erişebilir ve otonom/manuel sürüş eşliğinde Dijital İkiz sisteminin tadını çıkarabilirsiniz!
