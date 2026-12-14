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

| Config | For |
|---|---|
| `omnidrive.yaml` | both kinematics nodes: wheel geometry, CAN IDs, home offsets, heartbeat 20 |
| `relayboard_v2.yaml` | relayboard: port, battery, all relayboard drives off |
| `scanners.yaml` | S300 ports (back one by serial number), frames, ±2.27 rad kept |
| `teleop.yaml` | joystick mapping and speeds (0.3 m/s, 0.4 rad/s) |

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
