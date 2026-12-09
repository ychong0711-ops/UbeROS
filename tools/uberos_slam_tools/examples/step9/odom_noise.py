"""오도메트리 이동 거리 측정: /odom 위치 변화를 로그로 출력한다.

EKF가 왜 필요한지(바퀴 오도메트리만으로는 오차가 쌓인다)를 숫자로 보는 실험.

  python3 odom_noise.py
"""
import math

import rclpy
from nav_msgs.msg import Odometry
from rclpy.node import Node


class OdomNoise(Node):
    def __init__(self):
        super().__init__('odom_noise')
        self.prev = None
        self.create_subscription(Odometry, '/odom', self.cb, 10)

    def cb(self, msg):
        p = msg.pose.pose.position
        if self.prev:
            d = math.hypot(p.x - self.prev[0], p.y - self.prev[1])
            self.get_logger().info(f'delta: {d:.3f} m')
        self.prev = (p.x, p.y)


def main():
    rclpy.init()
    node = OdomNoise()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        if rclpy.ok():
            rclpy.shutdown()


if __name__ == '__main__':
    main()
