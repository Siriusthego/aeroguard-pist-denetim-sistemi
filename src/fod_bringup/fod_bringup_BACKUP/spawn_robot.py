import os
import subprocess
import rclpy
from rclpy.node import Node
from ament_index_python.packages import get_package_share_directory

def main():
    rclpy.init()
    node = Node('fod_robot_spawner')

    pkg_share = get_package_share_directory('fod_bringup')
    urdf_path = os.path.join(pkg_share, 'urdf', 'fod_robot.urdf')

    with open(urdf_path, 'r') as f:
        urdf_str = f.read()

    cmd = [
        'ros2', 'run', 'ros_gz_sim', 'create',
        '-name', 'fod_robot',
        '-string', urdf_str,
        '-x', '0', '-y', '0', '-z', '0.10',
        '-allow_renaming', 'true'
    ]

    node.get_logger().info('Spawning robot with ros_gz_sim create...')
    result = subprocess.run(cmd, capture_output=True, text=True)

    if result.stdout.strip():
        node.get_logger().info(result.stdout.strip())
    if result.returncode != 0:
        node.get_logger().error(result.stderr.strip())

    node.destroy_node()
    rclpy.shutdown()
