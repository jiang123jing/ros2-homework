import argparse
import sys

import rclpy
from action_msgs.msg import GoalStatus
from rclpy.action import ActionClient
from rclpy.executors import ExternalShutdownException
from rclpy.node import Node
from rclpy.utilities import remove_ros_args

from vision_interfaces.action import CountUp


STATUS_NAMES = {
    GoalStatus.STATUS_UNKNOWN: 'UNKNOWN',
    GoalStatus.STATUS_ACCEPTED: 'ACCEPTED',
    GoalStatus.STATUS_EXECUTING: 'EXECUTING',
    GoalStatus.STATUS_CANCELING: 'CANCELING',
    GoalStatus.STATUS_SUCCEEDED: 'SUCCEEDED',
    GoalStatus.STATUS_CANCELED: 'CANCELED',
    GoalStatus.STATUS_ABORTED: 'ABORTED',
}

INT32_MIN = -(2 ** 31)
INT32_MAX = 2 ** 31 - 1


def positive_int(value):
    try:
        number = int(value)
    except ValueError as exc:
        raise argparse.ArgumentTypeError('must be an integer') from exc
    if number <= 0:
        raise argparse.ArgumentTypeError('must be greater than 0')
    return number


def parse_arguments(argv):
    parser = argparse.ArgumentParser(
        prog='count_up_client',
        description='Send a target to the /count_up action server and print its progress.',
    )
    parser.add_argument(
        'target',
        type=int,
        help='target count sent as the goal (target <= 0 is rejected by the server)',
    )
    parser.add_argument(
        '--cancel-after',
        type=positive_int,
        default=None,
        metavar='N',
        help='call cancel_goal_async() after receiving feedback number N',
    )
    args = parser.parse_args(argv)

    if not INT32_MIN <= args.target <= INT32_MAX:
        parser.error('target must fit in a 32-bit signed integer')

    return args


class CountUpActionClient(Node):
    """Send one CountUp goal and optionally cancel it after N feedback messages."""

    def __init__(self, target, cancel_after):
        super().__init__('count_up_client')

        self._target = target
        self._cancel_after = cancel_after
        self._feedback_count = 0
        self._cancel_requested = False
        self._goal_handle = None
        self._result_future = None

        self._action_client = ActionClient(self, CountUp, '/count_up')

    def feedback_callback(self, feedback_message):
        self._feedback_count += 1
        current_count = feedback_message.feedback.current_count
        self.get_logger().info(
            f'Feedback #{self._feedback_count}: current_count={current_count}'
        )

    def _maybe_request_cancel(self):
        if self._cancel_after is None or self._cancel_requested:
            return

        if self._feedback_count >= self._cancel_after:
            self._cancel_requested = True
            self.get_logger().info(
                f'Received feedback #{self._feedback_count} '
                f'(cancel threshold {self._cancel_after}); calling cancel_goal_async()'
            )
            self._goal_handle.cancel_goal_async()

    def _wait_for_result(self):
        self._result_future = self._goal_handle.get_result_async()

        while rclpy.ok() and not self._result_future.done():
            rclpy.spin_once(self, timeout_sec=0.1)
            self._maybe_request_cancel()

        return self._result_future.done()

    def run(self):
        self.get_logger().info("Waiting for action server '/count_up'")
        if not self._action_client.wait_for_server(timeout_sec=10.0):
            self.get_logger().error(
                "Action server '/count_up' was not available within 10 seconds"
            )
            return 1

        self.get_logger().info("Connected to action server '/count_up'")

        goal = CountUp.Goal()
        goal.target = self._target

        extra = ''
        if self._cancel_after is not None:
            extra = f', cancel_after={self._cancel_after}'
        self.get_logger().info(
            f'Sending goal: target={self._target}{extra}'
        )

        send_goal_future = self._action_client.send_goal_async(
            goal,
            feedback_callback=self.feedback_callback,
        )
        rclpy.spin_until_future_complete(
            self,
            send_goal_future,
            timeout_sec=10.0,
        )

        if not send_goal_future.done():
            self.get_logger().error('Timed out while waiting for the goal response')
            return 1

        self._goal_handle = send_goal_future.result()
        if self._goal_handle is None:
            self.get_logger().error('No goal handle was returned by the action server')
            return 1

        if not self._goal_handle.accepted:
            self.get_logger().warning(
                f'Goal REJECTED: target={self._target}. '
                'The server did not start counting.'
            )
            return 0

        self.get_logger().info(f'Goal ACCEPTED: target={self._target}')

        if not self._wait_for_result():
            self.get_logger().error('No final result was received')
            return 1

        result_response = self._result_future.result()
        if result_response is None:
            self.get_logger().error('The final result was empty')
            return 1

        status = result_response.status
        status_name = STATUS_NAMES.get(status, f'UNKNOWN({status})')
        final_count = result_response.result.final_count

        self.get_logger().info(f'Final status: {status_name}')
        self.get_logger().info(f'Final result: final_count={final_count}')

        if self._cancel_requested:
            if status == GoalStatus.STATUS_CANCELED:
                self.get_logger().info(
                    'Goal ended as CANCELED (not SUCCEEDED)'
                )
            elif status == GoalStatus.STATUS_SUCCEEDED:
                self.get_logger().warning(
                    'The goal succeeded before the cancel request took effect; '
                    'the final status is SUCCEEDED'
                )
            else:
                self.get_logger().warning(
                    f'A cancel request was sent, but the final status is {status_name}'
                )
        elif self._cancel_after is not None:
            self.get_logger().warning(
                f'The goal finished before feedback #{self._cancel_after}; '
                'no cancel request was sent'
            )

        return 0


def main(args=None):
    raw_args = list(sys.argv if args is None else args)
    try:
        cli_args = parse_arguments(remove_ros_args(raw_args)[1:])
    except SystemExit as exc:
        return exc.code

    rclpy.init(args=raw_args)
    node = None
    exit_code = 1
    try:
        node = CountUpActionClient(cli_args.target, cli_args.cancel_after)
        exit_code = node.run()
    except (KeyboardInterrupt, ExternalShutdownException):
        if node is not None and rclpy.ok():
            node.get_logger().info('Interrupted by user')
        exit_code = 130
    finally:
        if node is not None:
            node.destroy_node()
        if rclpy.ok():
            rclpy.shutdown()

    return exit_code


if __name__ == '__main__':
    sys.exit(main())
