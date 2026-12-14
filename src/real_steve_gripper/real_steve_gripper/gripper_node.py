"""gripper_controller: the Robotiq 2F-85 through the Robotiq URCap's socket on the UR.

    ros2 run real_steve_gripper gripper_node --ros-args -p host:=192.168.1.102

Action  ~/gripper_cmd   control_msgs/action/GripperCommand
        position: knuckle angle [rad], 0 = open, closed_position (0.7929) = closed
        max_effort: grip force [N], 20..235; 0 = default_force
        result: reached_goal (at the requested position), stalled (stopped on an object)
Topic   joint_states    the knuckle joint (robotiq_85_left_knuckle_joint) at publish_rate; the
                        model's other finger joints follow it as mimic joints
Service ~/activate      std_srvs/Trigger. Activation OPENS AND CLOSES THE GRIPPER FULLY: keep hands and
                        objects out. Needed after the gripper lost power; commands are refused until then.

The gripper is only reachable while the URCap owns the tool connector and is connected to it (pendant:
UR+ toolbar, Connect). Otherwise the URCap answers '?' and this node logs it and publishes nothing.
The URCap addresses grippers by Modbus ID: parameter gripper_id (Steve's: 4).
"""
import time

import rclpy
from control_msgs.action import GripperCommand
from rclpy.action import ActionServer, CancelResponse
from rclpy.callback_groups import ReentrantCallbackGroup
from rclpy.executors import ExternalShutdownException, MultiThreadedExecutor
from rclpy.node import Node
from sensor_msgs.msg import JointState
from std_srvs.srv import Trigger

from .urcap_socket import (OBJ_AT_POSITION, OBJ_CONTACT_CLOSING, OBJ_CONTACT_OPENING, OBJ_MOVING,
                           URCapGripper, force_to_register, position_to_rad, rad_to_position)

STA_ACTIVE = 3


class GripperNode(Node):
    def __init__(self):
        super().__init__('gripper_controller')
        p = lambda name, default: self.declare_parameter(name, default).value  # noqa: E731
        self.joint_name = p('joint_name', 'robotiq_85_left_knuckle_joint')
        self.closed = p('closed_position', 0.7929)        # [rad] knuckle angle at URCap position 255
        self.speed = p('speed', 128)                      # 0..255
        self.default_force = p('default_force', 100)      # 0..255 register, used when max_effort is 0
        self.force_range = (p('min_force', 20.0), p('max_force', 235.0))  # [N] 2F-85
        self.move_timeout = p('move_timeout', 8.0)        # [s]
        self.gripper = URCapGripper(p('host', '192.168.1.102'), p('port', 63352),
                                    gripper_id=p('gripper_id', 4))  # Steve's 2F-85: Modbus ID 4
        self.position = None
        self._unreachable_logged = False

        group = ReentrantCallbackGroup()
        self.pub = self.create_publisher(JointState, 'joint_states', 10)
        self.create_timer(1.0 / p('publish_rate', 20.0), self.publish_state, callback_group=group)
        self.create_service(Trigger, '~/activate', self.activate, callback_group=group)
        ActionServer(self, GripperCommand, '~/gripper_cmd', self.execute, callback_group=group,
                     cancel_callback=lambda _: CancelResponse.ACCEPT)

    # --- state -----------------------------------------------------------------------------------

    def read(self, var):
        """A register, or None when the UR or the gripper cannot be reached."""
        try:
            value = self.gripper.get(var)
        except OSError as e:
            self.get_logger().warn(f'URCap socket {self.gripper.host}:{self.gripper.port}: {e}',
                                   throttle_duration_sec=10.0)
            return None
        if value is None and not self._unreachable_logged:
            self.get_logger().error(f"the URCap answers '?': no gripper with ID {self.gripper.gripper_id} "
                                    '(pendant: UR+ toolbar, Connect; UR driver tool communication must be off)')
        self._unreachable_logged = value is None
        return value

    def publish_state(self):
        pos = self.read('POS')
        if pos is None:
            return
        self.position = pos
        msg = JointState(name=[self.joint_name], position=[position_to_rad(pos, self.closed)])
        msg.header.stamp = self.get_clock().now().to_msg()
        self.pub.publish(msg)

    def active(self):
        return self.read('ACT') == 1 and self.read('STA') == STA_ACTIVE

    # --- activation --------------------------------------------------------------------------------

    def activate(self, request, response):
        if self.active():
            response.success, response.message = True, 'already active'
            return response
        self.get_logger().warn('activating the gripper: it opens and closes fully')
        try:
            self.gripper.set(ACT=0)
            time.sleep(0.5)
            self.gripper.set(ACT=1)
        except OSError as e:
            response.success, response.message = False, str(e)
            return response
        end = time.monotonic() + 10.0
        while time.monotonic() < end and not self.active():
            time.sleep(0.2)
        response.success = self.active()
        response.message = 'active' if response.success else f'not active after 10 s (FLT {self.read("FLT")})'
        return response

    # --- action --------------------------------------------------------------------------------------

    def execute(self, goal_handle):
        goal = goal_handle.request.command
        result = GripperCommand.Result()
        if not self.active():
            self.get_logger().error('gripper not active: call ~/activate (it opens and closes fully)')
            goal_handle.abort()
            return result
        target = rad_to_position(goal.position, self.closed)
        force = (force_to_register(goal.max_effort, *self.force_range) if goal.max_effort > 0
                 else self.default_force)
        self.gripper.set(SPE=self.speed, FOR=force, POS=target, GTO=1)

        # wait until the gripper took the request, then until it stopped
        end = time.monotonic() + self.move_timeout
        while time.monotonic() < end and self.read('PRE') != target:
            time.sleep(0.02)
        obj = OBJ_MOVING
        feedback = GripperCommand.Feedback()
        while time.monotonic() < end:
            if goal_handle.is_cancel_requested:
                self.gripper.set(GTO=0)
                goal_handle.canceled()
                return self.fill(result)
            obj = self.read('OBJ')
            if obj is not None and obj != OBJ_MOVING:
                break
            goal_handle.publish_feedback(self.fill(feedback))
            time.sleep(0.05)
        self.fill(result, obj)
        if obj in (OBJ_AT_POSITION, OBJ_CONTACT_OPENING, OBJ_CONTACT_CLOSING):
            goal_handle.succeed()
        else:
            self.get_logger().error(f'gripper did not stop within {self.move_timeout} s (FLT {self.read("FLT")})')
            goal_handle.abort()
        return result

    def fill(self, msg, obj=None):
        pos = self.read('POS')
        if pos is not None:
            msg.position = position_to_rad(pos, self.closed)
        msg.reached_goal = obj == OBJ_AT_POSITION
        msg.stalled = obj in (OBJ_CONTACT_OPENING, OBJ_CONTACT_CLOSING)
        return msg


def main():
    rclpy.init()
    node = GripperNode()
    executor = MultiThreadedExecutor()
    executor.add_node(node)
    try:
        executor.spin()
    except (KeyboardInterrupt, ExternalShutdownException):
        pass
    finally:
        node.gripper.close()
        node.destroy_node()
        rclpy.try_shutdown()
