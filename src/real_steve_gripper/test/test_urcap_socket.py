import socket
import threading

import pytest

from real_steve_gripper.urcap_socket import (URCapError, URCapGripper, force_to_register,
                                             position_to_rad, rad_to_position)


class FakeURCap:
    """A tiny stand-in for the URCap socket: registers in a dict, '?' when unreachable."""

    def __init__(self, registers=None, reachable=True):
        self.registers = registers or {'ACT': 1, 'STA': 3, 'POS': 3, 'OBJ': 3, 'FLT': 0}
        self.reachable = reachable
        self.lines = []
        self.server = socket.socket()
        self.server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self.server.bind(('127.0.0.1', 0))
        self.server.listen(1)
        self.port = self.server.getsockname()[1]
        threading.Thread(target=self._serve, daemon=True).start()

    def _serve(self):
        conn, _ = self.server.accept()
        buf = b''
        while True:
            data = conn.recv(256)
            if not data:
                return
            buf += data
            while b'\n' in buf:
                line, buf = buf.split(b'\n', 1)
                line = line.decode()
                self.lines.append(line)
                words = line.split()
                if words[0] == 'GET':
                    value = self.registers.get(words[1], 0) if self.reachable else '?'
                    conn.sendall(f'{words[1]} {value}\n'.encode())
                elif words[0] == 'SET':
                    for k, v in zip(words[1::2], words[2::2]):
                        self.registers[k] = int(v)
                    conn.sendall(b'ack\n')


def test_get_and_set():
    fake = FakeURCap()
    g = URCapGripper('127.0.0.1', fake.port)
    assert g.get('POS') == 3
    g.set(SPE=128, FOR=100, POS=200, GTO=1)
    assert fake.lines[-1] == 'SET SPE 128 FOR 100 POS 200 GTO 1'
    assert g.get('POS') == 200


def test_unreachable_gripper_reads_none():
    fake = FakeURCap(reachable=False)
    g = URCapGripper('127.0.0.1', fake.port)
    assert g.get('STA') is None


def test_wrong_reply_raises():
    fake = FakeURCap()
    g = URCapGripper('127.0.0.1', fake.port)
    g._request = lambda line: 'FOO 1'
    with pytest.raises(URCapError):
        g.get('POS')


def test_conversions():
    assert position_to_rad(0, 0.7929) == 0.0
    assert position_to_rad(255, 0.7929) == pytest.approx(0.7929)
    assert position_to_rad(300, 0.7929) == pytest.approx(0.7929)
    assert rad_to_position(0.7929, 0.7929) == 255
    assert rad_to_position(-1.0, 0.7929) == 0
    assert rad_to_position(position_to_rad(128, 0.7929), 0.7929) == 128
    assert force_to_register(20, 20, 235) == 0
    assert force_to_register(235, 20, 235) == 255
    assert force_to_register(1000, 20, 235) == 255
    assert force_to_register(127.5, 20, 235) == 128
