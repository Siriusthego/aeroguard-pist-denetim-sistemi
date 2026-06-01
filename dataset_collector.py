#!/usr/bin/env python3
import rclpy
from rclpy.node import Node
from sensor_msgs.msg import Image
from rclpy.qos import qos_profile_sensor_data
import cv2
import numpy as np
import os
import time

class DatasetCollector(Node):
    def __init__(self):
        super().__init__('dataset_collector')
        
        # Create dataset directory
        self.save_dir = os.path.expanduser('~/Desktop/FOD_Yeni_Dataset/images')
        os.makedirs(self.save_dir, exist_ok=True)
        self.get_logger().info(f"Saving images to: {self.save_dir}")
        
        # State variables
        self.last_save_time = 0.0
        self.save_interval = 1.0  # seconds
        self.image_count = 0
        
        # Subscribe to camera
        self.create_subscription(
            Image,
            '/camera',
            self.image_callback,
            qos_profile_sensor_data
        )
        self.get_logger().info("Dataset Collector started. Listening to /camera. Saving 1 frame per second...")

    def image_callback(self, msg: Image):
        current_time = time.time()
        
        # Check if 1 second has passed
        if current_time - self.last_save_time >= self.save_interval:
            self.last_save_time = current_time
            
            try:
                # Convert ROS Image to OpenCV BGR manually to avoid cv_bridge numpy 2 bugs
                raw = np.frombuffer(msg.data, dtype=np.uint8).reshape(msg.height, msg.width, 3)
                bgr = cv2.cvtColor(raw, cv2.COLOR_RGB2BGR)
                
                # Save image
                timestamp = int(current_time * 1000)
                filename = os.path.join(self.save_dir, f"frame_{timestamp}.png")
                cv2.imwrite(filename, bgr)
                
                self.image_count += 1
                self.get_logger().info(f"Saved {filename} (Total: {self.image_count})")
                
            except Exception as e:
                self.get_logger().error(f"Failed to process/save image: {e}")

def main(args=None):
    rclpy.init(args=args)
    node = DatasetCollector()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        node.get_logger().info("Dataset collection stopped by user.")
    finally:
        node.destroy_node()
        if rclpy.ok():
            rclpy.shutdown()

if __name__ == '__main__':
    main()
