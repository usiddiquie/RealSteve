"""The Robotiq 2F-85: real_steve_gripper's node over the Robotiq URCap socket on the UR.

    ros2 launch real_steve_bringup gripper.launch.py

Action /gripper_controller/gripper_cmd (GripperCommand: knuckle angle 0 open .. 0.7929 closed [rad],
max_effort [N]); the knuckle joint on /joint_states. After the gripper lost power it must be activated
once, which opens and closes it fully:  ros2 service call /gripper_controller/activate std_srvs/srv/Trigger
"""
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node


def generate_launch_description():
    return LaunchDescription([
        DeclareLaunchArgument('robot_ip', default_value='192.168.1.102'),
        Node(package='real_steve_gripper', executable='gripper_node', name='gripper_controller',
             output='screen', parameters=[{'host': LaunchConfiguration('robot_ip')}]),
    ])
