#!/usr/bin/env python3
import rclpy
from rclpy.node import Node
import math

from nav_msgs.msg import Odometry
from geometry_msgs.msg import Point

class WebMarkerBridge(Node):
    def __init__(self):
        super().__init__('web_marker_bridge')

        self.robot_x = 0.0
        self.robot_y = 0.0
        self.robot_yaw = 0.0
        self.published_fods = [] # List of (x, y, cls_id) tuples

        # Odometriyi dinle (Robotun mutlak X, Y ve Yaw açısını almak için)
        self.create_subscription(
            Odometry, 
            '/model/fod_car/ground_truth', 
            self.odom_callback, 
            10
        )

        # Fusion node'dan gelen rölatif X, Y koordinatlarını dinle
        self.create_subscription(
            Point,
            '/fod/xy',
            self.fod_xy_callback,
            10
        )

        # Web arayüzüne (roslibjs üzerinden) göndermek için oluşturulan mutlak koordinatları yayınla
        self.pub_web_marker = self.create_publisher(Point, '/web/fod_marker', 10)

        # 1 saniyede bir bilinen tüm cisimleri web arayüzüne gönder (F5 Yenileme desteği)
        self.timer = self.create_timer(1.0, self.publish_all_fods)

        self.get_logger().info('Web Marker Bridge started. Listening ODometry and publishing Marker Array at 1 Hz')

    def odom_callback(self, msg: Odometry):
        self.robot_x = msg.pose.pose.position.x
        self.robot_y = msg.pose.pose.position.y

        # Quaternion to Euler (Yaw)
        q = msg.pose.pose.orientation
        siny_cosp = 2 * (q.w * q.z + q.x * q.y)
        cosy_cosp = 1 - 2 * (q.y * q.y + q.z * q.z)
        self.robot_yaw = math.atan2(siny_cosp, cosy_cosp)

    def fod_xy_callback(self, msg: Point):
        rel_x = msg.x
        rel_y = msg.y
        cls_id = msg.z

        # Odom (X-guceri, Y-sol). Fusion Node'dan rel_x ve rel_y (r*cos(bearing), r*sin(bearing)) geliyor.
        # Robotun baktigi yon: self.robot_yaw
        # Gazebo'da robot_x(İleri), robot_y(Sol) olarak geliyor (Odometry)
        # Bize gelen rel_x = cismin robota olan İleri mesafesi
        # Bize gelen rel_y = cismin robota olan Sol mesafesi
        
        # 2D Dönüşüm (Robot merkezli koordinat sisteminden dünya/harita merkezli sisteme geçiş)
        abs_x = self.robot_x + (rel_x * math.cos(self.robot_yaw)) - (rel_y * math.sin(self.robot_yaw))
        abs_y = self.robot_y + (rel_x * math.sin(self.robot_yaw)) + (rel_y * math.cos(self.robot_yaw))

        # We should store this in self.published_fods if distance > 2m from existing fods
        is_duplicate = False
        for (fx, fy, fz) in self.published_fods:
            dist = math.sqrt((fx - abs_x)**2 + (fy - abs_y)**2)
            if dist < 0.5 and fz == cls_id: # 0.5 meter duplicate threshold for same class
                is_duplicate = True
                break
        
        if not is_duplicate:
            self.published_fods.append((abs_x, abs_y, cls_id))
            self.get_logger().info(f'NEW FOD Detected! Class={cls_id}, x={abs_x:.2f}, y={abs_y:.2f}')

    def publish_all_fods(self):
        # Sürekli olarak bilinen tüm FOD'ları web arayüzüne (F5 atılsa bile gelsin diye) gönder
        for (fx, fy, fz) in self.published_fods:
            out_msg = Point()
            out_msg.x = float(fx)
            out_msg.y = float(fy)
            out_msg.z = float(fz)
            self.pub_web_marker.publish(out_msg)

def main(args=None):
    rclpy.init(args=args)
    node = WebMarkerBridge()
    rclpy.spin(node)
    node.destroy_node()
    rclpy.shutdown()

if __name__ == '__main__':
    main()
