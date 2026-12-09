"""비상정지(e-stop) 서비스 노드: /estop 호출 시 /cmd_vel 을 0으로 만든다.

  python3 estop_node.py
  # 다른 터미널에서
  ros2 service call /estop std_srvs/srv/Trigger
"""
import rclpy
from geometry_msgs.msg import Twist
from rclpy.node import Node
from std_srvs.srv import Trigger


class EStop(Node):
    def __init__(self):
        super().__init__('estop_node')
        self.pub = self.create_publisher(Twist, '/cmd_vel', 10)
        self.srv = self.create_service(Trigger, '/estop', self.callback)

    def callback(self, request, response):
        self.pub.publish(Twist())  # 모든 필드 0 = 정지
        response.success = True
        response.message = 'stopped'
        return response


def main():
    rclpy.init()
    node = EStop()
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
