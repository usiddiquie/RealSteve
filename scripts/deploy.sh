#!/usr/bin/env bash
# Copy the workspace to the robot PC and build it there, natively.
#
#   scripts/deploy.sh [host]        default host: steve (ssh alias for neobotix@192.168.60.90)
#
# Copies the sources (our packages and src/upstream, already imported on this PC: the robot has no
# vcstool and no access to our GitHub) to ~/Usama/real_steve_ws, then builds with only
# /opt/ros/humble sourced, never the colleagues' ~/steve_ros2_ws. Low priority, 2 jobs: the robot PC
# also runs the drives, and a busy CPU has made them drop out before. Starts nothing on the robot.
set -euo pipefail

WS="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
HOST="${1:-steve}"
DEST=Usama/real_steve_ws

[ -d "$WS/src/upstream" ] || { echo "src/upstream missing: run scripts/build.sh first" >&2; exit 1; }

ssh "$HOST" "mkdir -p ~/$DEST"
rsync -a --delete \
  --exclude build/ --exclude install/ --exclude log/ --exclude .git/ --exclude __pycache__/ \
  "$WS/" "$HOST:$DEST/"

ssh "$HOST" "cd ~/$DEST && env -i HOME=\$HOME PATH=/usr/bin:/bin bash --noprofile --norc -c '
  set -e
  source /opt/ros/humble/setup.bash
  nice -n 19 colcon build --symlink-install --parallel-workers 2 \
    --cmake-args -DCMAKE_BUILD_TYPE=Release --event-handlers console_cohesion- summary+
'"
