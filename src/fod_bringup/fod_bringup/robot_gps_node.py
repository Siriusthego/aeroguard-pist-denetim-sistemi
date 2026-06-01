#!/usr/bin/env python3
import math
import rclpy
from rclpy.node import Node

from nav_msgs.msg import Odometry
from sensor_msgs.msg import NavSatFix


class RobotGpsNode(Node):
    """
    /model/fod_car/odometry (Odometry) -> /robot/gps (NavSatFix)
    Odom (m) değerlerini ENU varsayımıyla lat/lon'a çevirir.

    Varsayılan eksen eşlemesi:
      north = odom_x
      east  = -odom_y
    (Gazebo/robotik dünyalarda +y genelde "sol" olduğu için east=-y daha sık doğru çıkar.)
    """
    def __init__(self):
        super().__init__('robot_gps_node')

        # --- Parametreler ---
        self.declare_parameter("odom_topic", "/model/fod_car/odometry")
        self.declare_parameter("gps_topic", "/robot/gps")

        # Demo origin (başlangıç GPS noktası)
        self.declare_parameter("lat0", 40.000000)
        self.declare_parameter("lon0", 32.000000)

        # Dünya modeli (WGS84 yarıçap ~6378137 m)
        self.declare_parameter("earth_radius", 6378137.0)

        # Eksen eşlemesi (en kritik kısım)
        # north =  a*x + b*y
        # east  =  c*x + d*y
        self.declare_parameter("north_from_x", 1.0)
        self.declare_parameter("north_from_y", 0.0)
        self.declare_parameter("east_from_x", 0.0)
        self.declare_parameter("east_from_y", -1.0)  # default: east=-y

        self.odom_topic = str(self.get_parameter("odom_topic").value)
        self.gps_topic = str(self.get_parameter("gps_topic").value)

        self.lat0 = float(self.get_parameter("lat0").value)
        self.lon0 = float(self.get_parameter("lon0").value)
        self.R = float(self.get_parameter("earth_radius").value)

        self.nx = float(self.get_parameter("north_from_x").value)
        self.ny = float(self.get_parameter("north_from_y").value)
        self.ex = float(self.get_parameter("east_from_x").value)
        self.ey = float(self.get_parameter("east_from_y").value)

        from rclpy.qos import qos_profile_sensor_data
        self.pub_gps = self.create_publisher(NavSatFix, self.gps_topic, 10)
        self.create_subscription(Odometry, self.odom_topic, self.on_odom, qos_profile_sensor_data)

        self.get_logger().info(
            f"RobotGpsNode: odom='{self.odom_topic}' -> gps='{self.gps_topic}' | "
            f"origin=({self.lat0:.6f},{self.lon0:.6f}) | "
            f"north={self.nx}*x+{self.ny}*y, east={self.ex}*x+{self.ey}*y"
        )

    def enu_to_gps(self, east_m: float, north_m: float):
        dlat = (north_m / self.R) * (180.0 / math.pi)
        dlon = (east_m / (self.R * math.cos(math.radians(self.lat0)))) * (180.0 / math.pi)
        return (self.lat0 + dlat, self.lon0 + dlon)

    def on_odom(self, msg: Odometry):
        x = float(msg.pose.pose.position.x)
        y = float(msg.pose.pose.position.y)

        north = self.nx * x + self.ny * y
        east  = self.ex * x + self.ey * y

        lat, lon = self.enu_to_gps(east, north)

        gps = NavSatFix()
        gps.header.stamp = self.get_clock().now().to_msg()
        gps.header.frame_id = msg.header.frame_id  # fod_car/odom gibi
        gps.latitude = float(lat)
        gps.longitude = float(lon)
        gps.altitude = 0.0
        gps.status.status = 0
        gps.status.service = 1

        self.pub_gps.publish(gps)

        # Çok spam olmasın diye istersen 1Hz yaparız, şimdilik basit:
        self.get_logger().info(
            f"odom(x,y)=({x:.2f},{y:.2f}) -> ENU(east,north)=({east:.2f},{north:.2f}) -> gps=({lat:.6f},{lon:.6f})"
        )


def main():
    rclpy.init()
    node = RobotGpsNode()
    rclpy.spin(node)
    node.destroy_node()
    rclpy.shutdown()


if __name__ == "__main__":
    main()

