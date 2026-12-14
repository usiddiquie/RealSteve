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
| `urdf/robotiq_2f85.urdf.xacro` | DROID mount, D435i housing, adapter, 2F-85, `gripper_tcp` | robotiq_description, colleagues' measurements |
| `meshes/neobotix/` | base, wheel, caster, cabinet, S300 meshes | neo_simulation2 (MIT), see its README |

## Checked against the robot (2026-12-14)

With `scripts/compare_urdf.py` (all joints at zero):

- **Colleagues' `test`-branch model** (`steve_simulation` dfb4393, arm yaw checked on the real robot
  2026-09-29, `arm_tool:=robotiq_2f_85`): all 39 common links agree within 1 mm / 0.1°. The only
  differences: the 2F-85's mimic joints are `continuous` in the official macro (`revolute` there), and
  ours has one extra frame, `droid_camera_mount_top`.
- **Live `robot_description` on the robot** (colleagues' `dev` branch): base, scanners, casters,
  wheels, cabinet and the arm's base position agree; the arm links differ by 180° because `dev`
  mounts the arm with yaw −90°. `dev` also still has the pan-tilt tower and a D405 wrist mount.
