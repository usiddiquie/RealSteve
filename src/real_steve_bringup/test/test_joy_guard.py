import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'scripts'))
from joy_guard import JoyGuard  # noqa: E402

CENTRE = [0.0] * 6
NONE = [0] * 12
RB = [0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0]
STALE = [1.0, 1.0, 1.0, 1.0, 0.0, 0.0]          # D mode right after the receiver re-connected
X_AXES, X_BUTTONS = [0.0, 0.0, 1.0, 0.0, 0.0, 1.0, 0.0, 0.0], [0] * 11


def run(guard, messages, dt=0.05, t0=0.0):
    out = []
    for i, (axes, buttons) in enumerate(messages):
        out.append(guard.update(t0 + i * dt, axes, buttons))
    return out


def test_locked_until_centred_and_released():
    g = JoyGuard()
    assert run(g, [(STALE, RB), (STALE, NONE), (CENTRE, RB), (CENTRE, NONE), (STALE, RB)]) == \
        [False, False, False, True, True]


def test_stale_sticks_after_reconnect_never_pass():
    g = JoyGuard()
    run(g, [(CENTRE, NONE)] * 3)
    assert not g.locked
    # receiver gone for 1 s, back with stale sticks: RB must not drive
    assert run(g, [(STALE, NONE), (STALE, RB), (STALE, RB)], t0=1.2) == [False, False, False]
    assert g.locked
    # sticks touched and centred, then normal driving
    assert run(g, [(CENTRE, NONE), ([0.0, 0.5, 0.0, 0.0, 0.0, 0.0], RB)], t0=1.5) == [True, True]


def test_x_mode_is_refused_and_locks():
    g = JoyGuard()
    run(g, [(CENTRE, NONE)])
    assert run(g, [(X_AXES, X_BUTTONS)], t0=0.05) == [False]
    assert g.locked and 'D' in g.reason
    # back in D mode: still locked until centred and released
    assert run(g, [(STALE, RB), (CENTRE, NONE)], t0=0.1) == [False, True]


def test_short_gaps_do_not_lock():
    g = JoyGuard()
    run(g, [(CENTRE, NONE)])
    assert run(g, [(CENTRE, RB)] * 3, dt=0.3, t0=0.3) == [True, True, True]


def test_changed_reports_lock_and_unlock_once():
    g = JoyGuard()
    g.update(0.0, CENTRE, NONE)
    assert g.changed and not g.locked
    g.update(0.05, CENTRE, NONE)
    assert not g.changed
    g.update(2.0, CENTRE, NONE)        # gap: locks, and this centred message unlocks it again at once
    assert not g.locked
    g.update(2.05, X_AXES, X_BUTTONS)
    assert g.changed and g.locked
    g.update(2.10, X_AXES, X_BUTTONS)
    assert not g.changed
