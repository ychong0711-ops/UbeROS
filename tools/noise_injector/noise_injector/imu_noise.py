"""IMU noise injector: Gaussian noise on angular_velocity / linear_acceleration."""
import random

import rclpy as rp
from rclpy.node import Node
from sensor_msgs.msg import Imu

LEVELS = {
    "off": (0.0, 0.0),
    "low": (0.002, 0.02),
    "mid": (0.01, 0.08),
    "high": (0.03, 0.25),
}


class ImuNoise(Node):
    def __init__(self):
        super().__init__("imu_noise")
        self.declare_parameter("level", "off")
        self.declare_parameter("sigma_gyro", -1.0)
        self.declare_parameter("sigma_accel", -1.0)
        self.declare_parameter("seed", 42)
        self.declare_parameter("input_topic", "/imu")
        self.declare_parameter("output_topic", "/imu_noisy")
        level = str(self.get_parameter("level").value)
        sg, sa = LEVELS.get(level, (0.0, 0.0))
        if self.get_parameter("sigma_gyro").value >= 0:
            sg = float(self.get_parameter("sigma_gyro").value)
        if self.get_parameter("sigma_accel").value >= 0:
            sa = float(self.get_parameter("sigma_accel").value)
        self.sg, self.sa = sg, sa
        self.rng = random.Random(int(self.get_parameter("seed").value))
        inp = str(self.get_parameter("input_topic").value)
        out = str(self.get_parameter("output_topic").value)
        self.pub = self.create_publisher(Imu, out, 10)
        self.sub = self.create_subscription(Imu, inp, self.cb, 10)
        self.get_logger().info(f"imu noise: level={level} gyro={sg} accel={sa} {inp}->{out}")

    def cb(self, msg):
        out = Imu()
        out.header = msg.header
        out.orientation = msg.orientation
        out.angular_velocity.x = msg.angular_velocity.x + self.rng.gauss(0, self.sg)
        out.angular_velocity.y = msg.angular_velocity.y + self.rng.gauss(0, self.sg)
        out.angular_velocity.z = msg.angular_velocity.z + self.rng.gauss(0, self.sg)
        out.linear_acceleration.x = msg.linear_acceleration.x + self.rng.gauss(0, self.sa)
        out.linear_acceleration.y = msg.linear_acceleration.y + self.rng.gauss(0, self.sa)
        out.linear_acceleration.z = msg.linear_acceleration.z + self.rng.gauss(0, self.sa)
        self.pub.publish(out)


def main(args=None):
    rp.init(args=args)
    node = ImuNoise()
    rp.spin(node)
    node.destroy_node()
    rp.shutdown()


if __name__ == "__main__":
    main()
