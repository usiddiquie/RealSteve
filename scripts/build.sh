#!/usr/bin/env bash
# Build the workspace in a ROS 2 Humble container (same OS and ROS as the robot PC).
#
#   scripts/build.sh            build the image if needed, import upstream repos, colcon build
#   scripts/build.sh --clean    remove build/ install/ log/ first
#   scripts/build.sh --shell    open a shell in the container instead of building
#
# Files are written as your own user, not root. Upstream repos go to src/upstream/ (not tracked).
set -euo pipefail

WS="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
IMAGE=real_steve:humble

clean=0; shell=0
for arg in "$@"; do
  case "$arg" in
    --clean) clean=1 ;;
    --shell) shell=1 ;;
    -h|--help) sed -n '2,8p' "${BASH_SOURCE[0]}" | sed 's/^# \{0,1\}//'; exit 0 ;;
    *) echo "unknown option $arg (see --help)" >&2; exit 1 ;;
  esac
done

docker build -q -t "$IMAGE" -f "$WS/docker/Dockerfile" "$WS" >/dev/null

[ "$clean" -eq 1 ] && rm -rf "$WS/build" "$WS/install" "$WS/log"

run=(docker run --rm --net=host --user "$(id -u):$(id -g)" -e HOME=/tmp -v "$WS":/ws -w /ws)
if [ "$shell" -eq 1 ]; then
  exec "${run[@]}" -it "$IMAGE" bash
fi

"${run[@]}" "$IMAGE" bash -c '
  set -e
  source /opt/ros/humble/setup.bash
  mkdir -p src/upstream
  vcs import src/upstream < real_steve.repos
  colcon build --symlink-install --cmake-args -DCMAKE_BUILD_TYPE=Release
'
