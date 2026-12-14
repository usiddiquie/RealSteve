"""Client for the Robotiq URCap's gripper socket on the UR controller (TCP port 63352).

The URCap owns the gripper (tool connector: 24 V, RS-485) and exposes its registers as text:

    GET POS\\n           -> "POS 123\\n"      ("POS ?" when the URCap cannot reach the gripper)
    SET POS 255 GTO 1\\n -> "ack\\n"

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
    def __init__(self, host, port=63352, timeout=2.0):
        self.host, self.port, self.timeout = host, port, timeout
        self._sock = None
        self._lock = threading.Lock()

    def connect(self):
        self.close()
        self._sock = socket.create_connection((self.host, self.port), timeout=self.timeout)

    def close(self):
        if self._sock is not None:
            try:
                self._sock.close()
            finally:
                self._sock = None

    @property
    def connected(self):
        return self._sock is not None

    def _request(self, line):
        with self._lock:
            if self._sock is None:
                self.connect()
            try:
                self._sock.sendall((line + '\n').encode())
                reply = b''
                while not reply.endswith(b'\n'):
                    chunk = self._sock.recv(256)
                    if not chunk:
                        raise URCapError('connection closed by the UR')
                    reply += chunk
            except (OSError, URCapError):
                self.close()
                raise
        return reply.decode().strip()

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
