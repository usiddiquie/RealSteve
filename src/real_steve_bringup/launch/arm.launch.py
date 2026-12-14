"""The UR5e: UR's ROS 2 driver (ur_robot_driver from apt) with this arm's calibration.

    ros2 launch real_steve_bringup arm.launch.py [robot_ip:=192.168.1.102] [headless_mode:=false]

What ur_robot_driver's own ur_control.launch.py starts, minus its robot_state_publisher (ours publishes
the whole robot, description.launch.py), RViz, the URScript topic and tool communication (the gripper
goes through the URCap's socket instead, Phase 6).

The driver controls the arm only while a program with the External Control node runs on the UR:
/programs/external_control.urp, host 192.168.1.10 (this PC), port 50002. The UR is in remote control
mode, so its pendant cannot start programs; start it through the dashboard once the driver runs:

    ros2 service call /dashboard_client/play std_srvs/srv/Trigger
    ros2 service call /dashboard_client/stop std_srvs/srv/Trigger     # hand control back, arm holds

Controllers: the broadcasters (joint states on /joint_states at 500 Hz, speed scaling, I/O, F/T, TCP
pose) and scaled_joint_trajectory_controller. It only moves the arm on a goal; when the program stops,
controller_stopper deactivates it so the arm does not jump to an old goal when the program restarts.
"""
import yaml

from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, IncludeLaunchDescription, OpaqueFunction
from launch.launch_description_sources import AnyLaunchDescriptionSource
from launch.substitutions import Command, FindExecutable, LaunchConfiguration, PathJoinSubstitution
from launch_ros.actions import Node
from launch_ros.parameter_descriptions import ParameterFile, ParameterValue
from launch_ros.substitutions import FindPackageShare

UR_TYPE = 'ur5e'
TF_PREFIX = 'ur5e'  # joint and link names as in real_steve_description: ur5eshoulder_pan_joint, ...
BROADCASTERS = ['joint_state_broadcaster', 'io_and_status_controller', 'speed_scaling_state_broadcaster',
                'force_torque_sensor_broadcaster', 'tcp_pose_broadcaster', 'ur_configuration_controller']
JOINT_CONTROLLER = 'scaled_joint_trajectory_controller'


def launch_setup(context):
    robot_ip = LaunchConfiguration('robot_ip')
    headless_mode = LaunchConfiguration('headless_mode')
    ur_description = FindPackageShare('ur_description')
    ur_driver = FindPackageShare('ur_robot_driver')
    ur_config = PathJoinSubstitution([ur_description, 'config', UR_TYPE])
    update_rate_file = PathJoinSubstitution([ur_driver, 'config', UR_TYPE + '_update_rate.yaml'])
    with open(update_rate_file.perform(context)) as f:  # 500 Hz
        update_rate = yaml.safe_load(f)['controller_manager']['ros__parameters']['update_rate']
    # ur_controllers.yaml uses $(var tf_prefix) and $(var update_rate)
    context.launch_configurations['tf_prefix'] = TF_PREFIX
    context.launch_configurations['update_rate'] = str(update_rate)

    # The ros2_control description of the arm alone, for the controller manager: UR's own xacro with
    # this arm's calibration. Its links are the same as in our model (same macro, same tf_prefix).
    arm_description = ParameterValue(Command([
        FindExecutable(name='xacro'), ' ', PathJoinSubstitution([ur_description, 'urdf', 'ur.urdf.xacro']),
        ' name:=', UR_TYPE, ' ur_type:=', UR_TYPE, ' tf_prefix:=', TF_PREFIX,
        ' robot_ip:=', robot_ip, ' headless_mode:=', headless_mode,
        ' kinematics_params:=', LaunchConfiguration('kinematics_params'),
        ' joint_limit_params:=', PathJoinSubstitution([ur_config, 'joint_limits.yaml']),
        ' physical_params:=', PathJoinSubstitution([ur_config, 'physical_parameters.yaml']),
        ' visual_params:=', PathJoinSubstitution([ur_config, 'visual_parameters.yaml']),
        ' safety_limits:=true safety_pos_margin:=0.15 safety_k_position:=20',
        ' use_fake_hardware:=false use_tool_communication:=false',
        ' script_filename:=', PathJoinSubstitution(
            [FindPackageShare('ur_client_library'), 'resources', 'external_control.urscript']),
        ' input_recipe_filename:=', PathJoinSubstitution([ur_driver, 'resources', 'rtde_input_recipe.txt']),
        ' output_recipe_filename:=', PathJoinSubstitution([ur_driver, 'resources', 'rtde_output_recipe.txt']),
    ]), value_type=str)

    def spawner(controllers, active=True):
        return Node(package='controller_manager', executable='spawner', output='screen',
                    arguments=['--controller-manager', '/controller_manager',
                               '--controller-manager-timeout', '30']
                    + ([] if active else ['--inactive']) + controllers)

    return [
        Node(package='ur_robot_driver', executable='ur_ros2_control_node', output='screen',
             parameters=[{'robot_description': arm_description},
                         update_rate_file,
                         ParameterFile(PathJoinSubstitution([ur_driver, 'config', 'ur_controllers.yaml']),
                                       allow_substs=True),
                         {'verify_payload_on_set': True}]),
        IncludeLaunchDescription(
            AnyLaunchDescriptionSource(PathJoinSubstitution([ur_driver, 'launch', 'ur_dashboard_client.launch.py'])),
            launch_arguments={'robot_ip': robot_ip}.items()),
        Node(package='ur_robot_driver', executable='controller_stopper_node', name='controller_stopper',
             output='screen',
             parameters=[{'headless_mode': headless_mode, 'joint_controller_active': True,
                          'consistent_controllers': BROADCASTERS}]),
        spawner(BROADCASTERS + [JOINT_CONTROLLER]),
    ]


def generate_launch_description():
    return LaunchDescription([
        DeclareLaunchArgument('robot_ip', default_value='192.168.1.102'),
        DeclareLaunchArgument('headless_mode', default_value='false',
                              description='true: the driver sends its program itself, no external_control.urp'),
        DeclareLaunchArgument(
            'kinematics_params',
            default_value=PathJoinSubstitution(
                [FindPackageShare('real_steve_description'), 'config', 'ur5e_calibration.yaml'])),
        OpaqueFunction(function=launch_setup),
    ])
