import os
import shutil
from launch import LaunchDescription
from launch.actions import ExecuteProcess, SetEnvironmentVariable
from launch_ros.actions import Node
from ament_index_python.packages import get_package_share_directory

def generate_launch_description():
    pkg_share = get_package_share_directory('fod_bringup')
    world_path = os.path.join(pkg_share, 'worlds', 'airport3_world.sdf')

    if shutil.which('ign') is not None:
        gz_cmd = ['ign', 'gazebo', '-r', world_path]
    else:
        gz_cmd = ['gz', 'sim', '-r', world_path]

    models_path = os.path.join(pkg_share, 'models')
    set_ign_env = SetEnvironmentVariable('IGN_GAZEBO_RESOURCE_PATH', models_path)
    set_gz_env = SetEnvironmentVariable('GZ_SIM_RESOURCE_PATH', models_path)

    gz_sim = ExecuteProcess(
        cmd=gz_cmd,
        output='screen'
    )

    bridge = Node(
        package='ros_gz_bridge',
        executable='parameter_bridge',
        parameters=[{'use_sim_time': True}],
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
            # Odometry for Robot's TF tracking
            '/model/fod_car/ground_truth@nav_msgs/msg/Odometry[ignition.msgs.Odometry',
            # Clock
            '/clock@rosgraph_msgs/msg/Clock[ignition.msgs.Clock'
        ],
        remappings=[
            ('/gps', '/fod/gps_raw')
        ],
        output='screen'
    )

    rosbridge = Node(
        package='rosbridge_server',
        executable='rosbridge_websocket',
        parameters=[{'use_sim_time': True}],
        output='screen'
    )

    web_marker_bridge = Node(
        package='fod_bringup',
        executable='web_marker_bridge',
        parameters=[{'use_sim_time': True}],
        output='screen'
    )

    fusion_node = Node(
        package='fod_bringup',
        executable='fusion_node',
        parameters=[{'use_sim_time': True}],
        output='screen'
    )

    # --- SLAM & TF INTEGRATION ---
    
    # 1. Broadcaster for odometry -> chassis
    odom_tf_broadcaster = Node(
        package='fod_bringup',
        executable='odom_tf_broadcaster',
        parameters=[{'use_sim_time': True}],
        output='screen'
    )

    # 2. Static transform from chassis -> lidar
    static_tf_lidar = Node(
        package='tf2_ros',
        executable='static_transform_publisher',
        arguments=['1.1', '0', '0.03', '0', '0.03', '0', 'chassis', 'fod_car/sensors_link/lidar'],
        parameters=[{'use_sim_time': True}],
        output='screen'
    )

    # 2.5 Static transform from chassis -> front_cam
    static_tf_camera = Node(
        package='tf2_ros',
        executable='static_transform_publisher',
        arguments=['1.1', '0', '1.25', '0', '0.63', '0', 'chassis', 'fod_car/sensors_link/front_cam'],
        parameters=[{'use_sim_time': True}],
        output='screen'
    )

    # 3. SLAM Toolbox Node
    slam_toolbox_node = Node(
        package='slam_toolbox',
        executable='async_slam_toolbox_node',
        name='slam_toolbox',
        output='screen',
        parameters=[{
            'use_sim_time': True,
            'odom_frame': 'odom',
            'base_frame': 'chassis',
            'scan_topic': '/scan',
            'mode': 'mapping'
        }]
    )

    # 4. RViz
    rviz_config_file = os.path.join(pkg_share, 'rviz', 'mapping.rviz')
    rviz_node = Node(
        package='rviz2',
        executable='rviz2',
        name='rviz2',
        arguments=['-d', rviz_config_file],
        parameters=[{'use_sim_time': True}],
        output='screen'
    )

    # 5. Web Video Server
    web_video_server_node = Node(
        package='web_video_server',
        executable='web_video_server',
        name='web_video_server',
        parameters=[{'port': 8081}],
        output='screen'
    )

    return LaunchDescription([
        set_ign_env,
        set_gz_env,
        gz_sim,
        bridge,
        rosbridge,
        web_marker_bridge,
        fusion_node,
        odom_tf_broadcaster,
        static_tf_lidar,
        static_tf_camera,
        slam_toolbox_node,
        rviz_node,
        web_video_server_node
    ])
