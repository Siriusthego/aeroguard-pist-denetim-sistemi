import os
import shutil
from launch import LaunchDescription
from launch.actions import ExecuteProcess
from launch_ros.actions import Node
from ament_index_python.packages import get_package_share_directory

def generate_launch_description():
    # Dosya yollarının tanımlanması
    pkg_share = get_package_share_directory('fod_bringup')
    world_path = os.path.join(pkg_share, 'worlds', 'runway.world')
    urdf_path = os.path.join(pkg_share, 'urdf', 'fod_robot.urdf')

    # URDF dosyasının okunması
    with open(urdf_path, 'r') as f:
        robot_description = f.read()

    # Simülasyon komutu seçimi (Ignition veya Gazebo Sim)
    # Fortress / Ignition: ign gazebo 
    # Garden / Harmonic+: gz sim
    if shutil.which('ign') is not None:
        gz_cmd = ['ign', 'gazebo', '-r', world_path]
    else:
        gz_cmd = ['gz', 'sim', '-r', world_path]

    # Node ve Process tanımlamaları
    gz_sim = ExecuteProcess(
        cmd=gz_cmd,
        output='screen'
    )

    rsp = Node(
        package='robot_state_publisher',
        executable='robot_state_publisher',
        name='robot_state_publisher',
        parameters=[{
            'robot_description': robot_description,
            'use_sim_time': True
        }],
        output='screen'
    )

    spawner = Node(
        package='fod_bringup',
        executable='spawn_robot',
        output='screen'
    )

    bridge = Node(
        package='ros_gz_bridge',
        executable='parameter_bridge',
        arguments=[
            # Camera
            '/camera@sensor_msgs/msg/Image[ignition.msgs.Image',
            '/camera_info@sensor_msgs/msg/CameraInfo[ignition.msgs.CameraInfo',
            # Lidar
            '/scan@sensor_msgs/msg/LaserScan[ignition.msgs.LaserScan',
            # Cmd Vel
            '/cmd_vel@geometry_msgs/msg/Twist]ignition.msgs.Twist',
            # GPS
            '/gps@sensor_msgs/msg/NavSatFix[ignition.msgs.NavSat',
            # Clock
            '/clock@rosgraph_msgs/msg/Clock[ignition.msgs.Clock'
        ],
        remappings=[
            ('/gps', '/fod/gps_raw')
        ],
        output='screen'
    )

    return LaunchDescription([
        gz_sim,
        rsp,
        spawner,
        bridge
    ])
