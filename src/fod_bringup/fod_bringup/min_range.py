#!/usr/bin/env python3
import math
import rclpy
from rclpy.node import Node
from sensor_msgs.msg import LaserScan

class MinRange(Node):
    def __init__(self):
        super().__init__('min_range_node')
        self.sub = self.create_subscription(LaserScan, '/scan', self.cb, 10)

    def cb(self, msg: LaserScan):
        vals = [r for r in msg.ranges if math.isfinite(r)]
        if not vals:
            self.get_logger().warn('No finite ranges yet')
            return
        rmin = min(vals)
        idx = msg.ranges.index(rmin)
        ang = msg.angle_min + idx * msg.angle_increment
        self.get_logger().info(f"min_range={rmin:.2f} m at angle={ang:.3f} rad (idx={idx})")

def main():
    rclpy.init()
    node = MinRange()
    rclpy.spin(node)
    node.destroy_node()
    rclpy.shutdown()

if __name__ == '__main__':
    main()
