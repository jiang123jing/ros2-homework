# ros2-homework

## 环境

Ubuntu 24.04 + ROS 2 Jazzy

## 编译

```bash
source /opt/ros/jazzy/setup.bash
cd ~/ros2_ws
colcon build --symlink-install
source install/setup.bash
```

## 运行

任务 1：

```text
终端 A: ros2 run vision_nodes subscriber
终端 B: ros2 run vision_nodes publisher
```

任务 2：

```text
终端 A: ros2 run vision_nodes count_up_server
终端 B: ros2 run vision_nodes count_up_client 5
        ros2 run vision_nodes count_up_client 0
        ros2 run vision_nodes count_up_client 10 --cancel-after 3
```
