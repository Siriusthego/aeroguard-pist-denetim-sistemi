from setuptools import setup
import os
from glob import glob

package_name = 'fod_bringup'

def package_files(directory):
    paths = []
    for (path, directories, filenames) in os.walk(directory):
        for filename in filenames:
            paths.append((os.path.join('share', package_name, path), [os.path.join(path, filename)]))
    return paths

setup(
    name=package_name,
    version='0.0.0',
    packages=[package_name],
    data_files=[
        ('share/ament_index/resource_index/packages',
            ['resource/' + package_name]),
        ('share/' + package_name, ['package.xml']),
        (os.path.join('share', package_name, 'launch'), glob('launch/*.py')),
        (os.path.join('share', package_name, 'urdf'), glob('urdf/*')),
        (os.path.join('share', package_name, 'worlds'), glob('worlds/*.sdf') + glob('worlds/*.py') + glob('worlds/*.world')),
        (os.path.join('share', package_name, 'rviz'), glob('rviz/*.rviz')),
    ] + package_files('models'),
    install_requires=['setuptools'],
    zip_safe=True,
    maintainer='user',
    maintainer_email='user@todo.todo',
    description='FOD bringup',
    license='TODO',
    tests_require=['pytest'],
    entry_points={
        'console_scripts': [
         'spawn_robot = fod_bringup.spawn_robot:main',
         'min_range = fod_bringup.min_range:main',
         'fusion_node = fod_bringup.fusion_node:main',
         'robot_gps_node = fod_bringup.robot_gps_node:main',
         'web_marker_bridge = fod_bringup.web_marker_bridge:main',
         'odom_tf_broadcaster = fod_bringup.odom_tf_broadcaster:main',
        ],
    },
)
