# FOD Sistemi Analizi ve Tasarım Modelleme Raporu

**Ders:** Yazılım Gerçekleme, Test ve Bakım  
**Proje Adımı:** 1 - Sistem Analizi ve Tasarım Modelleme  
**Grup/Öğrenci:** [Abdullah Emir Kireçci]  

---

## 1. Giriş ve Proje Amacı
Bu rapor, havalimanı taksi yolları ve pistlerinde bulunan yabancı maddelerin (FOD) otonom olarak tespiti için geliştirilen ROS 2 tabanlı sistemin tasarım modellerini içermektedir. Projenin temel amacı, derin öğrenme (YOLOv8) ve sensör füzyonu kullanarak havacılık güvenliğini artırmaktır.

## 2. Gereksinim Seti (Requirements)
Sistem analizi sürecinde aşağıdaki temel fonksiyonel gereksinimler belirlenmiştir:

*   **FR-1: FOD Algılama (AI Perception):** Sistem, RGB kamera verisinden nesnelerin varlığını ve sınıfını YOLOv8 ile tespit etmelidir.
*   **FR-2: Konumlandırma (LiDAR Fusion):** Tespit edilen nesnenin robota olan uzaklığı, LiDAR verisi ile açısal olarak eşleştirilmelidir.
*   **FR-3: Dijital İkiz (Digital Twin):** Tespit edilen nesneler ve robotun anlık konumu web tabanlı bir harita üzerinde görselleştirilmelidir.
*   **FR-4: Veri Seti Motoru (Dataset Engine):** Algılanan nesneler, yeniden eğitim için otomatik olarak etiketlenerek yerel sisteme kaydedilmelidir.
*   **FR-5: Yakınlık Uyarısı (Proximity Warning):** Robot ile nesne arasındaki mesafe 5 metrenin altına düştüğünde sistem görsel bir uyarı vermelidir.
*   **FR-6: Sistem Senkronizasyonu:** Tüm sensör ve TF (Transform) verileri Gazebo simülasyon saati (`/clock`) ile milisaniye hassasiyetinde senkronize çalışmalıdır.

---

## 3. Sekans Diyagramları (Sequence Diagrams)

### 3.1. FR-1 & FR-2: Nesne Algılama ve Konumlandırma
```plantuml
@startuml
skinparam style strictuml
actor "Gazebo Fortress" as GZ
participant "ros_gz_bridge" as Bridge
participant "FusionNode" as FN
participant "YOLOv8" as YOLO
participant "LaserScan" as Scan

GZ -> Bridge : /camera (Image)
Bridge -> FN : on_image(msg)
activate FN
FN -> YOLO : predict(bgr)
activate YOLO
YOLO --> FN : results (centers, labels)
deactivate YOLO

FN -> FN : detect_box_center(bgr)
FN -> Scan : Subscription (latest_scan)
Scan --> FN : LaserScan message

FN -> FN : bearing_to_range(bearing, scan)
note right: Açı ve mesafe füzyonu
FN -> FN : enu_to_gps(x, y)
FN -> ROS : publish(/fod/gps)
FN -> ROS : publish(/fod/marker)
deactivate FN
@enduml
```

### 3.2. FR-4: Otonom Veri Seti Üretim Süreci
```plantuml
@startuml
skinparam style strictuml
participant "FusionNode" as FN
database "Filesystem" as FS

FN -> FN : on_image()
FN -> FN : detect_box_center()
alt labels detected AND timer >= 1.0s
    FN -> FS : cv2.imwrite("frame_{t}.jpg")
    FN -> FS : open("frame_{t}.txt").write(labels)
    note right: YOLO Format: cls, cx, cy, w, h
else
    FN -> FN : Skip saving
end
@enduml
```

### 3.3. FR-3: Dijital İkiz ve Web Görselleştirme
```plantuml
@startuml
skinparam style strictuml
participant "FusionNode" as FN
participant "WebMarkerBridge" as WMB
participant "Gazebo (Odometry)" as Odom
actor "Web UI (Leaflet)" as Web

FN -> WMB : publish(/fod/xy)
activate WMB
Odom -> WMB : odom_callback(msg)
WMB -> WMB : robot_yaw_calculation()
WMB -> WMB : absolute_coordinate_transformation()
WMB -> Web : publish(/web/fod_marker)
deactivate WMB
Web -> Web : L.marker().addTo(map)
@enduml
```

### 3.4. FR-5: Yakınlık Uyarısı (Proximity Warning)
```plantuml
@startuml
skinparam style strictuml
actor "Web Dashboard" as Web
participant "WebMarkerBridge" as WMB

WMB -> Web : publish(/web/fod_marker)
activate Web
Web -> Web : calculate_distance(robot_pos, fod_pos)
alt distance < 5.0m
    Web -> Web : show_warning_panel("CRITICAL_PROXIMITY")
else
    Web -> Web : hide_warning_panel()
end
deactivate Web
@enduml
```

### 3.5. FR-6: Sistem Başlatma ve TF Senkronizasyonu
```plantuml
@startuml
skinparam style strictuml
participant "Launch Script" as L
participant "Gazebo Sim" as GZ
participant "ros_gz_bridge" as Bridge
participant "OdomTfBroadcaster" as TF

L -> GZ : Execute (ign gazebo)
L -> Bridge : Parameter Bridge (use_sim_time=True)
GZ -> Bridge : /clock (Gazebo Standard Clock)
Bridge -> TF : odom_callback(msg)
activate TF
TF -> TF : t.header.stamp = msg.header.stamp
TF -> ROS : sendTransform(odom -> chassis)
deactivate TF
@enduml
```

---

## 4. Bütünsel Sınıf Diyagramı (Holistic Class Diagram)

Sekans diyagramlarında kullanılan tüm metodlar ve sınıflar arasındaki ilişkiler aşağıda gösterilmiştir.

```plantuml
@startuml
skinparam classAttributeIconSize 0

class FusionNode {
    - model: YOLO
    - latest_scan: LaserScan
    - bridge: CvBridge
    - fx, cx: float
    + on_image(msg: Image)
    + on_scan(msg: LaserScan)
    + detect_box_center(bgr: Mat): (centers: List, labels: List)
    + bearing_to_range(bearing: float, scan: LaserScan): float
    + enu_to_gps(x: float, y: float): (lat, lon)
}

class WebMarkerBridge {
    - robot_x, robot_y, robot_yaw: float
    - published_fods: List<(x,y,id)>
    + odom_callback(msg: Odometry)
    + fod_xy_callback(msg: Point)
    + publish_all_fods()
}

class OdomTfBroadcaster {
    - tf_broadcaster: TransformBroadcaster
    + odom_callback(msg: Odometry)
}

class YOLO {
    + predict(bgr: Mat, conf: float)
}

interface "Web Dashboard" as WebUI {
    + update_map(pos: Point)
    + show_warning(type: String)
}

' İlişkiler (Metod uyumu garantilidir)
FusionNode "1" *-- "1" YOLO : Composition
WebMarkerBridge "1" o-- "*" Point : Stores (History)
OdomTfBroadcaster ..> WebMarkerBridge : Consistency (via TF)
FusionNode ..> WebMarkerBridge : Data Flow (Point)
WebMarkerBridge ..> WebUI : WebSocket (roslibjs)

note bottom of FusionNode : FR-1, FR-2, FR-4'ü karşılar.
note bottom of WebMarkerBridge : FR-3, FR-5'i karşılar.
@enduml
```

---

## 5. Tasarım Analizi ve Bakım Planı

### 5.1. İlişki ve Çokluk Değerleri
*   **FusionNode - YOLO (1:1):** Nesne algılama motoru, düğümün yaşam döngüsüyle sınırlıdır (Composition).
*   **WebMarkerBridge - Point (1:*):** Bir köprü düğümü, harita üzerinde birden fazla tespit edilmiş nesneyi (Aggregated) saklayabilir ve yayınlayabilir.
*   **Fizik Motoru (Fake Ackermann):** Sürüş mekanizması, ön tekerleklerin sürtünmesiz (`0.0 mu`) ve arka tekerleklerin tahrikli olmasıyla tasarlanmıştır. Bu tasarım kararı, bakım sürecinde karmaşık diferansiyel denklemler yerine basit geometrik dönüşümlerin kullanılmasını sağlar.

### 5.2. Teknik Standartlar
*   **Görüntüleme:** Ogre2 motoru için STL mesh normalizasyonu kullanılmıştır.
*   **Zaman:** Tüm sensor verileri simülasyon saati (`use_sim_time`) ile mühürlenmiştir.

---

**Teslimat Notu:** Bu rapor, Times New Roman 12 punto ve 1.5 satır aralığı standartlarına uygun olarak taslak edilmiştir. PDF çıktısı için Markdown'un uygun stilde dönüştürülmesi önerilir.
