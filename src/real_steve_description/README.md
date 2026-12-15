# real_steve_description

Steve's robot model: Neobotix MPO-700 base with two SICK S300 scanners, the arm cabinet, a UR5e
and a Robotiq 2F-85 on the DROID wrist-camera mount. No pan-tilt tower (it is not on the robot).

```bash
scripts/run.sh ros2 launch real_steve_description view.launch.py     # RViz with joint sliders
xacro urdf/real_steve.urdf.xacro arm_tool:=none                       # just the URDF
```

| Argument | Default | |
|---|---|---|
| `arm_tool` | `robotiq_2f85` | or `none` (ends at `ur5etool0`) |
| `wheel_joint_type` | `fixed` | `continuous`: wheels and casters follow `/joint_states` |
| `kinematics_params` | `config/ur5e_calibration.yaml`: this arm's factory calibration (read 2026-12-14) | another calibration file, e.g. UR's nominal `ur_description/config/ur5e/default_kinematics.yaml` |

| File | Contents | Source |
|---|---|---|
| `urdf/mpo_700.urdf.xacro` | base, scanners, 4 omnidrive modules | neo_simulation2 (MIT) |
| `urdf/ur5e_arm.urdf.xacro` | cabinet, UR5e (`tf_prefix` `ur5e`) at x 0.133, z 0.416 from `cabinet_link`, yaw +90° | neo_simulation2, ur_description |
| `urdf/robotiq_2f85.urdf.xacro` | DROID mount, D435i housing, `gripper_camera_link`, adapter, 2F-85, `gripper_tcp` | robotiq_description, colleagues' measurements, our camera calibration (2026-12-15) |
| `meshes/neobotix/` | base, wheel, caster, cabinet, S300 meshes | neo_simulation2 (MIT), see its README |

## Gripper camera frame

`gripper_camera_link` (the D435i's ROS `camera_link`) is fixed to `ur5etool0` at our calibration of
2026-12-15; the camera driver (`real_steve_bringup camera.launch.py`) adds the depth and colour
frames below it. `ur5etool0` → `gripper_camera_color_optical_frame`: xyz (−0.03652, −0.08741,
0.01333) m, quaternion xyzw (−0.188934, −0.012472, −0.007235, 0.981884). Method and checks: the
calibration section of the `real_steve_bringup` README.

## Gripper offset

The adapter and gripper sit 4 mm along −x of `ur5etool0` (`droid_camera_mount_top_joint`), so
`gripper_tcp` is at (−0.004, 0, 0.163) m in `ur5etool0`. Measured 2026-12-15: closing the fingers on
a free 5 cm cube pushed it 3.5 and 3.7 mm towards −x of tool0, in two grasps whose closing axes were
90° apart on the table, and the fingers' outlines in the wrist camera are 4 mm off the same way.

## Checked against the robot (2026-12-14)

With `scripts/compare_urdf.py` (all joints at zero):

- **Colleagues' `test`-branch model** (`steve_simulation` dfb4393, arm yaw checked on the real robot
  2026-09-29, `arm_tool:=robotiq_2f_85`): all 39 common links agree within 1 mm / 0.1°. The only
  differences: the 2F-85's mimic joints are `continuous` in the official macro (`revolute` there), and
  ours has one extra frame, `droid_camera_mount_top`.
- **Live `robot_description` on the robot** (colleagues' `dev` branch): base, scanners, casters,
  wheels, cabinet and the arm's base position agree; the arm links differ by 180° because `dev`
  mounts the arm with yaw −90°. `dev` also still has the pan-tilt tower and a D405 wrist mount.
