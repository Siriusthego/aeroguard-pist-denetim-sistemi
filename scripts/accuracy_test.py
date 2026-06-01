#!/usr/bin/env python3
import rclpy
from rclpy.node import Node
from sensor_msgs.msg import NavSatFix
import math
import re

class AccuracyTest(Node):
    def __init__(self):
        super().__init__('accuracy_test')
        
        # Ground Truth (SDF dosyasından çekilen gerçek koordinatlar)
        self.ground_truth = self.load_ground_truth()
        self.found_objects = [False] * len(self.ground_truth)
        
        # Orijin (SDF'deki 0,0 noktası GPS karşılığı)
        self.lat0 = 40.0
        self.lon0 = 32.0
        self.R = 6378137.0

        self.create_subscription(NavSatFix, '/fod/gps', self.on_gps, 10)
        
        self.get_logger().info(f"Crack Detection Accuracy Test Started. Waiting for cracks...")
        self.get_logger().info(f"Target count: {len(self.ground_truth)} cracks.")
        
        self.timer = self.create_timer(5.0, self.report)

    def load_ground_truth(self):
        # Robot x=50'de. Çatlaklar 40'tan başlayıp -15 arayla geriye gidiyor.
        return [
            (40.0 - (i * 15.0), 150.0) for i in range(20)
        ]

    def gps_to_enu(self, lat, lon):
        y = (lat - self.lat0) * (math.pi / 180.0) * self.R
        x = (lon - self.lon0) * (math.pi / 180.0) * self.R * math.cos(math.radians(self.lat0))
        return x, y

    def on_gps(self, msg):
        # Tespit edilen konumu al (ENU'ya çevir - Y/X terslemesi fusion_node'daki gibi)
        # fusion_node'da lat, lon = self.enu_to_gps(-y, x) yapılmıştı.
        # Bu yüzden burada geri çevirirken:
        raw_x, raw_y = self.gps_to_enu(msg.latitude, msg.longitude)
        det_x = raw_y   # fusion_node x -> gps lon
        det_y = -raw_x  # fusion_node -y -> gps lat
        
        # En yakın ground truth objesini bul
        for i, (gt_x, gt_y) in enumerate(self.ground_truth):
            dist = math.sqrt((det_x - gt_x)**2 + (det_y - gt_y)**2)
            if dist < 2.0: # 2 metre tolerans (Simülasyonda LiDAR/Kamera hatası payı)
                if not self.found_objects[i]:
                    self.found_objects[i] = True
                    self.get_logger().info(f"✅ CRACK FOUND! ID:{i} at ({det_x:.2f}, {det_y:.2f}) - Accuracy: {self.get_accuracy():.1f}%")

    def get_accuracy(self):
        found_count = sum(self.found_objects)
        return (found_count / len(self.ground_truth)) * 100.0

    def report(self):
        found = sum(self.found_objects)
        total = len(self.ground_truth)
        acc = (found / total) * 100.0
        self.get_logger().info(f"📊 REPORT: {found}/{total} cracks detected. CURRENT ACCURACY: {acc:.2f}%")

def main():
    rclpy.init()
    node = AccuracyTest()
    rclpy.spin(node)
    node.destroy_node()
    rclpy.shutdown()

if __name__ == '__main__':
    main()
