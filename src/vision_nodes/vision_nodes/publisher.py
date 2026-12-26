import rclpy
from rclpy.executors import ExternalShutdownException
from rclpy.node import Node

from vision_interfaces.msg import NumPair


class NumPairPublisher(Node):
    """Publish a NumPair message periodically with both fields increasing by one."""

    def __init__(self):
        super().__init__('num_pair_publisher')

        self.declare_parameter('publish_period', 1.0)
        self.declare_parameter('start_value', 1)

        self._publish_period = float(self.get_parameter('publish_period').value)
        if self._publish_period <= 0.0:
            raise ValueError('parameter publish_period must be greater than 0')

        self._num1 = int(self.get_parameter('start_value').value)
        self._num2 = self._num1

        self._publisher = self.create_publisher(NumPair, '/num_pair', 10)
        self._timer = self.create_timer(self._publish_period, self._publish)

        self.get_logger().info(
            f'Publisher started: topic=/num_pair, period={self._publish_period:.2f}s, '
            f'start_value={self._num1}'
        )

    def _publish(self):
        msg = NumPair()
        msg.num1 = self._num1
        msg.num2 = self._num2

        self._publisher.publish(msg)
        self.get_logger().info(
            f'Published: num1={msg.num1}, num2={msg.num2}'
        )

        self._num1 += 1
        self._num2 += 1


def main(args=None):
    rclpy.init(args=args)
    node = None
    try:
        node = NumPairPublisher()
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
