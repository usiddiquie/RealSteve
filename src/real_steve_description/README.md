# real_steve_description

Steve's robot model: Neobotix MPO-700 base with two SICK S300 scanners, the arm cabinet, a UR5e
a Robotiq 2F-85 on the DROID wrist-camera mount, and the ZED 2i camera tower behind the arm. No pan-tilt
tower (it is not on the robot).

```bash
scripts/run.sh ros2 launch real_steve_description view.launch.py     # RViz with joint sliders
xacro urdf/real_steve.urdf.xacro arm_tool:=none                       # just the URDF
```

| Argument | Default | |
|---|---|---|
| `arm_tool` | `robotiq_2f85` | or `none` (ends at `ur5etool0`) |
| `camera_tower` | `true` | `false`: without the ZED 2i tower |
| `wheel_joint_type` | `fixed` | `continuous`: wheels and casters follow `/joint_states` |
| `kinematics_params` | `config/ur5e_calibration.yaml`: this arm's factory calibration (read 2026-12-14) | another calibration file, e.g. UR's nominal `ur_description/config/ur5e/default_kinematics.yaml` |

| File | Contents | Source |
|---|---|---|
| `urdf/mpo_700.urdf.xacro` | base, scanners, 4 omnidrive modules | neo_simulation2 (MIT) |
| `urdf/ur5e_arm.urdf.xacro` | cabinet, UR5e (`tf_prefix` `ur5e`) at x 0.133, z 0.416 from `cabinet_link`, yaw +90° | neo_simulation2, ur_description |
| `urdf/robotiq_2f85.urdf.xacro` | DROID mount, D435i housing, `gripper_camera_link`, adapter, 2F-85, `gripper_tcp` | robotiq_description, colleagues' measurements, our camera calibration (2026-12-15) |
| `urdf/camera_tower.urdf.xacro` | ZED 2i tower: collision box, `tower_camera_link`, `tower_camera_left_optical_frame` | tower: tape; camera: calibration 2026-12-26 |
| `meshes/neobotix/` | base, wheel, caster, cabinet, S300 meshes | neo_simulation2 (MIT), see its README |

## Gripper camera frame

`gripper_camera_link` (the D435i's ROS `camera_link`) is fixed to `ur5etool0` at our calibration of
2026-12-15; the camera driver (`real_steve_bringup camera.launch.py`) adds the depth and colour
frames below it. `ur5etool0` → `gripper_camera_color_optical_frame`: xyz (−0.03652, −0.08741,
0.01333) m, quaternion xyzw (−0.188934, −0.012472, −0.007235, 0.981884). Method and checks: the
calibration section of the `real_steve_bringup` README.

## Camera tower (2026-12-26)

A 4 x 4 cm profile 0.32 m behind the arm base, with a ZED 2i on top (mount top 0.47 m above the cabinet) that
looks to the robot's right (-y), 29.5° down. The collision box covers the profile, both mounts and the camera:
22 x 14 x 50 cm (x, y, z), reaching 12 cm behind the tower's centre and 10 cm in front of it.

The camera frames are **calibrated** (2026-12-26): an A4 ChArUco board in 6 places, 1.30 to 1.85 m from the ZED,
seen by both its eyes and by the wrist camera from 26 arm poses; one least-squares fit over all pixels, with a
small arm error per pose (0.05°, 0.5 mm). The left eye is at (-0.073, -0.033, 1.212) m in `base_link`, ± 2 mm
and ± 0.1° (1 sd). With each place left out of the fit in turn, ZED and arm put the board 1.5, 2.5, 6.4, 2.9, 7.0
and 1.7 mm apart: the worst are the place at the left (mostly depth) and the farthest one (1.85 m, outside the
distances of the others). Calibrate again whenever the mount or the camera was touched.

The same fit says the wrist camera has turned about 0.5° on its mount since its calibration of 2026-12-15 (above);
that is **not** yet in the model.

`scripts/check_arm_path.py` (clearances from the collision meshes, arm joints pan, lift, elbow, wrist 1-3); it also checks the
gripper and its camera against the forearm and wrist 1, which touch with the elbow folded and the hand tilted, e.g. at
`[-2.332, -1.155, 2.534, -3.626, -2.693, -2.741]`; cables and plugs are not in the model):

| Pose or move | to the tower's box |
|---|---|
| forward `[-1.571, -1.571, 1.571, -1.571, -1.571, -3.066]` → right side (pan -3.142) | 16 cm at least |
| parked pose until 2026-12-19 `[-0.003, -1.563, 2.615, -1.136, -0.013, 0.165]` | 1 cm: **do not use** |
| pose found on 2026-12-26 `[0.258, -1.452, 2.596, -1.208, -0.098, -3.066]` | the gripper inside it: **do not use** |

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
