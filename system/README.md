# Robot PC system setup

Copies of the robot PC's setup outside ROS, recorded 2026-12-14. Nothing here is installed by the
build; they document what the robot needs and are installed by hand (or by a later script).

| File | On the robot | Does |
|---|---|---|
| `99-usb-serial.rules` | `/etc/udev/rules.d/` | `/dev/neo-relayboard`, `/dev/neo-s300-1`, `/dev/neo-s300-2` by FTDI model |
| `enable_can0.sh` | `/opt/neobotix/tools/`, run by root's crontab at boot | `can0` (PEAK PCAN-USB) at 1 Mbit/s, txqueuelen 100 |

Notes:
- `/dev/neo-s300-2` matches any FTDI 6001/6015 device, e.g. the Ability Hand's cable. Our scanner
  config opens the back scanner by serial instead:
  `/dev/serial/by-id/usb-FTDI_USB-RS422_Cable_FT75P0SM-if00-port0`.
- The robot's own Ethernet setup (NetworkManager): `enp0s31f6` shared 192.168.60.90/24 (DHCP for
  laptops), `enp2s0` 192.168.1.10/24 to the UR controller at 192.168.1.102.
- Autostart (Phase 7) will get its own script here.
