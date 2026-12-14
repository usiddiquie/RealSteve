"""Show the robot model in RViz, with sliders for the joints.

    ros2 launch real_steve_description view.launch.py [arm_tool:=robotiq_2f85|none]
        [wheel_joint_type:=fixed|continuous] [gui:=true|false] [rviz:=true|false]

Without the robot: robot_state_publisher with joint_state_publisher (sliders with gui:=true).
"""
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument
from launch.conditions import IfCondition, UnlessCondition
from launch.substitutions import Command, LaunchConfiguration, PathJoinSubstitution
from launch_ros.actions import Node
from launch_ros.parameter_descriptions import ParameterValue
from launch_ros.substitutions import FindPackageShare


def generate_launch_description():
    pkg = FindPackageShare('real_steve_description')
    args = [
        DeclareLaunchArgument('arm_tool', default_value='robotiq_2f85',
                              description='robotiq_2f85 or none'),
        DeclareLaunchArgument('wheel_joint_type', default_value='fixed',
                              description='fixed or continuous'),
        DeclareLaunchArgument('gui', default_value='true',
                              description='joint sliders (joint_state_publisher_gui)'),
        DeclareLaunchArgument('rviz', default_value='true'),
    ]

    robot_description = ParameterValue(Command([
        'xacro ', PathJoinSubstitution([pkg, 'urdf', 'real_steve.urdf.xacro']),
        ' arm_tool:=', LaunchConfiguration('arm_tool'),
        ' wheel_joint_type:=', LaunchConfiguration('wheel_joint_type'),
    ]), value_type=str)

    return LaunchDescription(args + [
        Node(package='robot_state_publisher', executable='robot_state_publisher',
             parameters=[{'robot_description': robot_description}]),
        Node(package='joint_state_publisher_gui', executable='joint_state_publisher_gui',
             condition=IfCondition(LaunchConfiguration('gui'))),
        Node(package='joint_state_publisher', executable='joint_state_publisher',
             condition=UnlessCondition(LaunchConfiguration('gui'))),
        Node(package='rviz2', executable='rviz2',
             arguments=['-d', PathJoinSubstitution([pkg, 'rviz', 'view.rviz'])],
             condition=IfCondition(LaunchConfiguration('rviz'))),
    ])
