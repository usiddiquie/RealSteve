"""The MPO-700 base: relayboard, kinematics and the CAN node for the 8 wheel motors.

    ros2 launch real_steve_bringup base.launch.py

At start the CAN node homes the casters: all four turn to their home angle (the wheels do not drive).
Needs can0 up (system/enable_can0.sh) and /dev/neo-relayboard (system/99-usb-serial.rules).

Topics: cmd_vel (in), odom + TF odom->base_link, battery_state, emergency_stop_state, state.
The wheel joint states go to base/joint_states (not /joint_states): the kinematics node reads only
wheel joints from there, so the arm's 500 Hz joint states cannot crowd out the wheel ones.
"""
from launch import LaunchDescription
from launch_ros.actions import Node
from launch_ros.substitutions import FindPackageShare
from launch.substitutions import PathJoinSubstitution


def generate_launch_description():
    config = FindPackageShare('real_steve_bringup')
    omnidrive = PathJoinSubstitution([config, 'config', 'omnidrive.yaml'])
    relayboard = PathJoinSubstitution([config, 'config', 'relayboard_v2.yaml'])
    wheel_states = [('joint_states', 'base/joint_states'), ('joint_states_raw', 'base/joint_states_raw')]

    return LaunchDescription([
        Node(package='neo_relayboard_v2-2', executable='neo_relayboard_node',
             name='relayboard', output='screen', parameters=[relayboard]),
        Node(package='neo_kinematics_omnidrive2', executable='neo_omnidrive_node',
             name='omnidrive', output='screen', parameters=[omnidrive], remappings=wheel_states),
        Node(package='neo_kinematics_omnidrive2', executable='neo_omnidrive_socketcan_node',
             name='omnidrive_can', output='screen', parameters=[omnidrive], remappings=wheel_states),
    ])
