# 视觉组 26 届入队第四次考核：ROS 2 任务 1～3

这个仓库是一个可直接用 `colcon` 构建的 ROS 2 工作区，完成了 PDF 中的三个任务：

- **任务 1**：自定义 `NumPair.msg`，用 Python 写发布者和订阅者，订阅者计算并打印 `num1 + num2`。
- **任务 2**：自定义 `CountUp.action`，实现 `/count_up` 的 Action 服务端和客户端，支持非法目标拒绝、实时反馈、取消和最终结果。
- **任务 3**：整理 Topic / Action 的底层通信原理与 ROS 2 版本、优势相关的学习笔记，见 [`docs/notes.md`](docs/notes.md)。

节点全部用 Python `rclpy`；接口包使用 `ament_cmake` + `rosidl` 生成。三个验收场景（正常完成、非法目标、取消）都在本机实际运行过，截图和完整终端输出都在仓库里。

完整源代码已经贴进 [`作业文档.md`](作业文档.md)；运行截图也换成了 VS Code 编辑器 + 集成终端的实拍截图，旧的纯终端截图仍保留在 `docs/images/` 下。

## 1. 环境要求

实测环境：

| 项目 | 版本 / 说明 |
|---|---|
| 操作系统 | Ubuntu 24.04.5 LTS |
| ROS 2 | Jazzy |
| Python | 3.12.3 |
| rclpy | 7.1.13 |
| 默认 RMW | `rmw_fastrtps_cpp` 8.4.6，Fast DDS 2.14.8 |
| 可选 RMW | `rmw_cyclonedds_cpp` 2.2.4，Cyclone DDS 0.10.5（任务 1 已切换验证） |

版本对应关系：Ubuntu 22.04 对应 ROS 2 Humble，Ubuntu 24.04 对应 ROS 2 Jazzy，Ubuntu 26.04 对应 ROS 2 Lyrical。Jazzy 是 LTS，支持到 2029 年 5 月。不要跨 Ubuntu 版本混装：ROS 2 的二进制包和 apt 源是按 Ubuntu 发行版、Python ABI、glibc 等一起构建的，装错版本通常会在依赖解析或启动时出问题。更完整的版本表见 [`docs/notes.md`](docs/notes.md)。

如果本机还没装 ROS 2 Jazzy，先按官方文档配置软件源，再安装本仓库需要的包：

```bash
# 先按官方步骤配置 ROS 2 apt 源：
# https://docs.ros.org/en/jazzy/Installation/Ubuntu-Install-Debs.html

sudo apt update
sudo apt install -y ros-jazzy-ros-base python3-colcon-common-extensions
```

本仓库没有额外的 pip 依赖。`vision_interfaces` 用到的 `rosidl_default_generators` / `rosidl_default_runtime`，以及 `vision_nodes` 用到的 `rclpy`、`action_msgs`，都在 `ros-jazzy-ros-base` 的依赖链里。本文档用到的 `setuptools`、`pytest` 等 Python 包会随 ROS 2 / Ubuntu 安装好。

如果要试 Cyclone DDS（可选，不影响验收用例）：

```bash
sudo apt install -y ros-jazzy-rmw-cyclonedds-cpp
```

## 2. 仓库内容与节点入口

包结构：

| 包 | 构建类型 | 内容 |
|---|---|---|
| `vision_interfaces` | `ament_cmake` 纯接口包 | `msg/NumPair.msg`、`action/CountUp.action` |
| `vision_nodes` | `ament_python` | 四个节点，入口名如下 |

| 入口命令 | 作用 |
|---|---|
| `ros2 run vision_nodes publisher` | 任务 1 发布者，发布 `/num_pair` |
| `ros2 run vision_nodes subscriber` | 任务 1 订阅者，订阅 `/num_pair` |
| `ros2 run vision_nodes count_up_server` | 任务 2 Action 服务端，提供 `/count_up` |
| `ros2 run vision_nodes count_up_client` | 任务 2 Action 客户端，接收目标数字 |

## 3. 获取、编译和工作区初始化

本仓库的根目录就是 colcon 工作区根目录，里面直接是 `src/`、`docs/` 和说明文件。可以把它放在任意路径，下面以 `~/ros2_ws` 为例：

```bash
git clone https://github.com/jiang123jing/ros2-homework.git ~/ros2_ws
cd ~/ros2_ws
```

如果已经有这个工作区，直接进入即可。编译前先 source ROS 2，再编译并 source 工作区：

```bash
source /opt/ros/jazzy/setup.bash
colcon build --symlink-install
source install/setup.bash
```

正常输出类似：

```text
Starting >>> vision_interfaces
Finished <<< vision_interfaces [...]
Starting >>> vision_nodes
Finished <<< vision_nodes [...]
Summary: 2 packages finished [...]
```

以后每打开一个新终端，如果要用这些节点，都要先执行：

```bash
source /opt/ros/jazzy/setup.bash
source ~/ros2_ws/install/setup.bash
```

如果修改了 `.msg` / `.action` 文件，重新执行 `colcon build --symlink-install`，Rosidl 会重新生成 Python 接口；仅仅重启节点不够。

## 4. 任务 1：自定义消息的发布与订阅

### 4.1 接口与节点

`vision_interfaces/msg/NumPair.msg`：

```text
int32 num1
int32 num2
```

- 发布者节点名：`/num_pair_publisher`
- 订阅者节点名：`/num_pair_subscriber`
- 话题名：`/num_pair`
- 消息类型：`vision_interfaces/msg/NumPair`
- 默认发布周期：1.0 秒
- 数据变化：`num1`、`num2` 都从 `start_value` 开始，每次发布后各自加 1，订阅者打印 `num1 + num2`

### 4.2 运行命令

先打开终端 A，启动订阅者：

```bash
source /opt/ros/jazzy/setup.bash
source ~/ros2_ws/install/setup.bash
ros2 run vision_nodes subscriber
```

再打开终端 B，启动发布者：

```bash
source /opt/ros/jazzy/setup.bash
source ~/ros2_ws/install/setup.bash
ros2 run vision_nodes publisher
```

**建议先启动订阅者并等 2～3 秒，再启动发布者。** 发布者使用普通的 VOLATILE QoS，不会把历史消息补发给后加入的订阅者；DDS 发现也需要一点时间。如果两个节点几乎同时拉起，订阅者可能收不到最开始的一两条。仓库里的验证日志和截图都是先启动订阅者、留出发现时间后拍的。

发布者支持两个 ROS 参数：

| 参数 | 类型 | 默认值 | 说明 |
|---|---|---|---|
| `publish_period` | double | `1.0` | 发布周期，单位秒，必须大于 0 |
| `start_value` | int | `1` | `num1`、`num2` 的初始值（两者相同） |

例如把发布周期改成 0.5 秒、从 10 开始：

```bash
ros2 run vision_nodes publisher --ros-args -p publish_period:=0.5 -p start_value:=10
```

订阅者没有自定义参数。

### 4.3 预期输出

发布者：

```text
[INFO] [...] [num_pair_publisher]: Publisher started: topic=/num_pair, period=1.00s, start_value=1
[INFO] [...] [num_pair_publisher]: Published: num1=1, num2=1
[INFO] [...] [num_pair_publisher]: Published: num1=2, num2=2
...
```

订阅者：

```text
[INFO] [...] [num_pair_subscriber]: Subscriber started: topic=/num_pair
[INFO] [...] [num_pair_subscriber]: Received: num1=1, num2=1, num1 + num2 = 2
[INFO] [...] [num_pair_subscriber]: Received: num1=2, num2=2, num1 + num2 = 4
...
```

完整终端输出见 [`docs/logs/task1_pub_sub.txt`](docs/logs/task1_pub_sub.txt)；VS Code 运行截图见 [`docs/images/vscode_task1.png`](docs/images/vscode_task1.png)，旧版纯终端截图保留在 [`docs/images/task1_pub_sub.png`](docs/images/task1_pub_sub.png)。

## 5. 任务 2：CountUp Action

### 5.1 接口

`vision_interfaces/action/CountUp.action`：

```text
int32 target
---
int32 final_count
---
int32 current_count
```

三段依次是 Goal、Result、Feedback。ROS 2 会生成 `CountUp.Goal`、`CountUp.Result`、`CountUp.Feedback` 和底层 service/topic 所需的类型。

### 5.2 服务端

```bash
source /opt/ros/jazzy/setup.bash
source ~/ros2_ws/install/setup.bash
ros2 run vision_nodes count_up_server
```

行为：

- Action 名固定为 `/count_up`。
- `target <= 0`：在 `goal_callback` 中返回 `GoalResponse.REJECT`，不会进入计数，也不会发出 Feedback。
- `target > 0`：接受目标；从 1 数到 `target`，间隔 1 秒，每计一次就通过 Feedback 发出 `current_count`。
- 正常数完：调用 `goal_handle.succeed()`，返回 `final_count = target`。
- 收到取消请求：`cancel_callback` 返回 `CancelResponse.ACCEPT`；执行回调在下一次检查 `goal_handle.is_cancel_requested` 时停止计数，调用 `goal_handle.canceled()`，结果里的 `final_count` 是实际已经数到的数字。
- 服务端使用 `MultiThreadedExecutor` + `ReentrantCallbackGroup`，这样执行回调在 `sleep` 时，取消请求仍然能被处理。

服务端没有自定义命令行参数。一个通信域里同时只能跑一个 `/count_up` 服务端；如果同时开了两个同名的 Action 服务端，客户端会收到重复的 goal / cancel 响应，日志里会出现 `Ignoring unexpected goal response` 之类的警告。这一点在笔记里也记了。

### 5.3 客户端

命令行第一个位置参数是目标数字：

```bash
# 正常完成
ros2 run vision_nodes count_up_client 5

# 非法目标，服务端应拒绝
ros2 run vision_nodes count_up_client 0

# 收到第 3 次反馈后请求取消
ros2 run vision_nodes count_up_client 10 --cancel-after 3
```

参数说明：

| 参数 | 必需 | 说明 |
|---|---|---|
| `target` | 是 | 要发给服务端的目标，整数，必须在 int32 范围内。`<= 0` 不被客户端拦截，仍然发给服务端，由服务端拒绝，用来验证服务端的校验逻辑 |
| `--cancel-after N` | 否 | 收到第 N 次 Feedback 后调用一次 `cancel_goal_async()`；N 必须为正整数 |

客户端行为：

- 等待 `/count_up` 服务端，最多 10 秒；连不上会报错并以退出码 1 结束。
- 发送 Goal 后打印目标是被接受（`Goal ACCEPTED`）还是被拒绝（`Goal REJECTED`）。
- 每收到一次 Feedback 打印 `Feedback #i: current_count=...`。
- 收到最终结果后打印 `Final status: ...` 和 `Final result: final_count=...`。
- 使用 `--cancel-after` 时，达到阈值会打印正在调用 `cancel_goal_async()`，最终按服务端返回的真实状态打印，`CANCELED` 不会被当成 `SUCCEEDED`。
- 如果目标在取消请求生效前就已经完成，服务端返回的是 `SUCCEEDED`，客户端会如实打印并给出一条警告；这时不会伪造 `CANCELED`。如果 `--cancel-after` 大于目标值，也会在完成后给出“没有发送取消请求”的提示。
- 退出码 0 只表示**客户端这条命令正常跑完**，目标到底是被接受、被拒绝、成功还是取消，以 `Final status` 和 `Final result` 为准。普通参数错误退出 2，服务端不可达/超时退出 1。

### 5.4 预期结果

`target=5`：

```text
[INFO] [...] [count_up_client]: Goal ACCEPTED: target=5
[INFO] [...] [count_up_client]: Feedback #1: current_count=1
...
[INFO] [...] [count_up_client]: Feedback #5: current_count=5
[INFO] [...] [count_up_client]: Final status: SUCCEEDED
[INFO] [...] [count_up_client]: Final result: final_count=5
```

`target=0`：

```text
[WARN] [...] [count_up_server]: Rejected goal: target=0 (target must be greater than 0)
[WARN] [...] [count_up_client]: Goal REJECTED: target=0. The server did not start counting.
```

`target=10 --cancel-after 3`：

```text
[INFO] [...] [count_up_client]: Feedback #3: current_count=3
[INFO] [...] [count_up_client]: Received feedback #3 (cancel threshold 3); calling cancel_goal_async()
[INFO] [...] [count_up_client]: Final status: CANCELED
[INFO] [...] [count_up_client]: Final result: final_count=3
[INFO] [...] [count_up_client]: Goal ended as CANCELED (not SUCCEEDED)
```

服务端对应的日志会显示 `Cancel request received ...` 和 `Goal canceled: final_count=3`。完整输出、截图见：

- [`docs/images/vscode_task2_success.png`](docs/images/vscode_task2_success.png)、[`docs/logs/task2_success.txt`](docs/logs/task2_success.txt)
- [`docs/images/vscode_task2_reject.png`](docs/images/vscode_task2_reject.png)、[`docs/logs/task2_reject.txt`](docs/logs/task2_reject.txt)
- [`docs/images/vscode_task2_cancel.png`](docs/images/vscode_task2_cancel.png)、[`docs/logs/task2_cancel.txt`](docs/logs/task2_cancel.txt)

上述三张 VS Code 截图的完整代码在 [`作业文档.md`](作业文档.md) 中；旧的纯终端截图（`task2_success.png`、`task2_reject.png`、`task2_cancel.png`）仍然保留。

### 5.5 看 Action 底层的命令

Action 在 ROS 2 里不是 DDS 的原生类型，它由三个 service 和两个 topic 组合出来。服务端跑起来后可以这样看：

```bash
ros2 action list -t
ros2 action info /count_up -t
ros2 topic list --include-hidden-topics -t | grep /count_up
ros2 service list --include-hidden-services -t | grep /count_up/_action
```

在本机看到的隐藏端点：

```text
/count_up/_action/feedback      vision_interfaces/action/CountUp_FeedbackMessage
/count_up/_action/status        action_msgs/msg/GoalStatusArray
/count_up/_action/cancel_goal   action_msgs/srv/CancelGoal
/count_up/_action/get_result    vision_interfaces/action/CountUp_GetResult
/count_up/_action/send_goal     vision_interfaces/action/CountUp_SendGoal
```

一次完整查询的原始输出在 [`docs/logs/action_internals.txt`](docs/logs/action_internals.txt)。源码里的类、方法、回调参数和调用时机写在 [`docs/notes.md`](docs/notes.md) 的任务 2 部分。

## 6. 任务 3：通信原理与思考题

完整笔记见 [`docs/notes.md`](docs/notes.md)，里面按“版本对应 → 任务 1 的 API → 任务 2 的 Action → Topic / Action 底层通信 → ROS 2 是否必须”的顺序整理。几个核心结论：

- 一个 Topic 从代码到线上大致会经过：`rclpy` 节点 / 执行器 → `rcl` → RMW 接口 → 具体 DDS 实现（Fast DDS 或 Cyclone DDS）→ RTPS/UDP（本机也可走共享内存）→ 网络。 
- DDS 负责发现、匹配、QoS、序列化和传输；ROS 2 在其上定义标准消息、节点、Action/Service 语义和工具链。 
- Action 由 `send_goal` / `get_result` / `cancel_goal` 三个 service 加 `feedback` / `status` 两个 topic 组成；`rcl_action` 负责状态机和 goal ID 关联。
- ROS 2 不是必须的。小项目可以用裸 DDS、ZeroMQ、MQTT 或自己写 socket；ROS 2 的主要优势是标准接口、DDS 的去中心化发现和 QoS、多语言客户端、工具链和机器人生态。它的代价是学习成本、DDS 网络配置和额外的运行时复杂性。

### 可选：切换 RMW

默认不设置 `RMW_IMPLEMENTATION` 时，本机使用 `rmw_fastrtps_cpp`。安装 Cyclone DDS 后，可以在**每个终端**这样切换：

```bash
export RMW_IMPLEMENTATION=rmw_cyclonedds_cpp
ros2 run vision_nodes publisher
```

同一组通信的节点（以及 CLI 工具）应使用同一种 RMW。我在本机用两种 RMW 都跑过任务 1，输出正常；版本和一次 Cyclone DDS 输出记录在 [`docs/logs/environment.txt`](docs/logs/environment.txt)。验收用的截图和日志都是默认 Fast DDS 环境。

## 7. 验收结果汇总

| 用例 | 实际结果 | 证据 |
|---|---|---|
| 任务 1：发布 / 订阅 | 发布 `num1=num2=1,2,3...`，订阅端打印 `2,4,6...` 的 `num1 + num2` | 截图 / 日志 |
| `target=5` | Feedback 1、2、3、4、5；最终 `SUCCEEDED`；`final_count=5` | 截图 / 日志 |
| `target=0` | 服务端 `GoalResponse.REJECT`，客户端显示 `Goal REJECTED`，无计数和 Feedback | 截图 / 日志 |
| `target=10 --cancel-after 3` | 第 3 次反馈后请求取消；服务端停止；客户端 `CANCELED`；`final_count=3` | 截图 / 日志 |

补充验证：`target=-5` 同样被服务端拒绝；`target=2 --cancel-after 5` 在完成前没有达到取消阈值，客户端如实显示 `SUCCEEDED`；`--cancel-after 0` 由参数解析拒绝。任务 1 的 `publish_period` / `start_value` 参数也试过自定义值。

现在的主截图来自真实的 VS Code 窗口（编辑器里是源码，集成终端里是实际运行日志）；截图时用 `RCUTILS_CONSOLE_OUTPUT_FORMAT` 省略了日志时间戳，节点命令和输出内容不变。旧的 xterm 纯终端截图仍保留，文字输出另外保存在 `docs/logs/` 中，方便复制和比对。

## 8. 目录结构

```text
.
├── .gitignore
├── README.md
├── 作业文档.md
├── docs
│   ├── notes.md
│   ├── images
│   │   ├── task1_pub_sub.png
│   │   ├── task2_cancel.png
│   │   ├── task2_reject.png
│   │   ├── task2_success.png
│   │   ├── vscode_task1.png
│   │   ├── vscode_task2_cancel.png
│   │   ├── vscode_task2_reject.png
│   │   └── vscode_task2_success.png
│   └── logs
│       ├── action_internals.txt
│       ├── environment.txt
│       ├── task1_pub_sub.txt
│       ├── task2_cancel.txt
│       ├── task2_reject.txt
│       └── task2_success.txt
└── src
    ├── vision_interfaces
    │   ├── CMakeLists.txt
    │   ├── package.xml
    │   ├── action
    │   │   └── CountUp.action
    │   └── msg
    │       └── NumPair.msg
    └── vision_nodes
        ├── package.xml
        ├── setup.cfg
        ├── setup.py
        ├── resource
        │   └── vision_nodes
        └── vision_nodes
            ├── __init__.py
            ├── count_up_client.py
            ├── count_up_server.py
            ├── publisher.py
            └── subscriber.py
```

编译产物 `build/`、`install/`、`log/` 和 Python 缓存都在 `.gitignore` 中，不会进仓库。

## 9. 常见问题

**`ros2: command not found` 或找不到 `vision_nodes`**  
当前终端没有 source。执行 `source /opt/ros/jazzy/setup.bash` 和 `source ~/ros2_ws/install/setup.bash`。新开终端同样要重新 source。

**任务 1 只收到后面的消息**  
先启动订阅者，留 2～3 秒给 DDS 做发现，再启动发布者。发布者用的是 VOLATILE QoS，不会补发加入之前的数据。

**客户端一直等 `/count_up` 服务端**  
确认服务端已经在另一个终端启动，并等它打印 `Action server '/count_up' is ready`。客户端最多等 10 秒。

**取消没有在 3 次反馈后立刻发生**  
服务端的执行回调每秒检查一次取消状态，所以取消请求被接受后最多再经过约 1 秒才返回 `canceled`。期间不会继续增加 Feedback，结果的 `final_count` 仍是 3。

**客户端显示 `Ignoring unexpected goal response`**  
同一通信域里可能有多个同名 `/count_up` 服务端。关掉多余的服务端，只保留一个。 
