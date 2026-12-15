"""Steve's hardware bringup: the robot model and every part that is switched on.

    ros2 launch real_steve_bringup bringup.launch.py [base:=true] [teleop:=true] [scanners:=true] [arm:=true] [gripper:=true]
        [camera:=false]
        [arm_tool:=robotiq_2f85|none] [wheel_joint_type:=fixed|continuous]

Run only one bringup on the robot at a time: two nodes on the same CAN bus or serial port interfere.
"""
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, IncludeLaunchDescription
from launch.conditions import IfCondition
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import LaunchConfiguration, PathJoinSubstitution
from launch_ros.substitutions import FindPackageShare


def include(name, condition=None, arguments=None):
    path = PathJoinSubstitution([FindPackageShare('real_steve_bringup'), 'launch', name + '.launch.py'])
    return IncludeLaunchDescription(PythonLaunchDescriptionSource(path), condition=condition,
                                    launch_arguments=(arguments or {}).items())


def generate_launch_description():
    args = [
        DeclareLaunchArgument('base', default_value='true', description='relayboard, kinematics, CAN'),
        DeclareLaunchArgument('teleop', default_value='true', description='F710 joystick driving'),
        DeclareLaunchArgument('scanners', default_value='true', description='both S300 laser scanners'),
        DeclareLaunchArgument('arm', default_value='true', description='UR5e driver'),
        DeclareLaunchArgument('gripper', default_value='true', description='Robotiq 2F-85 via the URCap socket'),
        DeclareLaunchArgument('camera', default_value='false', description='D435i gripper camera (USB)'),
        DeclareLaunchArgument('arm_tool', default_value='robotiq_2f85'),
        DeclareLaunchArgument('wheel_joint_type', default_value='fixed'),
    ]
    return LaunchDescription(args + [
        include('description', arguments={'arm_tool': LaunchConfiguration('arm_tool'),
                                           'wheel_joint_type': LaunchConfiguration('wheel_joint_type')}),
        include('base', IfCondition(LaunchConfiguration('base'))),
        include('teleop', IfCondition(LaunchConfiguration('teleop'))),
        include('scanners', IfCondition(LaunchConfiguration('scanners'))),
        include('arm', IfCondition(LaunchConfiguration('arm'))),
        include('gripper', IfCondition(LaunchConfiguration('gripper'))),
        include('camera', IfCondition(LaunchConfiguration('camera'))),
    ])
