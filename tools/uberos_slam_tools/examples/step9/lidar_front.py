"""전방 최소 거리 발행: /scan -> /front_distance [m].

TB3 라이다는 angle_min 이 0 이고 각도가 증가하므로 전방은 ranges 의 '중앙'
index 가 아니라 index 0 근처다. 전방 ±섹터 안의 유효 거리 중 최솟값을 낸다.

  python3 lidar_front.py
  ros2 topic echo /front_distance
"""
import math

import rclpy
from rclpy.node import Node
from sensor_msgs.msg import LaserScan
from std_msgs.msg import Float32


class LidarFront(Node):
    def __init__(self):
        super().__init__('lidar_front')
        self.sector = math.radians(15.0)
        self.pub = self.create_publisher(Float32, '/front_distance', 10)
        self.create_subscription(LaserScan, '/scan', self.cb, 10)

    def cb(self, msg):
        closest = float('inf')
        for i, r in enumerate(msg.ranges):
            if not math.isfinite(r) or r < msg.range_min or r > msg.range_max:
                continue
            angle = msg.angle_min + i * msg.angle_increment
            # -pi..pi 로 정규화해 전방(0 rad)과의 각도 차이를 계산한다.
            diff = math.atan2(math.sin(angle), math.cos(angle))
            if abs(diff) <= self.sector and r < closest:
                closest = r
        if math.isfinite(closest):
            self.pub.publish(Float32(data=closest))


def main():
    rclpy.init()
    node = LidarFront()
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
