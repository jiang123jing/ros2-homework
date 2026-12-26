import time

import rclpy
from rclpy.action import ActionServer, CancelResponse, GoalResponse
from rclpy.callback_groups import ReentrantCallbackGroup
from rclpy.executors import ExternalShutdownException, MultiThreadedExecutor
from rclpy.node import Node

from vision_interfaces.action import CountUp


class CountUpActionServer(Node):
    """Action server that counts from 1 to target, one step per second."""

    def __init__(self):
        super().__init__('count_up_server')

        self._action_server = ActionServer(
            self,
            CountUp,
            '/count_up',
            execute_callback=self.execute_callback,
            callback_group=ReentrantCallbackGroup(),
            goal_callback=self.goal_callback,
            cancel_callback=self.cancel_callback,
        )

        self.get_logger().info("Action server '/count_up' is ready")

    def goal_callback(self, goal_request):
        target = int(goal_request.target)

        if target <= 0:
            self.get_logger().warning(
                f'Rejected goal: target={target} (target must be greater than 0)'
            )
            return GoalResponse.REJECT

        self.get_logger().info(f'Accepted goal: target={target}')
        return GoalResponse.ACCEPT

    def cancel_callback(self, goal_handle):
        target = int(goal_handle.request.target)
        self.get_logger().info(
            f'Cancel request received for target={target}; accepting cancellation'
        )
        return CancelResponse.ACCEPT

    def execute_callback(self, goal_handle):
        target = int(goal_handle.request.target)
        final_count = 0

        self.get_logger().info(f'Counting started: target={target}')

        for count in range(1, target + 1):
            if goal_handle.is_cancel_requested:
                return self._finish_canceled(goal_handle, final_count)

            time.sleep(1.0)

            # Check again after the sleep: a cancel request may have arrived
            # while this callback was blocked. MultiThreadedExecutor lets the
            # cancel callback be handled on another thread in the meantime.
            if goal_handle.is_cancel_requested:
                return self._finish_canceled(goal_handle, final_count)

            final_count = count
            feedback = CountUp.Feedback()
            feedback.current_count = final_count
            goal_handle.publish_feedback(feedback)
            self.get_logger().info(f'Feedback: current_count={final_count}')

        if goal_handle.is_cancel_requested:
            return self._finish_canceled(goal_handle, final_count)

        goal_handle.succeed()
        result = CountUp.Result()
        result.final_count = final_count
        self.get_logger().info(f'Goal succeeded: final_count={final_count}')
        return result

    def _finish_canceled(self, goal_handle, final_count):
        goal_handle.canceled()
        result = CountUp.Result()
        result.final_count = final_count
        self.get_logger().info(
            f'Goal canceled: final_count={final_count}'
        )
        return result


def main(args=None):
    rclpy.init(args=args)
    node = None
    executor = MultiThreadedExecutor(num_threads=4)
    try:
        node = CountUpActionServer()
        executor.add_node(node)
        executor.spin()
    except (KeyboardInterrupt, ExternalShutdownException):
        pass
    finally:
        if node is not None:
            executor.remove_node(node)
            node.destroy_node()
        if rclpy.ok():
            rclpy.shutdown()


if __name__ == '__main__':
    main()
