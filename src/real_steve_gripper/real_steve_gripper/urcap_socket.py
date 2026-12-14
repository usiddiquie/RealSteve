"""Client for the Robotiq URCap's gripper socket on the UR controller (TCP port 63352).

The URCap owns the gripper (tool connector: 24 V, RS-485) and exposes its registers as text:

    SET SID 4\\n         -> "ack"           select the gripper (its Modbus ID; GET SID lists them), per connection
    GET POS\\n           -> "POS 123\\n"     ("POS ?" when no gripper with the selected ID answers)
    SET POS 255 GTO 1\\n -> "ack"

Replies end with a newline, except "ack" and "?" ones: a reply is complete at a newline or when nothing
more arrives for a moment. Steve's 2F-85 has ID 4, not Robotiq's default 9 (URCap DCU-2.0.0, 2026-12-14).

Registers used here (all 0-255 unless noted):
    ACT  activation request (1 = activate)       STA  status: 0 reset, 1 activating, 3 active
    GTO  go to the requested position             PRE  position request echoed by the gripper
    POS  finger position: 0 open, 255 closed      SPE  speed, FOR  force
    OBJ  0 moving, 1 stopped by object while opening, 2 ... while closing, 3 at requested position
    FLT  fault code, 0 = none
"""
import socket
import threading

POSITION_MAX = 255

OBJ_MOVING = 0
OBJ_CONTACT_OPENING = 1
OBJ_CONTACT_CLOSING = 2
OBJ_AT_POSITION = 3


class URCapError(RuntimeError):
    pass


class URCapGripper:
    def __init__(self, host, port=63352, gripper_id=4, timeout=2.0, quiet=0.05):
        self.host, self.port, self.gripper_id, self.timeout = host, port, gripper_id, timeout
        self.quiet = quiet  # [s] no more bytes for this long: the reply is complete
        self._sock = None
        self._lock = threading.Lock()

    def connect(self):
        self.close()
        self._sock = socket.create_connection((self.host, self.port), timeout=self.timeout)
        reply = self._exchange(f'SET SID {self.gripper_id}')
        if reply != 'ack':
            self.close()
            raise URCapError(f'SET SID {self.gripper_id}: reply {reply!r}')

    def close(self):
        if self._sock is not None:
            try:
                self._sock.close()
            finally:
                self._sock = None

    @property
    def connected(self):
        return self._sock is not None

    def _exchange(self, line):
        self._sock.settimeout(self.timeout)
        self._sock.sendall((line + '\n').encode())
        reply = b''
        while not reply.endswith(b'\n'):
            try:
                chunk = self._sock.recv(256)
            except socket.timeout:
                if reply:
                    break  # "ack" and "... ?" come without a newline
                raise
            if not chunk:
                raise URCapError('connection closed by the UR')
            reply += chunk
            self._sock.settimeout(self.quiet)
        return reply.decode().strip()

    def _request(self, line):
        with self._lock:
            try:
                if self._sock is None:
                    self.connect()
                return self._exchange(line)
            except (OSError, URCapError):
                self.close()
                raise

    def get(self, var):
        """A register's value, or None when the URCap answers '?' (it cannot reach the gripper)."""
        reply = self._request(f'GET {var}')
        name, _, value = reply.partition(' ')
        if name != var:
            raise URCapError(f'GET {var}: unexpected reply {reply!r}')
        return None if value == '?' else int(value)

    def set(self, **registers):
        """Writes registers in one command, in the given order (GTO last to start a move)."""
        line = 'SET ' + ' '.join(f'{k} {int(v)}' for k, v in registers.items())
        reply = self._request(line)
        if reply != 'ack':
            raise URCapError(f'{line}: reply {reply!r}')


def position_to_rad(position, closed_rad):
    """URCap position 0 (open) .. 255 (closed) -> knuckle joint angle [rad]."""
    return max(0, min(POSITION_MAX, position)) / POSITION_MAX * closed_rad


def rad_to_position(rad, closed_rad):
    return int(round(max(0.0, min(closed_rad, rad)) / closed_rad * POSITION_MAX))


def force_to_register(newton, min_n, max_n):
    """Grip force [N] -> FOR register 0..255 (2F-85: 20..235 N)."""
    newton = max(min_n, min(max_n, newton))
    return int(round((newton - min_n) / (max_n - min_n) * 255))
