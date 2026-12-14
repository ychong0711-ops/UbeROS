"""Odometry noise injector for reproducible sensor-noise experiments.

Subscribes to a clean odometry topic and republishes it with
  - additive Gaussian noise on pose (x, y, yaw) and twists
  - a constant yaw bias drift (rad/s), optionally
all controlled by parameters so an experiment condition is a
single launch argument set. A fixed seed makes runs reproducible.

Levels (defaults): level name -> (sigma_xy_m, sigma_yaw_rad, bias_yaw_rad_s)
  off  : (0, 0, 0)
  low  : (0.005, 0.002, 0.0005)
  mid  : (0.02, 0.01, 0.002)
  high : (0.05, 0.03, 0.005)
Parameters sigma_xy / sigma_yaw / yaw_bias override the level presets.
"""
import math
import random

import rclpy as rp
from rclpy.node import Node
from nav_msgs.msg import Odometry

LEVELS = {
    "off": (0.0, 0.0, 0.0),
    "low": (0.005, 0.002, 0.0005),
    "mid": (0.02, 0.01, 0.002),
    "high": (0.05, 0.03, 0.005),
}


def yaw_of(msg):
    q = msg.pose.pose.orientation
    return math.atan2(2 * (q.w * q.z + q.x * q.y), 1 - 2 * (q.y * q.y + q.z * q.z))


def with_yaw(msg, yaw):
    msg.pose.pose.orientation.x = 0.0
    msg.pose.pose.orientation.y = 0.0
    msg.pose.pose.orientation.z = math.sin(yaw / 2)
    msg.pose.pose.orientation.w = math.cos(yaw / 2)


class OdomNoise(Node):
    def __init__(self):
        super().__init__("odom_noise")
        self.declare_parameter("level", "off")
        self.declare_parameter("sigma_xy", -1.0)
        self.declare_parameter("sigma_yaw", -1.0)
        self.declare_parameter("yaw_bias", -1.0)  # rad/s drift
        self.declare_parameter("seed", 42)
        self.declare_parameter("input_topic", "/odom")
        self.declare_parameter("output_topic", "/odom_noisy")

        level = str(self.get_parameter("level").value)
        s_xy, s_yaw, bias = LEVELS.get(level, (0.0, 0.0, 0.0))
        if self.get_parameter("sigma_xy").value >= 0:
            s_xy = float(self.get_parameter("sigma_xy").value)
        if self.get_parameter("sigma_yaw").value >= 0:
            s_yaw = float(self.get_parameter("sigma_yaw").value)
        if self.get_parameter("yaw_bias").value >= 0:
            bias = float(self.get_parameter("yaw_bias").value)
        self.s_xy, self.s_yaw, self.bias = s_xy, s_yaw, bias
        self.rng = random.Random(int(self.get_parameter("seed").value))
        self.t0 = None

        inp = str(self.get_parameter("input_topic").value)
        out = str(self.get_parameter("output_topic").value)
        self.pub = self.create_publisher(Odometry, out, 10)
        self.sub = self.create_subscription(Odometry, inp, self.cb, 10)
        self.get_logger().info(
            f"odom noise: level={level} sigma_xy={s_xy} sigma_yaw={s_yaw} "
            f"yaw_bias={bias} in={inp} out={out}")

    def cb(self, msg):
        stamp = msg.header.stamp
        t = stamp.sec + stamp.nanosec * 1e-9
        if self.t0 is None:
            self.t0 = t
        out = Odometry()
        out.header = msg.header
        out.child_frame_id = msg.child_frame_id
        out.pose.pose.position.x = msg.pose.pose.position.x + self.rng.gauss(0, self.s_xy)
        out.pose.pose.position.y = msg.pose.pose.position.y + self.rng.gauss(0, self.s_xy)
        out.pose.pose.position.z = msg.pose.pose.position.z
        yaw = yaw_of(msg) + self.rng.gauss(0, self.s_yaw) + self.bias * (t - self.t0)
        with_yaw(out, yaw)
        out.pose.pose.orientation = msg.pose.pose.orientation
        with_yaw(out, yaw)
        out.pose.covariance = list(msg.pose.covariance)
        out.twist.twist.linear.x = msg.twist.twist.linear.x + self.rng.gauss(0, self.s_xy * 2)
        out.twist.twist.angular.z = msg.twist.twist.angular.z + self.rng.gauss(0, self.s_yaw * 2)
        out.twist.covariance = list(msg.twist.covariance)
        self.pub.publish(out)


def main(args=None):
    rp.init(args=args)
    node = OdomNoise()
    rp.spin(node)
    node.destroy_node()
    rp.shutdown()


if __name__ == "__main__":
    main()
