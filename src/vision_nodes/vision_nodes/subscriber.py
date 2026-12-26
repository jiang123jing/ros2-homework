import rclpy
from rclpy.executors import ExternalShutdownException
from rclpy.node import Node

from vision_interfaces.msg import NumPair


class NumPairSubscriber(Node):
    """Subscribe to NumPair and print num1 + num2 for every message."""

    def __init__(self):
        super().__init__('num_pair_subscriber')

        self._subscription = self.create_subscription(
            NumPair,
            '/num_pair',
            self._on_message,
            10,
        )

        self.get_logger().info('Subscriber started: topic=/num_pair')

    def _on_message(self, msg):
        total = msg.num1 + msg.num2
        self.get_logger().info(
            f'Received: num1={msg.num1}, num2={msg.num2}, num1 + num2 = {total}'
        )


def main(args=None):
    rclpy.init(args=args)
    node = None
    try:
        node = NumPairSubscriber()
        rclpy.spin(node)
    except (KeyboardInterrupt, ExternalShutdownException):
        pass
    finally:
        if node is not None:
            node.destroy_node()
        if rclpy.ok():
            rclpy.shutdown()


if __name__ == '__main__':
    main()
