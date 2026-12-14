#!/usr/bin/env bash
# Run a command in the build container with the workspace sourced and this PC's display, e.g.
#
#   scripts/run.sh ros2 launch real_steve_description view.launch.py
#   scripts/run.sh                      (a shell)
#
# Build first with scripts/build.sh. Uses the host network, so ROS 2 traffic reaches the robot.
set -euo pipefail

WS="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
IMAGE=real_steve:humble

[ -f "$WS/install/setup.bash" ] || { echo "not built yet: scripts/build.sh" >&2; exit 1; }
[ $# -gt 0 ] || set -- bash

tty=(); [ -t 0 ] && tty=(-it)
exec docker run --rm "${tty[@]}" --net=host --ipc=host \
  --user "$(id -u):$(id -g)" -e HOME=/tmp \
  -e DISPLAY="${DISPLAY:-}" -e QT_X11_NO_MITSHM=1 -v /tmp/.X11-unix:/tmp/.X11-unix:ro \
  ${XAUTHORITY:+-e XAUTHORITY=/tmp/.Xauthority -v "$XAUTHORITY":/tmp/.Xauthority:ro} \
  -e ROS_DOMAIN_ID="${ROS_DOMAIN_ID:-0}" \
  -v "$WS":/ws -w /ws "$IMAGE" \
  bash -c 'source /opt/ros/humble/setup.bash && source install/setup.bash && exec "$@"' bash "$@"
