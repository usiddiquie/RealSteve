"""robot_state_publisher with Steve's model: /robot_description and the robot's TF.

    ros2 launch real_steve_bringup description.launch.py [arm_tool:=robotiq_2f85|none]
        [wheel_joint_type:=fixed|continuous] [kinematics_params:=<ur_calibration output>]
"""
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument
from launch.substitutions import Command, LaunchConfiguration, PathJoinSubstitution
from launch_ros.actions import Node
from launch_ros.parameter_descriptions import ParameterValue
from launch_ros.substitutions import FindPackageShare


def generate_launch_description():
    args = [
        DeclareLaunchArgument('arm_tool', default_value='robotiq_2f85',
                              description='robotiq_2f85 or none'),
        DeclareLaunchArgument('wheel_joint_type', default_value='fixed',
                              description='fixed or continuous'),
        DeclareLaunchArgument(
            'kinematics_params',
            default_value=PathJoinSubstitution(
                [FindPackageShare('ur_description'), 'config', 'ur5e', 'default_kinematics.yaml']),
            description="the arm's calibration (ur_calibration output)"),
    ]
    robot_description = ParameterValue(Command([
        'xacro ',
        PathJoinSubstitution([FindPackageShare('real_steve_description'), 'urdf', 'real_steve.urdf.xacro']),
        ' arm_tool:=', LaunchConfiguration('arm_tool'),
        ' wheel_joint_type:=', LaunchConfiguration('wheel_joint_type'),
        ' kinematics_params:=', LaunchConfiguration('kinematics_params'),
    ]), value_type=str)

    return LaunchDescription(args + [
        Node(package='robot_state_publisher', executable='robot_state_publisher',
             name='robot_state_publisher', output='screen',
             parameters=[{'robot_description': robot_description}]),
    ])
