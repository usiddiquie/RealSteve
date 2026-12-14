# Source on the robot PC for a shell that uses our workspace and only ours:
#
#   source ~/Usama/real_steve_ws/scripts/robot_env.sh
#
# Clears what the colleagues' ~/.bashrc sets (their workspace on the path, their Fast DDS profile).
# ROS_DOMAIN_ID 70 (theirs is 69): while we test, no other PC or program can reach our nodes, and
# nothing of theirs can command our base. Over the cable a PC finds the robot without any profile.
# To join their domain instead: ROS_DOMAIN_ID_REAL_STEVE=69 source .../robot_env.sh

_real_steve_ws="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
_real_steve_domain="${ROS_DOMAIN_ID_REAL_STEVE:-70}"

# a clean ROS environment: drop every overlay, then Humble, then us
unset AMENT_PREFIX_PATH CMAKE_PREFIX_PATH COLCON_PREFIX_PATH PYTHONPATH LD_LIBRARY_PATH ROS_PACKAGE_PATH
unset FASTRTPS_DEFAULT_PROFILES_FILE ROS_DISCOVERY_SERVER ROS_LOCALHOST_ONLY
export PATH="$(echo "$PATH" | tr ':' '\n' | grep -v -e '/opt/ros/' -e 'steve_ros2_ws' -e 'real_steve_ws' | paste -sd:)"
source /opt/ros/humble/setup.bash
source "$_real_steve_ws/install/setup.bash"

export ROS_DOMAIN_ID="$_real_steve_domain"
export RMW_IMPLEMENTATION=rmw_fastrtps_cpp
echo "[real_steve] $_real_steve_ws, ROS_DOMAIN_ID $ROS_DOMAIN_ID"
unset _real_steve_ws _real_steve_domain
