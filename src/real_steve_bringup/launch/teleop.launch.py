"""Joystick driving: joy_node (F710 receiver) -> joy_guard -> teleop_twist_joy -> /cmd_vel while RB is held.

    ros2 launch real_steve_bringup teleop.launch.py
"""
from launch import LaunchDescription
from launch.substitutions import PathJoinSubstitution
from launch_ros.actions import Node
from launch_ros.substitutions import FindPackageShare


def generate_launch_description():
    teleop = PathJoinSubstitution([FindPackageShare('real_steve_bringup'), 'config', 'teleop.yaml'])
    return LaunchDescription([
        Node(package='joy', executable='joy_node', name='joy_node', output='screen',
             parameters=[teleop]),
        Node(package='real_steve_bringup', executable='joy_guard', name='joy_guard', output='screen',
             parameters=[teleop]),
        Node(package='teleop_twist_joy', executable='teleop_node', name='teleop_twist_joy_node',
             output='screen', parameters=[teleop], remappings=[('joy', 'joy_guarded')]),
    ])
