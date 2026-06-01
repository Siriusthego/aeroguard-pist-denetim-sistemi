    #!/usr/bin/env python3
import os
import subprocess
import rclpy
from rclpy.node import Node
from ament_index_python.packages import get_package_share_directory


def main():
    rclpy.init()
    node = Node('fod_robot_spawner')

    pkg_share = get_package_share_directory('fod_bringup')

    # Spawn edilecek SDF model yolu (sensörler burada tanımlı olacak)
    model_path = os.path.join(pkg_share, 'models', 'fod_car', 'model.sdf')

    if not os.path.exists(model_path):
        node.get_logger().error(
            f"Model bulunamadı: {model_path}\n"
            "Şu yolu kontrol et: ~/DonemProjesiV2/src/fod_bringup/models/fod_robot/model.sdf\n"
            "ve setup.py data_files içine models/fod_robot install satırını eklediğinden emin ol."
        )
        node.destroy_node()
        rclpy.shutdown()
        return

    cmd = [
        'ros2', 'run', 'ros_gz_sim', 'create',
        '-name', 'fod_robot',
        '-file', model_path,
        '-x', '0', '-y', '0', '-z', '0.0',
        '-allow_renaming', 'true'
    ]

    node.get_logger().info('Spawning robot (SDF) with ros_gz_sim create...')
    result = subprocess.run(cmd, capture_output=True, text=True)

    if result.stdout.strip():
        node.get_logger().info(result.stdout.strip())

    if result.returncode != 0:
        node.get_logger().error(result.stderr.strip())

    node.destroy_node()
    rclpy.shutdown()


if __name__ == '__main__':
    main()

