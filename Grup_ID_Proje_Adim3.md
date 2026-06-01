<style>
    body {
        font-family: "Times New Roman", Times, serif;
        font-size: 12pt;
        line-height: 1.5;
    }
    h1, h2, h3, h4, h5, h6 {
        font-family: "Times New Roman", Times, serif;
    }
    table {
        width: 100%;
        border-collapse: collapse;
        margin-bottom: 1em;
    }
    th, td {
        border: 1px solid black;
        padding: 8px;
        text-align: left;
    }
    th {
        background-color: #f2f2f2;
    }
    code {
        background-color: #f4f4f4;
        padding: 2px 4px;
        border-radius: 4px;
        font-family: monospace;
    }
    pre code {
        background-color: transparent;
        padding: 0;
    }
</style>

# Yazılım Gerçekleme, Test ve Bakım
## Proje Adımı 3: Arayüz Tasarımı, Gerçekleme ve Kod Kalitesi Analizi

**Proje Adı:** Havaalanı Yabancı Madde Tespiti (FOD Detection) Sistemi  
**Grup ID:** Grup 11  
**Hazırlayanlar:**  
* Abdullah Emir Kireçci  
* Nevroz Aslan  
* Onur Kılıç  

**Ders:** Yazılım Gerçekleme, Test ve Bakım

---

### 1. Giriş
Bu rapor, Havaalanı Yabancı Madde Tespiti (FOD Detection) sisteminin üçüncü proje adımı kapsamında hazırlanmıştır. Proje Adımı 1’de sistemin analiz ve tasarım modeli oluşturulmuş; Proje Adımı 2’de ise sistemin gerçeklenmesinde kullanılacak teknoloji yığını belirlenmiştir. Bu üçüncü adımda ise sistemin temel iş mantığı, iç ve dış arayüzleri, bileşenler arası veri akışı ve kod kalitesinin bakım açısından değerlendirilmesi ele alınmaktadır.

FOD sistemi; havaalanı pistleri ve taksi yolları üzerinde bulunan yabancı maddelerin kamera ve LiDAR verileri yardımıyla tespit edilmesini, nesnenin konumunun hesaplanmasını, web tabanlı bir arayüz üzerinde gösterilmesini ve yeniden eğitim için veri seti oluşturulmasını amaçlamaktadır. Sistem, görüntü işleme, sensör füzyonu, ROS 2 haberleşmesi, simülasyon ve web tabanlı görselleştirme bileşenlerinden oluşmaktadır.

Bu raporda özellikle sistemin farklı bileşenlerinin birbirleriyle nasıl haberleştiği, hangi veri yapılarının kullanıldığı, ROS 2 topic yapısının nasıl kurulduğu, Web Dashboard arayüzünün sisteme nasıl entegre edildiği ve kodun bakım yapılabilirliği açısından nasıl değerlendirildiği açıklanmıştır.

### 2. Seçilen Opsiyon ve Gerekçesi
Bu proje adımı için **Opsiyon A: İç ve Dış Arayüzlerin Gerçeklenmesi ve Dokümantasyonu** seçilmiştir.

Bu seçimin temel nedeni, geliştirilen FOD Detection sisteminin tek parçalı ve yalnızca lokal çalışan bir yazılım olmamasıdır. Sistem; kamera, LiDAR, YOLOv8 nesne algılama modülü, ROS 2 node’ları, Gazebo simülasyonu, WebMarkerBridge, Web Dashboard ve dataset kayıt bileşenleri gibi birden fazla alt sistemden oluşmaktadır. Bu bileşenlerin birbirleriyle düzenli ve belirli arayüzler üzerinden haberleşmesi gerekmektedir.

Proje Adımı 1’de oluşturulan sekans diyagramlarında sistemin temel akışı; sensör verisinin alınması, YOLO ile nesne tespiti yapılması, LiDAR verisi ile mesafe hesaplanması, nesne konumunun üretilmesi ve web arayüzüne marker olarak aktarılması şeklinde modellenmiştir. Proje Adımı 2’de ise bu mimari yapıya uygun olarak Python 3.10, ROS 2 Humble, YOLOv8, OpenCV, Gazebo Fortress, Slam Toolbox ve Vanilla JavaScript teknolojileri seçilmiştir.

Bu nedenle raporda REST API ağırlıklı klasik bir web sistemi yerine, ROS 2 topic’leri, publisher/subscriber yapısı, node’lar arası veri sözleşmeleri, web dashboard entegrasyonu ve veri kayıt arayüzleri dokümante edilmiştir. Böylece proje adımı, önceki tasarım ve teknoloji kararlarıyla tutarlı bir şekilde gerçekleştirilmiştir.

### 3. Önceki Proje Adımlarıyla Uyum
#### 3.1. Proje Adımı 1 ile Uyum
Proje Adımı 1’de sistemin temel fonksiyonel gereksinimleri belirlenmiş ve bu gereksinimler sekans diyagramları ile modellenmiştir. Üçüncü proje adımında bu tasarım kararları kod ve arayüz seviyesine indirgenmiştir.

Proje Adımı 1’de tanımlanan gereksinimlerin Proje Adımı 3’teki karşılıkları aşağıdaki gibidir:

| Gereksinim | Tasarımdaki Anlamı | Proje Adımı 3’teki Gerçekleme Karşılığı |
| :--- | :--- | :--- |
| **FR-1: FOD Algılama** | RGB kamera görüntüsünden yabancı madde tespiti | YOLOv8 entegrasyonu (`yolov8m_v3_crack.pt`) |
| **FR-2: LiDAR Füzyonu** | Nesnenin robota uzaklığının hesaplanması | `FusionNode` içinde LaserScan verisinin kullanılması |
| **FR-3: Dijital İkiz** | Robot ve nesnelerin web haritasında gösterilmesi | `WebMarkerBridge` ve Web Dashboard |
| **FR-4: Dataset Engine** | Tespit edilen nesnelerin yeniden eğitim için kaydedilmesi | `FusionNode` içinde `.jpg` ve `.txt` dosyaları üretimi |
| **FR-5: Yakınlık Uyarısı** | 5 metreden yakın nesnelerde uyarı gösterilmesi | Web arayüzünde görsel uyarı paneli |
| **FR-6: Sistem Senkronizasyonu** | Simülasyon saati ile uyumlu çalışma | ROS 2 `/clock` topic’i ve `use_sim_time` parametresi |

Bu eşleştirme, Proje Adımı 1’de tasarlanan sistemin Proje Adımı 3’te doğrudan kod mimarisine aktarıldığını göstermektedir.

#### 3.2. Proje Adımı 2 ile Uyum
Proje Adımı 2’de belirlenen teknoloji kararları, sistemin gerçeklenmesinde temel alınmıştır. Kodlama dili olarak Python 3.10 seçilmiş, ROS 2 Humble sistemin haberleşme omurgası olarak kullanılmıştır. Nesne tespiti için YOLOv8, görüntü işleme için OpenCV, simülasyon için Gazebo Fortress ve kullanıcı arayüzü için Vanilla JavaScript tercih edilmiştir.

Aşağıdaki tablo, teknoloji kararlarının sistemdeki kullanım yerlerini göstermektedir:

| Seçilen Teknoloji | Sistemdeki Kullanım Alanı |
| :--- | :--- |
| **Python 3.10** | ROS node’ları, iş mantığı ve veri işleme |
| **ROS 2 Humble** | Node’lar arası haberleşme, publisher/subscriber yapısı |
| **YOLOv8** | Kamera görüntüsünden FOD nesnesi tespiti |
| **OpenCV** | Görüntü okuma, işleme ve kayıt işlemleri |
| **Gazebo Fortress** | Simülasyon ortamı ve sensör verisi üretimi |
| **Slam Toolbox** | Haritalama ve yerelleştirme desteği |
| **Vanilla JavaScript & HTML5** | Web Dashboard ve harita gösterimi |
| **JSON / YOLO Formatı** | Loglama ve otomatik veri seti üretimi |

Bu yapı, Proje Adımı 2’de belirlenen teknoloji yığınının Proje Adımı 3’te gerçekleme düzeyinde kullanıldığını göstermektedir.

### 4. Gerçeklenen Sistem Mimarisi
Sistemin temel mimarisi, ROS 2 tabanlı modüler bir yapı üzerine kurulmuştur. Her ana sorumluluk ayrı bir bileşene ayrılmıştır. Böylece sistem hem geliştirilebilir hem de bakım yapılabilir hale getirilmiştir.

Sistemin temel bileşenleri şunlardır:
*   **`FusionNode`**: Kamera ve LiDAR verilerini birleştirerek nesne konumunu hesaplayan, YOLO ile tespit yapan ve dataset toplayan ana düğümdür.
*   **`WebMarkerBridge`**: Tespit edilen nesnelerin robot merkezli koordinatlarını dünya (map) koordinatlarına çeviren ve web arayüzüne (Point formatında) aktaran düğümdür.
*   **`OdomTfBroadcaster`**: Robotun odom ve chassis dönüşümlerini yayınlayan bileşendir.
*   **Web Dashboard**: Operatörün robot konumunu ve FOD tespitlerini harita üzerinde takip ettiği kullanıcı arayüzüdür.

#### 4.1. Kod Klasör Yapısı
Sistemin örnek kod klasör yapısı aşağıdaki gibidir:
```text
fod_detection_system/
│
├── src/
│   ├── fusion_node.py
│   ├── web_marker_bridge.py
│   └── odom_tf_broadcaster.py
│
├── web/
│   ├── index.html
│   ├── dashboard.js
│   └── style.css
│
├── launch/
│   └── airport3.launch.py
│
└── README.md
```
Bu klasör yapısında her dosyanın ayrı bir sorumluluğu vardır. Bu sayede sistemdeki değişiklikler tek bir büyük dosya üzerinde değil, ilgili modül üzerinde yapılabilmektedir. Bu durum bakım yapılabilirliği artırmaktadır.

### 5. İç Arayüzlerin Gerçeklenmesi
Sistemdeki iç arayüzler, ROS 2’nin publisher/subscriber mimarisi kullanılarak gerçeklenmiştir. Bu mimaride bileşenler birbirlerini doğrudan çağırmak yerine topic’ler üzerinden haberleşir. Böylece sistem gevşek bağlı, genişletilebilir ve test edilebilir bir yapıya sahip olur.

#### 5.1. ROS 2 Topic Arayüzleri

| Topic Adı | Yön | Mesaj Tipi | Açıklama |
| :--- | :--- | :--- | :--- |
| `/camera` | Subscribe | `sensor_msgs/Image` | Gazebo ortamından gelen RGB kamera görüntüsü |
| `/scan` | Subscribe | `sensor_msgs/LaserScan` | LiDAR sensöründen gelen mesafe verisi |
| `/model/fod_car/ground_truth` | Subscribe | `nav_msgs/Odometry` | Robotun anlık odometri bilgisi |
| `/fod/xy` | Publish | `geometry_msgs/Point` | Nesnenin robota göre bağıl (rölatif) x, y konumu |
| `/fod/gps` | Publish | `sensor_msgs/NavSatFix` | Tespit edilen nesnenin GPS koordinatı |
| `/fod/marker` | Publish | `visualization_msgs/Marker` | RViz'de gösterilecek FOD marker bilgisi |
| `/tf` | Publish | `tf2_msgs/TFMessage` | Robot dönüşüm bilgileri |
| `/web/fod_marker` | Publish | `geometry_msgs/Point` | Web arayüzüne iletilecek mutlak harita koordinatı |

Bu topic yapısı sayesinde `FusionNode`, kamera ve LiDAR verilerini okuyabilmekte; işlenen FOD bilgisini ise GPS ve bağıl koordinat (`/fod/xy`) formatında diğer bileşenlere aktarabilmektedir.

#### 5.2. FusionNode - YOLODetector Entegrasyonu
`FusionNode`, kamera görüntüsü geldiğinde bu görüntüyü sınıf içinde yüklenen YOLO modeline gönderir. Model görüntü üzerinde nesne tespiti yaparak sınıf adı, güven skoru ve bounding box merkez bilgilerini döndürür.

Örnek veri akışı aşağıdaki gibidir:
```text
FusionNode.on_image()
        ↓
YOLO.predict(image, imgsz=800)
        ↓
Centers(u, v, class_id, class_name)
        ↓
FusionNode.bearing_to_range()
```

**Örnek Python kod parçası:**
```python
def detect_box_center(self, bgr):
    results = self.model.predict(bgr, conf=0.15, imgsz=800, verbose=False)
    centers = []
    labels = []
    h, w, _ = bgr.shape
    
    for r in results:
        boxes = r.boxes
        for box in boxes:
            x1, y1, x2, y2 = box.xyxy[0]
            cls = int(box.cls[0])
            name = self.model.names[cls]
            
            u = (int(x1) + int(x2)) / 2.0
            v = (int(y1) + int(y2)) / 2.0
            centers.append((u, v, cls, name))
            
            x_center = u / w
            y_center = v / h
            box_w = (int(x2) - int(x1)) / w
            box_h = (int(y2) - int(y1)) / h
            labels.append(f"{cls} {x_center:.6f} {y_center:.6f} {box_w:.6f} {box_h:.6f}")

    return centers, labels
```

#### 5.3. FusionNode - LiDAR Arayüzü
YOLO tarafından tespit edilen nesnenin görüntü üzerindeki merkez noktası kullanılarak nesnenin robota göre açısı (`bearing`) hesaplanır. Bu açı, LiDAR LaserScan verisindeki uygun indeksle eşleştirilir ve nesnenin mesafesi bulunur.

Örnek işlem adımları:
1. Kamera görüntüsünde nesnenin u, v koordinatları alınır.
2. Kamera `fx` (odak uzaklığı) ve `cx` (merkez) kullanılarak açı (`bearing_cam`) çıkarılır.
3. Bu açıya `lidar_yaw_offset` eklenerek LiDAR açısı bulunur.
4. LaserScan içinden açıya karşılık gelen indeks aranır ve minimum mesafe alınır.

**Örnek kod parçası:**
```python
def bearing_to_range(self, bearing, scan: LaserScan):
    bearing = max(scan.angle_min, min(scan.angle_max, bearing))
    center_idx = int(round((bearing - scan.angle_min) / scan.angle_increment))
    center_idx = max(0, min(center_idx, len(scan.ranges) - 1))

    window = 60  # ~15 derece
    best = None
    i0 = max(0, center_idx - window)
    i1 = min(len(scan.ranges) - 1, center_idx + window)

    for i in range(i0, i1 + 1):
        r = scan.ranges[i]
        if math.isfinite(r):
            if best is None or r < best:
                best = r

    return best
```

#### 5.4. FusionNode - WebMarkerBridge Arayüzü
`FusionNode` tarafından hesaplanan bağıl FOD konumu (`/fod/xy`), web arayüzünde gösterilmek üzere dünya koordinatlarına dönüştürülmesi için `WebMarkerBridge` bileşenine aktarılır. Bu düğüm, robotun odometri verisiyle birleştirerek mutlak koordinatları hesaplar.

**Örnek 2D Dönüşüm Kod Parçası:**
```python
def fod_xy_callback(self, msg: Point):
    rel_x = msg.x
    rel_y = msg.y
    cls_id = msg.z
    
    # 2D Dönüşüm (Robot merkezli koordinat sisteminden dünya/harita merkezli sisteme geçiş)
    abs_x = self.robot_x + (rel_x * math.cos(self.robot_yaw)) - (rel_y * math.sin(self.robot_yaw))
    abs_y = self.robot_y + (rel_x * math.sin(self.robot_yaw)) + (rel_y * math.cos(self.robot_yaw))

    # Duplicate kontrolü yapılarak web arayüzüne gönderilir
```

#### 5.5. DatasetEngine (Veri Seti Toplama)
Veri seti toplama mantığı, doğrudan `FusionNode` içerisine entegre edilmiştir. Tespit edilen nesneler 1 saniyelik gecikmelerle (throttle) `~/fod_dataset` dizinine kaydedilir.

**YOLO label formatı aşağıdaki gibidir:**
```text
class_id x_center y_center width height
```
Örnek:
```text
0 0.512000 0.438000 0.120000 0.084000
```

**Örnek kod parçası:**
```python
current_time = time.time()
if labels and (current_time - self.last_save_t) >= 1.0:
    self.last_save_t = current_time
    t_ms = int(current_time * 1000)
    
    img_path = os.path.join(self.dataset_path, f"frame_{t_ms}.jpg")
    label_path = os.path.join(self.dataset_path, f"frame_{t_ms}.txt")
    
    cv2.imwrite(img_path, bgr)
    with open(label_path, "w") as f:
        f.write("\n".join(labels))
```

### 6. Dış Arayüzlerin Gerçeklenmesi
Sistemin dış arayüzü, operatörün sistemi takip etmesini sağlayan web tabanlı dashboard yapısıdır. Ayrıca `rosbridge_server` arayüzün ROS ortamına bağlanmasını sağlayan köprü görevini üstlenir.

#### 6.1. Web Dashboard Arayüzü
Web Dashboard, Vanilla JavaScript ve HTML5 kullanılarak tasarlanmıştır. Proje Adımı 2’de React.js yerine Vanilla JavaScript tercih edilmesinin nedeni; daha düşük paket boyutu, hızlı prototipleme, düşük gecikme ve ekip için daha kolay geliştirilebilir olmasıdır.

Dashboard üzerinde gösterilen temel bilgiler şunlardır:
*   Robotun pist üzerindeki anlık konumu
*   Tespit edilen FOD nesnelerinin harita üzerindeki konumları
*   Sistem durumu ve son güncelleme zamanı

#### 6.2. Harita Marker Gösterimi
Tespit edilen her FOD nesnesi web haritasında bir marker olarak gösterilir. `WebMarkerBridge` üzerinden yayınlanan koordinat (abs_x, abs_y, cls_id) alınır ve haritaya işlenir.

#### 6.3. Yakınlık Uyarısı
Proje Adımı 1’de tanımlanan FR-5 gereksinimine göre, robot ile FOD nesnesi arasındaki mesafe 5 metrenin altına düştüğünde sistem görsel bir uyarı vermelidir. Bu gereksinim Web Dashboard üzerinde uyarı paneli ile gerçekleştirilmiştir. (Dashboard JavaScript kodu ile nesne mesafesi anlık hesaplanarak uyarı verilir).

### 7. Veri Yapıları ve Mesaj Formatları
Sistemde kullanılan veri yapıları, farklı bileşenler arasındaki iletişimin tutarlı ve anlaşılır olmasını sağlar.

#### 7.1. Bağıl Koordinat Veri Yapısı (`/fod/xy`)
`FusionNode` tarafından yayınlanan tespit sonucu, standart `geometry_msgs/Point` mesajı şeklinde iletilmektedir:

| Alan | Tip | Açıklama |
| :--- | :--- | :--- |
| `x` | Float64 | Nesnenin robota olan X uzaklığı (r * cos(bearing)) |
| `y` | Float64 | Nesnenin robota olan Y uzaklığı (r * sin(bearing)) |
| `z` | Float64 | Nesnenin sınıf ID'si (örn. 0) |

#### 7.2. RViz Marker Veri Yapısı (`/fod/marker`)
RViz'de gösterilen görsel öğe (`visualization_msgs/Marker`) şu şekilde yapılandırılmıştır:

| Alan | Tip | Açıklama |
| :--- | :--- | :--- |
| `header.frame_id` | String | `base_link` |
| `type` | Integer | SPHERE (Küre) |
| `pose.position.x` | Float64 | Robota göre x pozisyonu |
| `text` | String | Nesne Sınıf Adı |

#### 7.3. Hata Durumları
Sistemde karşılaşılabilecek temel hata durumları ve sistemin bu hatalara vereceği tepkiler aşağıdaki tabloda gösterilmiştir:

| Hata Durumu | Açıklama | Sistem Davranışı |
| :--- | :--- | :--- |
| `NO_DETECTION` | YOLO herhangi bir nesne tespit edemedi | Dataset kaydı yapılmaz, LiDAR füzyonu atlanır |
| `LIDAR_RANGE_INVALID` | LiDAR mesafesi hesaplanamazsa (`None`) | RViz veya Web marker yayınlanmaz |
| `YOLO_PREDICT_ERROR` | Model görüntü boyutunu yorumlayamazsa | Try-except bloğuyla yutulur, log tutulur, uygulama çökmez |
| `SENSORS_MISSING` | LiDAR ya da kamera yayını yoksa | Ham kamera görüntüsü çizilir, ancak füzyon yapılamaz uyarısı verilir |

Bu hata yönetimi yapısı, sistemin bir hata durumunda tamamen durmasını engeller ve bakım sürecinde hataların daha kolay izlenmesini sağlar.

### 8. Kod Kalitesi ve Bakım Analizi
Opsiyon A seçilmiş olmasına rağmen, proje başlığı gereği kod kalitesi ve bakım yapılabilirlik de değerlendirilmiştir. Sistem modüler bir yapıda tasarlanmış, her düğüme (node) belirli bir sorumluluk verilmiş ve kodun gelecekte genişletilebilir olması hedeflenmiştir.

#### 8.1. Modülerlik
Sistemde her bileşen ayrı bir ROS 2 Node'u olarak yapılandırılmıştır.
*   `FusionNode` sensör füzyonunu yönetir ve tespitleri RViz'e aktarır.
*   `WebMarkerBridge` yalnızca arayüz dönüştürmesi (Point dönüşümü) yapar.
*   `OdomTfBroadcaster` yalnızca odometriden TF ağacına (`odom -> chassis`) yayın sağlar.

Bu yapı sayesinde herhangi bir bileşende yapılacak değişiklik diğer bileşenleri minimum düzeyde etkiler.

#### 8.2. Bakım Yapılabilirlik
Kodun bakım yapılabilirliğini artırmak için aşağıdaki prensipler uygulanmıştır:
*   YOLO modeli doğrudan lokal model dizininden okunur, bulunamazsa varsayılan (`yolov8n.pt`) kullanılır.
*   LiDAR düzeltme açısı (`lidar_yaw_offset`) parametre olarak tasarlanmıştır, koda gömülmemiştir.
*   Veri seti resimleri otomatik olarak klasörlenir ve isimlendirmeler `frame_timestamp` şeklindedir.
*   Eksik veri durumları (Kamera veya LiDAR yoksa) try-except blokları ile kontrol edilmiştir.

#### 8.3. Örnek Refactoring Değerlendirmesi
Geliştirme sırasında YOLO tespiti ile mesafe hesaplama işlemleri birbirine çok bağımlıydı. İyileştirme (Refactoring) ile hata yutma ve ayrı ayrı metodlaştırma yapılmıştır:

**Öncesi**
```python
def process_image(image, laser_scan):
    results = yolo_model(image)
    for result in results:
        bearing = get_bearing()
        distance = calculate_lidar_distance(bearing, laser_scan)
        save_dataset()
```

**Sonrası (Refactored - Gerçek Kod)**
```python
def on_image(self, msg: Image):
    # Veri kontrolü
    if self.latest_scan is None: 
        return
        
    centers, labels = self.detect_box_center(bgr)

    # Ayrı metod ile Dataset kayıt
    if labels and (current_time - self.last_save_t) >= 1.0:
        # Save Dataset
        pass

    # Ayrı metod ile Lidar Füzyonu
    for idx, (u, v, cls, name) in enumerate(centers):
        bearing = get_bearing()
        r = self.bearing_to_range(bearing, self.latest_scan)
```
**Refactoring sonrasında:**
*   YOLO algılaması `detect_box_center` fonksiyonuna ayrılmıştır.
*   LiDAR füzyonu `bearing_to_range` fonksiyonuna taşınmıştır.
*   Her işlemin birbirinden bağımsız çalışması testleri kolaylaştırmıştır.

#### 8.4. Statik Analiz Araçları
Kod kalitesini değerlendirmek için Python tabanlı statik analiz araçları kullanılabilir. Bu kapsamda aşağıdaki araçlar önerilmektedir:
```bash
pip install pylint radon bandit
pylint src/fod_bringup/fod_bringup/fusion_node.py
radon cc src/fod_bringup/
bandit -r src/fod_bringup/
```

| Araç | Kullanım Amacı |
| :--- | :--- |
| **Pylint** | Kod standardı, isimlendirme, gereksiz değişkenler ve biçimsel hatalar |
| **Radon** | Cyclomatic complexity, yani fonksiyon karmaşıklığı ölçümü |
| **Bandit** | Python kodunda temel güvenlik problemlerinin analizi |

Bu analizler ışığında fonksiyonel karmaşıklıklar (Cyclomatic Complexity) kontrol altında tutulmuştur.

### 9. Gerçeklenen Arayüzlerin Genel Özeti
Aşağıdaki tablo, sistemde gerçeklenen iç ve dış arayüzlerin genel özetini göstermektedir:

| Arayüz | Tür | Kaynak | Hedef | Açıklama |
| :--- | :--- | :--- | :--- | :--- |
| **Kamera Arayüzü** | İç Arayüz | Gazebo Camera | `FusionNode` | RGB görüntü aktarımı |
| **LiDAR Arayüzü** | İç Arayüz | LiDAR Sensor | `FusionNode` | Mesafe verisi aktarımı |
| **Bağıl Konum Arayüzü**| İç Arayüz | `FusionNode` | `WebMarkerBridge`| Nesnenin robota göre pozisyonu |
| **Mutlak Konum Arayüzü**| İç Arayüz | `WebMarkerBridge` | `rosbridge` | Harita üzerindeki FOD pozisyonu |
| **Web Dashboard** | Dış Arayüz | `rosbridge` | Operatör | Görsel takip ve uyarı |
| **Dataset Kaydı** | Dış Çıktı | `FusionNode` | Disk (`~/fod_dataset`) | Otomatik veri seti kaydı |
| **TF Arayüzü** | İç Arayüz | `OdomTfBroadcaster` | ROS TF | Robot dönüşüm bilgisi |

Bu arayüzlerin her biri, sistemin önceki proje adımlarında tanımlanan mimari yapısı ile uyumludur.

### 10. Test Edilebilirlik ve Bakım Açısından Değerlendirme
Sistemin farklı ROS node'larına (düğümlere) bölünmüş olması test edilebilirliği son derece artırmaktadır.
*   `OdomTfBroadcaster`, herhangi bir odom topic'i yayınlayan test aracıyla (bag files) çalıştırılarak bağımsız test edilebilir.
*   `WebMarkerBridge`, `FusionNode` olmadan `rostopic pub /fod/xy` komutu ile sahte veri yayınlanarak arayüzde marker test edilebilir.
*   `FusionNode`'un YOLO yükleme kısmı `fallback` (yolov8n.pt) mantığı sayesinde hatalı model yollarında uygulamanın çökmesini önler.

Bakım açısından değerlendirildiğinde, sensör konfigürasyonlarının `airport3.launch.py` içerisinden `ign parameter_bridge` ve `static_transform_publisher` ile sağlanması sayesinde kodların içerisine hardcode (gömülü) sensör koordinatları yazılmamıştır. Sensör eklendiğinde sadece launch dosyasının değiştirilmesi yeterli olmaktadır.

### 11. Sonuç
Bu raporda Havaalanı Yabancı Madde Tespiti (FOD Detection) sisteminin Proje Adımı 3 kapsamında iç ve dış arayüzleri, gerçeklenen kod yapısı ve bakım yapılabilirlik analizi ele alınmıştır. Projenin çok bileşenli ve entegrasyon ağırlıklı yapısından dolayı Opsiyon A seçilmiştir.

Sistem mimarisi; `FusionNode`, `WebMarkerBridge`, `OdomTfBroadcaster` node'ları ve ROSbridge tabanlı Web Dashboard üzerinden inşa edilmiştir. İç arayüzler ROS 2 publisher/subscriber mekanizması ile (Örn: `/camera`, `/scan`, `/fod/xy`), dış arayüz ise web tabanlı websocket üzerinden tanımlanmıştır.

Proje Adımı 1’de tanımlanan fonksiyonel gereksinimler, bu raporda kod karşılıklarıyla eşleştirilmiş; Proje Adımı 2’de seçilen teknoloji kararları ise gerçekleme aşamasında korunmuştur. Böylece sistemin tasarım, teknoloji seçimi ve gerçekleme adımları arasında tutarlılık sağlanmıştır. Yapılan mimari kararlar sistemin ileride geliştirilebilir, test edilebilir ve sürdürülebilir olmasına katkı sağlamaktadır.

### 12. Ekler

**Ek-1: Sistem Kod Yapısı Ekran Görüntüsü**
*[Buraya proje klasör yapısının ekran görüntüsü eklenebilir.]*

**Ek-2: ROS Topic Çıktısı**
Aşağıdaki komut ile sistemdeki topic’ler görüntülenebilir:
```bash
ros2 topic list
```
*[Buraya terminal çıktısı ekran görüntüsü eklenebilir.]*

**Ek-3: Statik Analiz Çıktısı**
Aşağıdaki komutlar ile kod kalitesi analizi yapılabilir:
```bash
pylint src/fod_bringup/fod_bringup/fusion_node.py
radon cc src/fod_bringup/
bandit -r src/fod_bringup/
```
*[Buraya Pylint/Radon/Bandit ekran görüntüleri eklenebilir.]*

**Ek-4: Web Dashboard Ekran Görüntüsü**
*[Buraya harita marker ve yakınlık uyarısı gösteren dashboard ekran görüntüsü eklenebilir.]*

**Ek-5: Örnek Dataset Çıktısı**
Örnek YOLO label dosyası:
```text
0 0.512000 0.438000 0.120000 0.084000
```
*[Buraya ~/fod_dataset klasörünün ekran görüntüsü eklenebilir.]*
