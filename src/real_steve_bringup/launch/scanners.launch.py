"""The two SICK S300 scanners: driver + angle filter each.

    ros2 launch real_steve_bringup scanners.launch.py

Topics: lidar_1/scan, lidar_1/scan_filtered, lidar_2/scan, lidar_2/scan_filtered (frames lidar_1_link,
lidar_2_link). Needs /dev/neo-s300-1 (system/99-usb-serial.rules) and the back scanner's USB cable.
"""
from launch import LaunchDescription
from launch.substitutions import PathJoinSubstitution
from launch_ros.actions import Node
from launch_ros.substitutions import FindPackageShare


def generate_launch_description():
    config = PathJoinSubstitution([FindPackageShare('real_steve_bringup'), 'config', 'scanners.yaml'])
    nodes = []
    for ns in ('lidar_1', 'lidar_2'):
        nodes += [
            Node(package='neo_sick_s300-2', executable='neo_sick_s300_node', name='s300', namespace=ns,
                 output='screen', parameters=[config]),
            Node(package='neo_sick_s300-2', executable='neo_scan_filter_node', name='scan_filter',
                 namespace=ns, output='screen', parameters=[config]),
        ]
    return LaunchDescription(nodes)
