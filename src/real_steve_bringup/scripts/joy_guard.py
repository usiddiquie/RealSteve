#!/usr/bin/env python3
"""joy_guard: passes the F710's /joy on to teleop only while it can be trusted.

    joy (from joy_node) -> joy_guard -> joy_guarded (to teleop_twist_joy)

Why: when the F710's USB receiver re-connects (the X/D switch on the pad flipped, the receiver
re-plugged), joy_node re-opens it and its sticks can read fully deflected (1.0) until each one is
touched. teleop_twist_joy then drives at full scale as soon as RB is pressed (seen on 2026-12-14:
0.3 m/s diagonally and 0.4 rad/s with nobody touching the sticks). In X mode the axes are numbered
differently, so RB alone turns the base.

The guard starts locked. It locks again when
  - /joy stops for longer than max_gap (joy_node repeats it, so a gap means the receiver is gone),
  - a message has another layout than D mode's (num_axes, num_buttons): the pad is in X mode.
It unlocks on a D-mode message with every stick centred and no button pressed.
While locked it publishes all-zero messages, so teleop sees RB released and stops the base.
"""

class JoyGuard:
    """The guard's logic, without ROS: feed it each /joy message, it says whether to pass it."""

    def __init__(self, num_axes=6, num_buttons=12, max_gap=0.5, centre_tolerance=0.05):
        self.num_axes = num_axes
        self.num_buttons = num_buttons
        self.max_gap = max_gap
        self.centre_tolerance = centre_tolerance
        self.locked = True
        self.reason = 'starting: centre both sticks and release all buttons'
        self.last_time = None
        self.changed = False  # did the last update() lock or unlock?

    def _lock(self, reason):
        if not self.locked:
            self.changed = True
        self.locked = True
        self.reason = reason

    def update(self, time, axes, buttons):
        """time [s] the message arrived. Returns True if the message may pass to teleop."""
        self.changed = False
        if self.last_time is not None and time - self.last_time > self.max_gap:
            self._lock(f'no joystick messages for {time - self.last_time:.1f} s (receiver reconnected?): '
                       'centre both sticks and release all buttons')
        self.last_time = time

        if len(axes) != self.num_axes or len(buttons) != self.num_buttons:
            self._lock(f'joystick has {len(axes)} axes and {len(buttons)} buttons, expected '
                       f'{self.num_axes} and {self.num_buttons}: set the switch on the pad to D')
            return False

        if self.locked:
            centred = all(abs(a) <= self.centre_tolerance for a in axes)
            if centred and not any(buttons):
                self.locked = False
                self.changed = True
                self.reason = ''
                return True
            return False
        return True


def main():
    import rclpy
    from rclpy.executors import ExternalShutdownException
    from rclpy.node import Node
    from sensor_msgs.msg import Joy

    class JoyGuardNode(Node):
        def __init__(self):
            super().__init__('joy_guard')
            self.guard = JoyGuard(
                num_axes=self.declare_parameter('num_axes', 6).value,
                num_buttons=self.declare_parameter('num_buttons', 12).value,
                max_gap=self.declare_parameter('max_gap', 0.5).value,
                centre_tolerance=self.declare_parameter('centre_tolerance', 0.05).value)
            self.pub = self.create_publisher(Joy, 'joy_guarded', 10)
            self.create_subscription(Joy, 'joy', self.on_joy, 10)
            self.get_logger().warn(f'joystick locked: {self.guard.reason}')

        def on_joy(self, msg):
            now = self.get_clock().now().nanoseconds * 1e-9
            passed = self.guard.update(now, msg.axes, msg.buttons)
            if self.guard.changed:
                if self.guard.locked:
                    self.get_logger().warn(f'joystick locked: {self.guard.reason}')
                else:
                    self.get_logger().info('joystick unlocked')
            if not passed:
                msg = Joy(header=msg.header, axes=[0.0] * self.guard.num_axes,
                          buttons=[0] * self.guard.num_buttons)
            self.pub.publish(msg)

    rclpy.init()
    node = JoyGuardNode()
    try:
        rclpy.spin(node)
    except (KeyboardInterrupt, ExternalShutdownException):
        pass
    finally:
        node.destroy_node()
        rclpy.try_shutdown()


if __name__ == '__main__':
    main()
