# real_steve_ws

Our own minimal ROS 2 Humble workspace for Steve, the mobile manipulator: a Neobotix MPO-700 base
with a UR5e arm and a Robotiq 2F-85 gripper. Three packages of our own, the official Neobotix
drivers (unmodified, pinned) and apt packages. Nothing from the colleagues' `steve_*` repositories.

| Package | Contents | Status |
|---|---|---|
| `real_steve_description` | robot model: MPO-700 base, UR5e turned +90°, 2F-85, two S300 scanners, gripper camera frame, ZED 2i camera tower | done, checked against the robot (Phase 2); gripper camera calibrated 2026-12-15, tower camera 2026-12-26 |
| `real_steve_bringup` | launch files and configs: base, scanners, joystick, arm, Fast DDS | base, joystick, scanners, arm and gripper camera done and tested on the robot (Phases 3–6, camera 2026-12-15) |
| `real_steve_gripper` | 2F-85 through the Robotiq URCap socket: `GripperCommand` action, finger joint state | done, tested on the robot (Phase 6) |

Upstream (`real_steve.repos`, imported to `src/upstream/`): `neo_relayboard_v2-2`,
`neo_kinematics_omnidrive2`, `neo_sick_s300-2` (branch humble), `neo_msgs2`, `neo_srvs2`,
`neo_common2`. From apt: see `apt-packages.txt`.

## Build (on a PC, in Docker)

```bash
scripts/build.sh            # image + import upstream + colcon build
scripts/build.sh --clean    # from scratch
scripts/build.sh --shell    # a shell in the build container
scripts/run.sh ros2 launch real_steve_description view.launch.py   # any command, with display
```

The container is Ubuntu 22.04 + ROS 2 Humble, like the robot PC, and writes files as your user.

## Layout

```
real_steve_ws/
├── real_steve.repos     upstream source repos, pinned
├── apt-packages.txt     everything from apt
├── docker/Dockerfile    build environment
├── scripts/           build.sh, run.sh, compare_urdf.py, check_arm_path.py
├── system/              robot PC setup outside ROS (udev, CAN)
└── src/
    ├── real_steve_description/
    ├── real_steve_bringup/
    ├── real_steve_gripper/
    └── upstream/        (vcs import, not tracked)
```

On the robot the workspace lives in `~/Usama/real_steve_ws`, next to (never inside or instead of) the
colleagues' `~/steve_ros2_ws`.
