"""The gripper camera: RealSense D435i on the wrist, realsense2_camera from apt.

    ros2 launch real_steve_bringup camera.launch.py

Topics under /gripper_camera/camera: color/image_raw, depth/image_rect_raw,
aligned_depth_to_color/image_raw (16-bit, mm), each with camera_info, and extrinsics/depth_to_color.
Frames: the driver publishes gripper_camera_link -> gripper_camera_{depth,color}_{frame,optical_frame};
gripper_camera_link itself comes from the robot model (description.launch.py), at our calibration.
"""
from launch import LaunchDescription
from launch.substitutions import PathJoinSubstitution
from launch_ros.actions import Node
from launch_ros.substitutions import FindPackageShare


def generate_launch_description():
    config = PathJoinSubstitution([FindPackageShare('real_steve_bringup'), 'config', 'camera.yaml'])
    return LaunchDescription([
        Node(package='realsense2_camera', executable='realsense2_camera_node', namespace='gripper_camera',
             name='camera', output='screen', parameters=[config]),
    ])
