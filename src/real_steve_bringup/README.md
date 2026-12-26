# real_steve_bringup

Launch files and configuration that start Steve's hardware.

| Launch | Starts |
|---|---|
| `bringup.launch.py` | everything switched on: `description` always, `base:=true`, `teleop:=true` |
| `description.launch.py` | `robot_state_publisher` with `real_steve_description` |
| `base.launch.py` | relayboard, kinematics (`omnidrive`), CAN node (`omnidrive_can`) |
| `scanners.launch.py` | both S300 drivers + angle filters: `lidar_<n>/scan`, `lidar_<n>/scan_filtered` |
| `arm.launch.py` | UR5e driver (apt) with our calibration: controllers, dashboard client, controller stopper |
| `gripper.launch.py` | `real_steve_gripper`: 2F-85 over the Robotiq URCap socket, `/gripper_controller/gripper_cmd` |
| `teleop.launch.py` | `joy_node` → `joy_guard` → `teleop_twist_joy` (F710, hold RB to drive) |
| `camera.launch.py` | D435i gripper camera (`realsense2_camera`): `/gripper_camera/camera/*`; in `bringup.launch.py` only with `camera:=true` |

| Config | For |
|---|---|
| `omnidrive.yaml` | both kinematics nodes: wheel geometry, CAN IDs, home offsets, heartbeat 20 |
| `relayboard_v2.yaml` | relayboard: port, battery, all relayboard drives off |
| `scanners.yaml` | S300 ports (back one by serial number), frames, ±2.27 rad kept |
| `teleop.yaml` | joystick mapping and speeds (0.3 m/s, 0.4 rad/s) |
| `camera.yaml` | D435i: serial number, depth + colour 640×480 @ 15 Hz, aligned depth, frame prefix `gripper_camera` |

Only one bringup may run on the robot: two nodes on the same CAN bus or serial port interfere.

## On the robot

```bash
scripts/deploy.sh                                     # on the PC: copy + build in ~/Usama/real_steve_ws
ssh steve
source ~/Usama/real_steve_ws/scripts/robot_env.sh     # only our workspace, ROS_DOMAIN_ID 70
screen -S bringup -X quit                             # stop the colleagues' bringup first
screen -S real_steve -L -Logfile ~/Usama/real_steve.log -dm \
  bash -c 'source ~/Usama/real_steve_ws/scripts/robot_env.sh && ros2 launch real_steve_bringup bringup.launch.py'
screen -S real_steve -X quit                          # stop ours
bash ~/ROS_AUTOSTART.sh                               # give the robot back: the colleagues' bringup
```

At every start the casters home: all four turn to their home angle.

## Phase 3 test: base and joystick

Someone at the robot with the E-stop in reach and the F710 (D mode); the area around the robot clear,
since the wheels stay on the floor. Each step is checked before the next.

1. **Stop the colleagues' bringup**; no `neo_*` process is left.
2. **Start ours.** The casters home; the log shows no motor errors.
3. **Without motion**: `/odom` and `base/joint_states` at ~100 Hz, `emergency_stop_state` free, battery
   voltage, TF `odom` → `base_link`.
4. **E-stop**: pressed, the motors stop (log); released, "Reactivating motors".
5. **Joystick, still without motion**: `/joy` changes with RB and the sticks; `/cmd_vel` only while RB
   is held.
6. **Drive**, short and slow: forward, back, sideways, turn. Releasing RB stops the base.
7. **Lost receiver**: switch the pad off while driving slowly; the base stops within 0.2 s.
8. **Give the robot back**: stop ours, restart the colleagues' bringup.

### Result, 2026-12-14

Passed on the robot, with the wheels on the floor (short moves on a short cable): casters home in ~5 s,
forward / back / sideways / turning with odometry following, no `/cmd_vel` without RB, E-stop three
times (motors off, commands ignored, back ~0.1 s after the relayboard reports free), pad switched off
while driving (the receiver reports everything released at once: the base stops).

Found: when the receiver re-connects (the X/D switch flipped), the sticks can read fully deflected
(1.0) until touched, and RB alone then drove at full scale (0.3 m/s, 0.4 rad/s). Fixed with
`joy_guard` (`scripts/joy_guard.py`): locked at start, after a gap in `/joy` and in X mode; unlocks on
centred sticks with no button pressed. Replaying the day's recorded `/joy` through it: every
intended drive passes unchanged, every one of the unintended ones (X mode, stale sticks) is blocked.
Live on the robot (2026-12-14, E-stop pressed): the X/D switch flipped, the guard locked on X mode;
back in D mode the sticks read 1.0, RB was held for 3 s, and nothing reached `/cmd_vel`.

**Driving after start or a receiver reconnect: let go of everything once** (the log says
`joystick unlocked`), then hold RB.

During an E-stop the drives report "under voltage" and "failure latched": the E-stop cuts their power.
Releasing it needs the key switch; the nodes recover by themselves.

## Phase 4 test: scanners, 2026-12-14

Both S300 at 12.7 Hz (raw and filtered). Both scans projected into `base_link` with our model agree
where they see the same surfaces: median 3.2 cm; the best rigid fit of lidar_2 onto lidar_1 would move
it 1.2 cm, 1.4 cm and 0.7°, within the scanners' own noise, so the model is unchanged. A person standing
in front of the robot appeared at +x, one standing on its left at +y: lidar_1 is front left, lidar_2
back right, as in the model.

## Phase 5 test: arm, 2026-12-14

The driver connects and accepts our calibration (checksum `calib_443915221255778576`). Broadcasters come
up active, and `/joint_states` runs at 500 Hz with the model's joint names. Our model's `ur5ebase` →
`ur5etool0` agrees with the UR's own TCP pose to 0.01 mm and 0.004°. `external_control.urp` started with
the dashboard's `play`. The trajectory controller turned `ur5ewrist_3_joint` by +0.1000 rad and back in
4 s; every other joint moved less than 0.00005 rad. After `stop`, `controller_stopper` deactivated the
trajectory controller.

**The arm needs the base bringup.** Until the relayboard node talks to the relayboard (the Neobotix
display shows "please wait" until then), its safety output keeps the UR in `SAFEGUARD_STOP`. Start the
whole bringup, not the arm alone.

Running the arm:

```bash
ros2 service call /dashboard_client/play std_srvs/srv/Trigger    # start external_control.urp
ros2 service call /dashboard_client/stop std_srvs/srv/Trigger    # stop it
```

The UR is in remote control mode: the pendant cannot start programs, the dashboard can.

## Phase 6 test: gripper, 2026-12-14

Through `/gripper_controller/gripper_cmd` (GripperCommand, knuckle angle 0 open … 0.7929 rad closed,
`max_effort` in N): 0.4 rad reached 0.401; open 0.009; closed on nothing 0.712 (the fingers meet before
0.7929); closed on a hand-held object at 40 N stopped at 0.348 rad with `stalled: true`. The knuckle
joint is on `/joint_states` at 20 Hz and the model's fingers follow it.

What it took:

- The URCap addresses grippers by Modbus ID, per connection. Steve's 2F-85 has **ID 4** (`GET SID` →
  `[4]`); without `SET SID 4` every register reads `?`. `real_steve_gripper` sends it on every connect.
- The gripper had a fault (red LED) and the URCap had lost it: restarting the UR controller and pressing
  **Connect** in the pendant's UR+ toolbar (Robotiq) brought it back (blue LED).
- The UR driver must run without tool communication (`arm.launch.py` does): with it, the driver's
  script takes the tool's RS-485 from the URCap. The colleagues' `dev` bringup turns it on.
- After a UR controller restart the UR driver does not reconnect: restart our bringup.

Activation (`/gripper_controller/activate`) is never automatic: it opens and closes the gripper fully.

## Gripper camera and its calibration, 2026-12-15

**Camera.** RealSense D435i, serial 141722078001, firmware 5.14.0. It is on **USB 2.1** (port `1-3.1`,
behind a hub), so depth and colour together run at 640×480 @ 15 Hz (measured 14–15 Hz each); higher
modes need USB 3. Factory intrinsics, no distortion:

| Stream | fx | fy | cx | cy | FOV |
|---|---|---|---|---|---|
| colour 640×480 | 604.140 | 603.596 | 318.468 | 241.007 | 55.8° × 43.4° |
| colour 1280×720 | 906.210 | 905.393 | 637.703 | 361.511 | 70.5° × 43.4° |
| depth 640×480 | 385.065 | 385.065 | 321.432 | 232.365 | 79.5° × 63.9° |

Depth to colour (factory): 14.9 mm along x, rotation under 0.5°. Depth units 1 mm.

**Calibration of the camera on the wrist, 2026-12-26 (in the model).** Since 2026-12-15 the camera had turned 0.6° on
its mount, and on 2026-12-26 it turned another 0.9° when it pressed against the forearm (`check_arm_path.py` now
checks that). New: the A4 ChArUco board of the tower camera's calibration, 12 arm poses 0.45 to 1.1 m from it, in one fit
with that calibration's 6 places (board size, focal length and ZED pose shared).

| Check | result |
|---|---|
| each half of the 12 views predicted from the other half | 0.36 px (0.3–0.7 mm at 0.45–1.1 m, along the image) |
| error of the pose (1 sd) | about 1 mm, 0.1° |
| focal length against the factory value | −0.8 ± 0.13 % |

The pose is the one that goes with the lower focal length. The driver still publishes the factory intrinsics: at the image's
edge, 0.5 m away, that puts a point about 2 mm too far in. With the factory focal length the fit would move the camera
3.5 mm along its axis instead and predict the views equally well (0.37 px). After any contact calibrate again.

**The one before, 2026-12-15.** Robot facing the table (top 0.72 m above the floor), a
5 cm cube on the robot's centre line about 0.67 m ahead. The arm went through the colleagues' 8
calibration poses (`steve_ros2_ws` branch `test`, `scripts/gripper_camera_calib_poses.sh`) plus
their home pose, each one slow joint move with someone at the E-stop; at every stop colour + depth
were saved. One least-squares fit for the camera pose in `ur5etool0`, the table plane and the cube's
top centre: every table point lies on one plane and the cube's top centre is the same point in every
view. The table was not assumed level.

| Check | colleagues' 2026-11-11 pose | ours, 2026-12-15 |
|---|---|---|
| cube top centre, scatter between views | 5–14 mm | 0.7–2.3 mm |
| table height per view, mean offset | −5.6 … +5.4 mm | −1.1 … +0.6 mm |
| table slope (free in the fit) | changes per view, up to 2.8° | 0.07° / 0.04° |
| table height | 0.722 m | 0.718 m (tape: 0.72 m) |

Leaving any one view out moves the result by at most 1.6 mm and 0.15°. The result differs from the
2026-11-11 pose by 4.2 mm and 1.85°, mostly in the camera's tilt. These checks use the same views as
the fit; a level table at the taped height is the independent sign. Not yet measured: the error when
the gripper goes to a point the camera found.
