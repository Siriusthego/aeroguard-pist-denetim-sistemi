#!/usr/bin/env python3
import os
import time
import math
import rclpy
from rclpy.node import Node
from ament_index_python.packages import get_package_share_directory

from sensor_msgs.msg import NavSatFix
from sensor_msgs.msg import Image, CameraInfo, LaserScan
from std_msgs.msg import Float64
from geometry_msgs.msg import Point
from visualization_msgs.msg import Marker

from rclpy.qos import qos_profile_sensor_data
from cv_bridge import CvBridge
import cv2
import numpy as np
from ultralytics import YOLO


class FusionNode(Node):
    def __init__(self):
        super().__init__('fusion_node')

        # --- LiDAR yaw offset param (camera bearing -> lidar bearing düzeltmesi) ---
        self.declare_parameter("lidar_yaw_offset", 0.0)
        self.lidar_yaw_offset = float(self.get_parameter("lidar_yaw_offset").value)

        self.bridge = CvBridge()

        self.latest_scan = None
        self.fx = 550.0  # Refined default
        self.fy = 550.0
        self.cx = 320.0   # Default center
        self.cy = 240.0
        self.using_fallback_info = True

        self.got_img = False
        self.got_info = False
        self.got_scan = False

        self.last_save_t = 0.0
        self.dataset_path = os.path.expanduser("~/fod_dataset")
        if not os.path.exists(self.dataset_path):
            os.makedirs(self.dataset_path)

        # YOLO Model Integration
        try:
            pkg_share = get_package_share_directory('fod_bringup')
            model_path = os.path.join(pkg_share, "models", "yolov8m_v4_crack.pt")
        except Exception:
            model_path = "yolov8n.pt"

        # Check if file exists, else use fallback
        if not os.path.exists(model_path):
            self.get_logger().warn(f"Model not found at {model_path}, falling back to yolov8n.pt")
            model_path = "yolov8n.pt" # Fallback to default
        
        self.model = YOLO(model_path)
        self.get_logger().info(f"YOLO Model loaded from: {model_path}")

        # Demo origin
        self.lat0 = 40.000000
        self.lon0 = 32.000000
        self.R = 6378137.0

        # Subscriptions (sensor QoS)
        self.create_subscription(Image, '/camera', self.on_image, qos_profile_sensor_data)
        self.create_subscription(CameraInfo, '/camera_info', self.on_info, qos_profile_sensor_data)
        self.create_subscription(LaserScan, '/scan', self.on_scan, qos_profile_sensor_data)

        # Publishers
        self.pub_bearing = self.create_publisher(Float64, '/fod/bearing', 10)
        self.pub_range = self.create_publisher(Float64, '/fod/range', 10)
        self.pub_xy = self.create_publisher(Point, '/fod/xy', 10)
        self.pub_gps = self.create_publisher(NavSatFix, '/fod/gps', 10)
        
        # --- YENİ EKLENEN PUBLISHER (MARKER) ---
        self.pub_marker = self.create_publisher(Marker, '/fod/marker', 10)

        self.get_logger().info(
            "Fusion node started. Waiting for /camera, /camera_info, /scan ..."
            f" (lidar_yaw_offset={self.lidar_yaw_offset:.3f} rad)"
        )
        self.create_timer(2.0, self.status)

        self._miss_det = 0
        self._miss_rng = 0

    def status(self):
        self.get_logger().info(
            f"status img={self.got_img} info={self.got_info} scan={self.got_scan} "
            f"(fx={self.fx}, scan={'yes' if self.latest_scan else 'no'}, yaw_off={self.lidar_yaw_offset:.3f})"
        )

    def on_info(self, msg: CameraInfo):
        if not self.got_info:
            self.get_logger().info(f"REAL CAMERA INFO RECEIVED: fx={msg.k[0]}, cx={msg.k[2]}")
        self.got_info = True
        self.using_fallback_info = False
        self.fx = msg.k[0]
        self.cx = msg.k[2]
        self.fy = msg.k[4]
        self.cy = msg.k[5]
        # Throttled log
        now = time.time()
        if getattr(self, '_last_info_log', 0) + 10.0 < now:
            self.get_logger().info(f"CAMERA INFO RECEIVED: fx={self.fx}, cx={self.cx}")
            self._last_info_log = now

    def on_scan(self, msg: LaserScan):
        self.got_scan = True
        self.latest_scan = msg

    def detect_box_center(self, bgr):
        # Run YOLO inference
        try:
            # Model 800 çözünürlükte eğitildiği veya ince detayları görmesi gerektiği için imgsz=800 eklendi.
            results = self.model.predict(bgr, conf=0.15, imgsz=800, verbose=False)
        except Exception as e:
            self.get_logger().error(f"YOLO predict failed: {e}")
            import traceback
            trace_str = traceback.format_exc()
            self.get_logger().error(trace_str)
            # Save traceback to a temporary file for easy developer inspection
            try:
                with open("/tmp/fusion_error.log", "w") as f:
                    f.write(trace_str)
            except Exception:
                pass
            return [], []
        
        centers = []
        labels = [] # To store class info for label saving
        
        h, w, _ = bgr.shape
        dbg = bgr.copy()
        
        for r in results:
            boxes = r.boxes
            for box in boxes:
                # Get coordinates
                x1, y1, x2, y2 = box.xyxy[0]
                x1, y1, x2, y2 = int(x1), int(y1), int(x2), int(y2)
                
                # Get class and confidence
                cls = int(box.cls[0])
                conf = float(box.conf[0])
                name = self.model.names[cls]
                
                # Calculate center
                u = (x1 + x2) / 2.0
                v = (y1 + y2) / 2.0
                v_bottom = float(y2)
                
                centers.append((u, v, v_bottom, cls, name))
                
                # Label format for YOLO: class x_center y_center width height (normalized)
                x_center = u / w
                y_center = v / h
                box_w = (x2 - x1) / w
                box_h = (y2 - y1) / h
                labels.append(f"{cls} {x_center:.6f} {y_center:.6f} {box_w:.6f} {box_h:.6f}")
                
                # Draw on debug image
                cv2.rectangle(dbg, (x1, y1), (x2, y2), (0, 255, 0), 2)
                cv2.putText(dbg, f"{name} {conf:.2f}", (x1, y1 - 10), 
                            cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 0), 2)

        # --- HSV PROCESSING FOR MASK WINDOW ---
        hsv = cv2.cvtColor(bgr, cv2.COLOR_BGR2HSV)
        # Kırmızı ve Pas renkleri için genişletilmiş aralık
        lower_red1 = np.array([0, 70, 50])
        upper_red1 = np.array([10, 255, 255])
        lower_red2 = np.array([160, 70, 50])
        upper_red2 = np.array([180, 255, 255])
        
        mask1 = cv2.inRange(hsv, lower_red1, upper_red1)
        mask2 = cv2.inRange(hsv, lower_red2, upper_red2)
        mask = cv2.bitwise_or(mask1, mask2)

        try:
            cv2.imshow("view", dbg)
            cv2.imshow("mask", mask)
            cv2.waitKey(1)
        except Exception:
            # Silently pass if cv2 windowing fails in headless or unconfigured GUI contexts
            pass
        return centers, labels

    def bearing_to_range(self, bearing, scan: LaserScan):
        bearing = max(scan.angle_min, min(scan.angle_max, bearing))

        center_idx = int(round((bearing - scan.angle_min) / scan.angle_increment))
        center_idx = max(0, min(center_idx, len(scan.ranges) - 1))

        window = 60  # ~15 derece (Arama alanını genişlettik)

        best = None
        i0 = max(0, center_idx - window)
        i1 = min(len(scan.ranges) - 1, center_idx + window)

        for i in range(i0, i1 + 1):
            r = scan.ranges[i]
            if math.isfinite(r):
                if best is None or r < best:
                    best = r

        if best is None:
            # DEBUG: Print some raw values to see what LiDAR sees
            slice_start = max(0, center_idx - 5)
            slice_end = min(len(scan.ranges), center_idx + 5)
            raw_slice = [round(r, 2) for r in scan.ranges[slice_start:slice_end]]
            self.get_logger().debug(f"No hit at idx {center_idx}. Raw slice: {raw_slice}")

        return best

    def enu_to_gps(self, x_east, y_north):
        dlat = (y_north / self.R) * (180.0 / math.pi)
        dlon = (x_east / (self.R * math.cos(math.radians(self.lat0)))) * (180.0 / math.pi)
        return (self.lat0 + dlat, self.lon0 + dlon)

    def on_image(self, msg: Image):
        # HEART-BEAT LOG (Log every 30 frames ~2 seconds)
        if not hasattr(self, '_img_count'): self._img_count = 0
        self._img_count += 1
        if self._img_count % 30 == 0:
            self.get_logger().info(f"RECEIVED IMAGE #{self._img_count} - fx={self.fx}, scan={self.latest_scan is not None}")

        try:
            # MANUAL CONVERSION TO BYPASS CV_BRIDGE NUMPY 2 ISSUE
            # bgr8/rgb8 is 3-channel, uint8
            raw = np.frombuffer(msg.data, dtype=np.uint8).reshape(msg.height, msg.width, 3)
            # ROS typically sends RGB, OpenCV expects BGR
            bgr = cv2.cvtColor(raw, cv2.COLOR_RGB2BGR)
        except Exception as e:
            self.get_logger().warn(f"Manual image conversion failed: {e}")
            return

        # Ensure windows are initialized
        try:
            cv2.namedWindow("view", cv2.WINDOW_NORMAL)
        except Exception:
            pass
        
        # Check for missing data
        reasons = []
        if self.latest_scan is None: reasons.append("LiDAR (/scan)")
        
        if self.using_fallback_info:
            now = time.time()
            if getattr(self, '_last_warn_info', 0) + 10.0 < now:
                self.get_logger().info("Using FALLBACK CameraInfo (fx=550.0, cx=320.0). Still waiting for real /camera_info...")
                self._last_warn_info = now
        
        if reasons:
            now = time.time()
            if getattr(self, '_last_warn_t', 0) + 5.0 < now:
                self.get_logger().warn(f"Some sensors missing: {', '.join(reasons)}. Showing raw feed.")
                self._last_warn_t = now
            
            # Show the raw feed anyway so user sees SOMETHING
            self.detect_box_center(bgr) 
            return

        # Orijinal koda devam
        centers, labels = self.detect_box_center(bgr)

        # --- DATASET TOPLAMA ÖZELLİĞİ (Güncellendi: YOLO Labels ile) ---
        current_time = time.time()
        if labels and (current_time - self.last_save_t) >= 1.0:
            self.last_save_t = current_time
            t_ms = int(current_time * 1000)
            img_name = f"frame_{t_ms}.jpg"
            label_name = f"frame_{t_ms}.txt"
            
            img_path = os.path.join(self.dataset_path, img_name)
            label_path = os.path.join(self.dataset_path, label_name)
            
            cv2.imwrite(img_path, bgr)
            with open(label_path, "w") as f:
                f.write("\n".join(labels))
            
            self.get_logger().info(f"Dataset karesi ve etiketleri kaydedildi -> {img_name}")

        if not centers:
            self._miss_det += 1
            if self._miss_det % 30 == 0:
                self.get_logger().warn("Detection failed: no boxes found (ROI/threshold/shape)")
            return

        self._miss_det = 0
        
        for idx, (u, v, v_bottom, cls, name) in enumerate(centers):
            # --- KESKİN DOĞRULUK: GEOMETRİK İZDÜŞÜM ---
            # Aracın yüksekliği ve kameranın eğimi kullanılarak daha net konum tespiti
            h_c = 1.25 # Kameranın yüksekliği (m)
            pitch_angle = 0.63 # Kameranın aşağı bakış açısı (radyan, ~36 derece)
            
            # Use the bottom of the bounding box (v_bottom) for ground plane projection
            # because the center of the box is above the ground, making it appear further away.
            # We add a small bias to v_bottom for cracks to center it.
            projection_v = v_bottom if cls == 0 else v + (v_bottom - v) * 0.5 
            
            alpha = math.atan2((projection_v - getattr(self, 'cy', 240.0)), getattr(self, 'fy', 550.0))
            theta = pitch_angle + alpha
            
            if theta > 0.05:
                d = h_c / math.tan(theta)
            else:
                d = 20.0 # Ufuk noktası sınırı
                
            d += 1.1 # Kameranın merkeze olan uzaklığı (offset)
            
            # Apply delay compensation (robot moves forward during 100-200ms YOLO processing)
            # At 10m/s, 0.15s delay = 1.5m. We reduce the distance by a constant calibration factor
            # so the objects don't appear "further ahead" (daha ilerde) on the web map.
            delay_compensation = 1.5
            d = max(0.5, d - delay_compensation)
            
            bearing_cam = -math.atan2((u - getattr(self, 'cx', 320.0)), getattr(self, 'fx', 550.0))
            bearing = bearing_cam + self.lidar_yaw_offset

            r = d # Artık LiDAR ile uzaklık ölçmüyoruz, tamamen geometrik!

            x = d * math.cos(bearing)
            y = d * math.sin(bearing)

            # --- YENİ EKLENEN KISIM: RViz Marker (Kimliklendirmeli) ---
            marker = Marker()
            marker.header.frame_id = "base_link" # Robotun merkezine göre
            marker.header.stamp = self.get_clock().now().to_msg()
            marker.ns = "detected_box"
            marker.id = int(self.get_clock().now().nanoseconds % 100000) # Her noktaya rastgele yakın benzersiz ID
            marker.type = Marker.SPHERE
            marker.action = Marker.ADD
            marker.pose.position.x = float(x)
            marker.pose.position.y = float(y)
            marker.pose.position.z = 0.5 # Kutunun ortalama yüksekliği (Görsel güzellik için)
            marker.scale.x = 0.5; marker.scale.y = 0.5; marker.scale.z = 0.5
            marker.color.a = 1.0; marker.color.r = 1.0; marker.color.g = 0.0; marker.color.b = 0.0 # Kırmızı
            marker.text = name # Class name
            self.pub_marker.publish(marker)
            # ---------------------------------------

            # --- DÜZELTME 2: GPS Eksen Haritalaması (-y, x) ---
            lat, lon = self.enu_to_gps(-y, x)

            # Publish bearing/range/xy
            self.pub_bearing.publish(Float64(data=bearing))
            self.pub_range.publish(Float64(data=r))
            self.pub_xy.publish(Point(x=float(x), y=float(y), z=float(cls)))

            # Publish GPS as NavSatFix
            gps = NavSatFix()
            gps.header.stamp = self.get_clock().now().to_msg()
            gps.header.frame_id = "map"
            gps.latitude = float(lat)
            gps.longitude = float(lon)
            gps.altitude = 0.0
            gps.status.status = 0    # STATUS_FIX
            gps.status.service = 1   # SERVICE_GPS
            self.pub_gps.publish(gps)

            self.get_logger().info(
                f"Obj {idx}: bearing={bearing:.3f} rad | range={r:.2f} m | xy=({x:.2f},{y:.2f}) | "
                f"gps=({lat:.6f},{lon:.6f})"
            )


def main():
    rclpy.init()
    node = FusionNode()
    rclpy.spin(node)
    node.destroy_node()
    rclpy.shutdown()


if __name__ == '__main__':
    main()
