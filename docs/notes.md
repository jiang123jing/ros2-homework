# ROS 2 学习笔记（任务 1～3）

这份笔记对应仓库里的代码和实际运行结果。环境是 Ubuntu 24.04.5 LTS + ROS 2 Jazzy，节点用 Python `rclpy`，接口用 `ament_cmake` + `rosidl` 生成，中间件是 Jazzy 默认的 Fast DDS。写的时候我尽量记“代码里到底调了什么”和“实际看到了什么”，而不是只抄概念。

---

## 1. 先弄清楚版本：Ubuntu 和 ROS 2 怎么配

### 1.1 我整理的版本表

| 发行版 | 发布时间 | 主要目标 Ubuntu | 支持情况 |
|---|---|---|---|
| ROS 1 Noetic | 2020 年 | 20.04 | ROS 1 的最后一个发行版，2025 年 5 月 EOL |
| Foxy Fitzroy | 2020-06 | 20.04 | LTS，2023-06 EOL |
| Galactic Geochelone | 2021-05 | 20.04 | 非 LTS，2022-12 EOL |
| Humble Hawksbill | 2022-05 | 22.04 | LTS，支持到 2027-05 |
| Iron Irwini | 2023-05 | 22.04 | 非 LTS，2024-12 EOL |
| Jazzy Jalisco | 2024-05 | 24.04 | LTS，支持到 2029-05 |
| Kilted Kaiju | 2025-05 | 24.04 | 非 LTS，2026-11-30 EOL |
| Lyrical Luth | 2026-05 | 26.04 | LTS，支持到 2031-05 |
| Rolling Ridley | 持续更新 | 跟随最新平台 | 开发中的滚动发行版，不适合直接交作业 |

再往前还有 Ardent、Bouncy、Crystal、Dashing、Eloquent 这些早期版本，对应 Ubuntu 16.04/18.04，现在都已经 EOL 了。ROS 2 在 2015 年先有 alpha，2017 年底发布第一个正式发行版 Ardent；从 Foxy 之后变成每年 5 月发一个版本，偶数年的版本是 LTS，奇数年的版本只支持约 1.5 年。这个节奏在 REP 2000 里写得很清楚。

所以现在装环境时可以直接记：

- Ubuntu 22.04（Jammy，Python 3.10）→ ROS 2 Humble
- Ubuntu 24.04（Noble，Python 3.12）→ ROS 2 Jazzy
- Ubuntu 26.04 → ROS 2 Lyrical

24.04 其实也能装 Kilted，但 Kilted 是非 LTS，而且到 2026 年 11 月底已经 EOL 了，所以现在做新项目还是用 Jazzy。Noetic 是 ROS 1，不属于 ROS 2 的这条版本线；它只支持 20.04，和 Humble/Jazzy 不能混着装。

### 1.2 为什么版本必须对得上

我一开始以为“ROS 2 就是一个 Python 包，pip 装一下就行”，实际不是。ROS 2 的二进制包是按 Ubuntu 发行版和 CPU 架构编译的，apt 源里包名、依赖版本、Python ABI、glibc 版本都绑在对应的 Ubuntu 上。比如 Jazzy 的 `rclpy` 是给 Python 3.12 和 Ubuntu 24.04 的库编译的，把它硬塞到 22.04 上，轻则依赖解析失败，重则编译好的扩展模块加载不了。REP 2000 里把这种对应关系写成 Tier 1 / Tier 2 平台；Tier 1 是官方重点测试的，绝大多数普通用户就应该待在这个范围内。

我实际环境是 Ubuntu 24.04.5、Jazzy、Python 3.12.3，rclpy 7.1.13，Fast DDS 2.14.8；`ros-jazzy-rmw-cyclonedds-cpp` 2.2.4 和 Cyclone DDS 0.10.5 是我后来额外装上做切换验证的。版本记录在 `docs/logs/environment.txt`。

---

## 2. 任务 1：自定义消息的发布与订阅

### 2.1 我的实现和数据流

`NumPair.msg` 只有两个 `int32`。发布者节点 `/num_pair_publisher` 创建 `/num_pair` 话题的 Publisher，用 Timer 每 1 秒发一次；`num1` 和 `num2` 都从 1 开始，每次发布后各自加 1。订阅者 `/num_pair_subscriber` 创建 Subscriber，收到消息后计算 `num1 + num2` 并打印。

实际跑起来的状态是：

```text
发布者: Published: num1=1, num2=1
订阅者: Received: num1=1, num2=1, num1 + num2 = 2
发布者: Published: num1=2, num2=2
订阅者: Received: num1=2, num2=2, num1 + num2 = 4
```

这里的加法是订阅者的回调里算的，不是在发布者里算好再发。Topic 只负责把 `NumPair` 原样传过去，怎么解释这两个字段是订阅方自己的事——这也是自定义消息接口的意义。

### 2.2 用到的类和方法

这张表按“调用时机”来记，比按字母背 API 更直观。

| 类 / 方法 | 参数 | 作用 / 返回值 | 调用时机 |
|---|---|---|---|
| `rclpy.init(...)` | `args` 可传命令行参数；还有 `context`、`domain_id` 等关键字参数 | 初始化 rclpy 和底层 context，返回 `None` | 进程开始时，创建 Node 之前 |
| `Node.__init__` | `node_name` 是节点名；常用关键字参数有 `namespace`、`context`、`parameter_overrides`、`use_global_arguments` 等 | 创建节点对象，返回 Node 实例 | 每个节点进程开始时调用一次 |
| `Node.declare_parameter` | `name`、`value`、`descriptor` 等 | 声明参数，返回 `Parameter`。我的发布者用它声明 `publish_period`、`start_value` | 节点初始化阶段；参数要在使用前声明 |
| `Node.get_parameter` | `name` | 返回 `Parameter`，真正的值在 `.value` 里 | 节点初始化阶段读取参数 |
| `Node.create_publisher` | `msg_type`、`topic`、`qos_profile`；关键字参数还有 `callback_group`、`event_callbacks` 等 | 返回 `Publisher`。我的参数是 `NumPair`、`/num_pair`、深度 10 | 节点初始化阶段 |
| `Publisher.publish` | 消息对象 `msg` | 把消息交给 DDS，返回 `None`。注意它返回时不代表对方已经处理完 | 每次 Timer 回调里 |
| `Node.create_timer` | `timer_period_sec`、`callback`，还有 `callback_group`、`clock`、`autostart` | 返回 `Timer`，周期性地调用回调 | 节点初始化阶段 |
| `Node.create_subscription` | `msg_type`、`topic`、`callback`、`qos_profile`；还有 `callback_group`、`raw` 等 | 返回 `Subscription` | 节点初始化阶段 |
| 发布者 Timer 回调 `_publish` | `self`，无其他参数 | 构造并发布消息，返回 `None` | 每个发布周期被 executor 调用 |
| 订阅者回调 `_on_message` | `msg`，类型是 `NumPair` | 计算并打印；返回值会被忽略 | 订阅到消息、executor 处理到这个实体时被调用 |
| `rclpy.spin(node)` | `node`，可选 `executor` | 阻塞执行回调，直到 shutdown，返回 `None` | `main()` 中，初始化完成后 |
| `rclpy.spin_once(node, timeout_sec=...)` | `node`，关键字参数 `timeout_sec` | 处理一个就绪回调或等到超时，返回 `None` | 任务 2 的客户端里，用来一边收反馈一边检查取消条件 |
| `rclpy.ok()` | 无 | 返回 context 是否仍正常 | 退出清理阶段 |
| `Node.destroy_node()` | 无 | 销毁节点，返回 `None` | 退出前 |
| `rclpy.shutdown()` | 可选 `context` | 关闭 rclpy，返回 `None` | 进程退出前 |

补充几个参数和语义：

- `create_publisher` 的 `qos_profile` 我传的是整数 `10`，rclpy 会把它解释成深度为 10 的 QoS。默认是 RELIABLE、VOLATILE、KEEP_LAST。发布者不会给后加入的订阅者补发历史数据。
- 发布回调里的 `publish()` 只负责把消息交给中间件，不等待订阅者。订阅者的回调是异步发生的，可能在另一个进程里。
- 节点构造函数里调用的 `create_*` 都只是把实体注册进节点，真正在“跑”要等 `rclpy.spin()` 把 executor 转起来。
- 我为了按 Ctrl+C 时干净退出，在 `spin` 外层同时捕获了 `KeyboardInterrupt` 和 `rclpy.executors.ExternalShutdownException`。Jazzy 里按下 Ctrl+C 时，信号处理可能先关闭 context，单捕 `KeyboardInterrupt` 不一定会走到正常清理。

### 2.3 实际跑的时候发现的一个小坑

做验收日志时，我先启动订阅者，看到 `Subscriber started` 就马上启动发布者，结果发布者发了 1、2、3、4、5、6，订阅者只打出了 2、3、4、5、6：数字 1 在订阅者的 DDS 订阅还没和发布者匹配的时候发出去了。后面在两者之间留了 3 秒，1 到 6 就都能收到。

这件事让我理解了 VOLATILE QoS 和“发现”的关系：节点的日志打印出来只代表节点进程起来了，不代表 Discovery 已经完成，也不代表两端已经匹配。普通 sensor/控制数据用 VOLATILE 是常规做法；如果第一条也不能丢，要么调整启动顺序、留发现时间，要么认真考虑 history/durability 和可靠性设计，而不是盲目把延迟调大。

---

## 3. 任务 2：CountUp Action

### 3.1 Goal、Feedback、Result 在代码里分别是什么

`CountUp.action` 的三段在生成 Python 类型后分别变成：

- `CountUp.Goal`：只有 `target`，是客户端提出的“我要从 1 数到几”。
- `CountUp.Result`：只有 `final_count`，是结束后服务端给出的最终答案。
- `CountUp.Feedback`：只有 `current_count`，是执行过程中每次的进度。

服务端和客户端用到的类、方法、回调如下。这里的“调用时机”很关键，因为 Action 的回调不是按代码顺序调用的，而是由 executor 在收到相应事件时触发。

### 3.2 服务端

| 类 / 方法 / 回调 | 做什么，参数和返回 | 什么时候被调用 |
|---|---|---|
| `ActionServer.__init__` | 参数有 `node`、`action_type`、`action_name`、`execute_callback`、`goal_callback`、`cancel_callback`、`handle_accepted_callback`、`callback_group`、若干 QoS 参数、`result_timeout`。返回 ActionServer 实例 | 服务端节点初始化时。我传了 `CountUp`、`/count_up`、三个回调，以及一个 `ReentrantCallbackGroup` |
| `goal_callback(goal_request)` | 收到新目标时调用。`goal_request` 是 `CountUp.Goal`。返回 `GoalResponse.ACCEPT` 或 `GoalResponse.REJECT` | 客户端发来 `send_goal` 请求、服务端决定接不接受时。`target <= 0` 时在这里直接 `REJECT` |
| `cancel_callback(goal_handle)` | 收到取消请求时调用。参数是 `ServerGoalHandle`，不是取消请求消息本身。返回 `CancelResponse.ACCEPT` 或 `CancelResponse.REJECT` | 客户端调用 `cancel_goal_async()`、服务端处理 cancel 请求时。返回 ACCEPT 后目标状态会转入 `CANCELING`，执行回调里就能看到 `is_cancel_requested` 变成 True |
| `execute_callback(goal_handle)` | 真正执行目标。参数是 `ServerGoalHandle`，返回值必须是 `CountUp.Result`。我这里是每秒计数、发 Feedback，最后返回结果 | 目标被接受后，由 executor 作为任务执行；执行期间可以阻塞 |
| `goal_handle.request` | 属性，返回 `CountUp.Goal`，从中读 `target` | 在 `goal_callback` 里读 `goal_request`；在执行回调里一般读 `goal_handle.request` |
| `goal_handle.is_cancel_requested` | 属性，返回 `bool` | 执行回调中周期性检查。我的代码在 sleep 前后各查一次 |
| `goal_handle.publish_feedback(feedback)` | 发送一个 `CountUp.Feedback`，返回 `None` | 每次计数之后、目标还没结束的时候 |
| `goal_handle.succeed()` | 把目标标为成功，返回 `None`（可选传 response） | 正常数到 target 之后。随后执行回调返回 Result |
| `goal_handle.canceled()` | 把目标标为取消，返回 `None`（可选传 response） | 发现取消请求之后。随后执行回调返回实际计数的 Result |
| `goal_handle.abort()` | 把目标标为中止，返回 `None` | 出现异常或无法完成时可以调用；本次正常流程和取消流程没有用它 |
| `goal_handle.is_active` / `status` | 属性，分别表示目标是否仍在执行和当前状态 | 需要查询状态时；服务端在目标已经进入终态后不能再调用 `succeed()` / `canceled()` |
| `MultiThreadedExecutor(num_threads=4)` | 创建多线程执行器，`add_node` / `remove_node` / `spin` 分别添加、移除和运行节点 | 服务端入口。执行回调里 `time.sleep(1.0)` 会占住一个线程，必须让取消回调能在另一个线程被处理 |
| `ReentrantCallbackGroup()` | 可重入回调组，允许该组内的回调并发进入 | 作为 `ActionServer` 的 `callback_group` 传入 |

服务端这条链是：`goal_callback` 先决定接不接受 → 接受后 executor 执行 `execute_callback` → 执行时发 `publish_feedback` → 结束时用 `succeed` 或 `canceled` 进入终态 → 执行回调返回 Result，ActionServer 再把 Result 存给 `get_result` 服务。如果没有显式调用这三种终态方法，ActionServer 在回调结束时会把目标当成 aborted，这是看 `rclpy` 源码时确认的。

### 3.3 客户端

| 类 / 方法 / 回调 | 做什么，参数和返回 | 什么时候被调用 |
|---|---|---|
| `ActionClient.__init__` | 参数有 `node`、`action_type`、`action_name`，关键字参数有 `callback_group` 和 goal/result/cancel/feedback/status 的 QoS。返回 ActionClient 实例 | 客户端节点初始化时。我用 `CountUp` 和 `/count_up` |
| `wait_for_server(timeout_sec=...)` | 等待 Action 服务端出现，返回 `bool`。我设了 10 秒 | 发送目标之前。超时就打印错误并退出 1 |
| `send_goal_async(goal, feedback_callback=None, goal_uuid=None)` | 发送 Goal，返回 `Future`；Future 完成后的结果是 `ClientGoalHandle`。`goal_uuid` 不传时由库生成 | 客户端一次任务开始时。`feedback_callback` 在这里绑定到该 goal，后续收到 Feedback 时会调用 |
| `ClientGoalHandle.accepted` | 属性，返回 `bool`，表示服务端是否接受目标 | `send_goal_async` 的 Future 完成后检查 |
| `ClientGoalHandle.get_result_async()` | 请求最终结果，返回 `Future`。完成后拿到的响应里有 `.status` 和 `.result` | 目标被接受后。客户端在等待结果期间继续 spin，才能收到 Feedback |
| `ClientGoalHandle.cancel_goal_async()` | 发起异步取消请求，返回 `Future`（它的结果里有 `goals_canceling`） | 收到第 N 次反馈后调用一次；本实现是 3 次 |
| Feedback 回调 `feedback_callback(feedback_message)` | 参数是反馈包装消息，里面有 `feedback.current_count`；我的回调只累加计数并打印，返回 `None` | executor 处理到 Feedback 时被调用 |
| `rclpy.spin_until_future_complete(node, future, timeout_sec=...)` | 在 future 完成或超时前持续处理回调，返回 `None` | 等待 Goal 响应时。它期间也会处理 Feedback 等回调 |
| `rclpy.spin_once(node, timeout_sec=0.1)` | 处理一个就绪回调或等 0.1 秒 | 等待最终结果、同时检查是否达到取消阈值时，循环调用 |
| `GoalStatus` | 常量集合，例如 `STATUS_SUCCEEDED=4`、`STATUS_CANCELED=5`、`STATUS_ABORTED=6` | 拿到最终响应后，用 `.status` 映射成可读字符串 |

有一处调用方式需要说明：`cancel_goal()` 和 `get_result()` 是阻塞版本，rclpy 的注释明确说不要在回调里调用，否则可能死锁。我用的是异步版本，而且把它放在主循环里检查阈值后调用，没有在 Feedback 回调里直接调用。这样主流程可以继续 `spin_once` 去处理取消响应和最终结果。

### 3.4 Goal、Feedback、Result 的区别

- **Goal 是“请求”**：客户端发给服务端，一次任务对应一个 goal，带有唯一的 goal ID。Goal 里写的是目标（这里是 `target`）。服务端可以接受也可以拒绝；被拒绝的 goal 不会执行，也不会有后续的 Feedback 和 Result。
- **Feedback 是“过程”**：服务端在执行过程中可以发任意多次，内容是当前进度（这里是 `current_count`）。它不是最终答案，也不决定目标是否成功。Feedback 是附加信息，客户端不能只靠最后一条 Feedback 推断最终结果。
- **Result 是“终局”**：目标进入终态后，客户端通过 `get_result` 拿到一次 Result（这里是 `final_count`），它有且只有一次。Result 和最终状态（`GoalStatus`）一起说明是成功、取消还是中止。取消时 Result 仍有意义，因为“实际数到了几”需要保留；成功时则是 target 本身。

拿验收用例说：`target=10 --cancel-after 3` 中，客户端先看到 3 条 Feedback（1、2、3），取消后最终 Result 是 `final_count=3`，状态是 `CANCELED`。如果恰好第 3 条 Feedback 丢失，客户端打印的进度可能少一条，但 Result 仍然应该以服务端实际返回的为准。这也说明为什么 Final status 和 Final result 要分开看。

### 3.5 为什么计数器适合用 Action，而不是只用 Topic

任务 1 的 Topic 是“持续广播一个状态”，发出去就完了，谁在听、听没听到、要不要回传结果，发布者都不管。计数器不是这种模式：

- 它是一次**有开始和结束的任务**，不是永远在广播传感器数据；
- 客户端要知道目标有没有被**接受**，`target=0` 要被拒绝；
- 执行过程中要看**进度**，而不是只有一个最终值；
- 中途要能**取消**，取消后要得到实际计数的结果；
- 结束时要有明确的**终态**（成功 / 取消 / 中止）和最终 Result。

这些正是 Action 提供的语义：Goal 加确认，Feedback 报进度，Result 和状态收尾，Cancel 打断执行。只用 Topic 要做到同样的事情，至少得自己设计几个话题（goal、feedback、result、cancel），再维护 goal ID、状态机、旧消息去重和取消确认；那其实是在重新实现一个 Action。Action 在协议层帮我们把这些做好，客户端也不用为每个任务手写一套关联逻辑。

反过来，如果是固定频率广播一个温度传感器读数，用 Action 就过重了，Topic 更自然；如果是瞬间完成的请求-响应（比如“查一下当前参数”），Service 就够了。这个任务“数 5 秒、中途能取消、最后还要结果”，是典型的 Action 场景。

### 3.6 实际实现时踩到的点

1. **服务端必须能在执行回调睡眠时接收取消请求。** 我使用了 `MultiThreadedExecutor(4)` 和 `ReentrantCallbackGroup`。如果用的是单线程、互斥回调组，执行回调里的 `time.sleep(1.0)` 会占住唯一的线程，`cancel_callback` 和 `get_result` 很可能要等执行结束才被处理，取消的体验就不对了。
2. **取消回调的参数是 `goal_handle`，不是 cancel request。** 我一开始以为它会收到一个请求对象，后来确认 `cancel_callback(self, goal_handle)` 里要用 `goal_handle.request.target` 取目标。
3. **取消的生效时机不是零延迟。** 服务端在每次 `sleep` 前后检查 `is_cancel_requested`，所以从客户端在第 3 条反馈后发出取消请求，到服务端真正返回 canceled，最多要等当前这一秒的 sleep 结束。结果里的 `final_count` 仍然是 3，因为取消期间没有再加计数。
4. **取消可能输给正常完成。** 如果目标很小（例如目标 3、`--cancel-after 3`），第 3 条反馈刚收到时服务端可能已经走到成功分支。客户端必须打印服务端返回的真实状态；我的实现不会因为“发出过取消”就强行写 `CANCELED`，而是按真实状态显示，必要时给警告。验收用的目标 10 留出了足够余量，所以稳定得到取消。
5. **同一个 Action 名同时开两个服务端会乱。** 我并行跑两个验收用例时忘了它们都在默认通信域里，两个进程都叫 `/count_up`，客户端收到了重复的反馈，并打印 `Ignoring unexpected goal response` / `Ignoring unexpected cancel response`。之后改为每次只开一个服务端，问题消失。这个日志也提醒我：Action 是按名字在 DDS 里发现服务端的，同名服务端不是“随便多开一个就行”。
6. **反馈的数量和取消阈值。** 我是在主循环里检查 `feedback_count >= cancel_after` 后再调用取消，而不是在 `feedback_callback` 里直接调用。这样所有异步调用都从主流程发起，逻辑更清楚，也不需要担心回调里阻塞。

这些实现细节也解释了测试里的日志：服务端记录 `Feedback: current_count=1..3`，客户端记录第 3 次反馈后 `calling cancel_goal_async()`，服务端随后打印 `Cancel request received...` 和 `Goal canceled: final_count=3`，客户端打印 `Final status: CANCELED`、`Final result: final_count=3`。

---

## 4. 任务 3：Topic 和 Action 的底层通信原理

### 4.1 Topic 从一行 `publish()` 到网络上的数据

我自己把这条路径拆成六层。官方并没有规定“必须分成六层”，这是为了方便理解。大致是：

```text
应用层：Node、Publisher、执行器回调
   ↓
客户端库：rclpy → rcl → rosidl 生成的消息类型支持
   ↓
RMW 接口：rmw_create_publisher / publish 等；具体实现由 RMW 选择
   ↓
DDS 实现：Fast DDS 或 Cyclone DDS
   ↓
DDS/RTPS 协议：DCPS 实体、发现、QoS、CDR 序列化、RTPS 报文
   ↓
传输与网络：UDP 单播/组播、共享内存，必要时 TCP；本机回环/局域网/防火墙
```

逐层说：

1. **应用层**
   Node 里创建 Publisher、Timer。Timer 触发回调，回调里调用 `publish(msg)`。这一层只关心消息内容和业务，不关心字节怎么走。
2. **客户端库层**
   Python 代码经过 `rclpy`，再通过 C 扩展进入 `rcl`。Executor 负责从中间件等待集合（wait set）里取出就绪事件并调用对应回调；`rclpy.spin` / `spin_once` 就是在驱动这件事。消息类型和序列化由 `rosidl` 生成的类型支持代码完成，报文通常按 CDR（Common Data Representation）编码。
3. **RMW 接口层**
   RMW（ROS Middleware）是 ROS 2 定义的一组抽象接口，例如创建/销毁 Publisher、Subscriber、Service、Action 相关实体，发送消息，读取消息，等待事件。具体实现是 `rmw_fastrtps_cpp` 或 `rmw_cyclonedds_cpp`。这一层会把 ROS 2 的 QoS（reliability、durability、history、deadline 等）翻译成对应 DDS 实现的 QoS。
4. **DDS 实现层**
   我的 Jazzy 默认是 Fast DDS 2.14.8。每个节点对应一个 DDS DomainParticipant；每个发布者对应一个 DataWriter，订阅者对应一个 DataReader，Topic 名字和消息类型要在两端匹配。DDS 还负责不同类型之间的匹配和 QoS 兼容性检查。
5. **DDS 发现与 RTPS**
   DDS 使用 RTPS 作为互操作协议。发现分两步：SPDP 负责发现同一个 domain 里的 Participant，SEDP 负责交换端点（writer/reader）信息，之后按 topic 名、类型和 QoS 进行匹配。匹配成功后，writer 发消息，reader 收消息。QoS 不兼容时（比如一个要求 RELIABLE、一个只提供 BEST_EFFORT），两端不会匹配成功。
6. **传输层与操作系统**
   发现和数据默认走 UDP；Fast DDS 还支持共享内存传输（本机同主机时常用）、TCP 等，Cyclone DDS 可通过 Iceoryx 使用共享内存。是否跨机器能收到，最终取决于网卡、IP、路由、防火墙是否放行，以及组播有没有被交换机/无线网络禁掉。组播被禁时，DDS 的发现会出问题，需要用单播 peer 或 Discovery Server 等方式。

所以“我在一台机器上发布话题，局域网里另一台机器能订阅”并不是有某个中央服务器帮忙转发。只要两台机器在同一个 ROS_DOMAIN_ID 对应的 DDS domain 里，发现能互相看到，topic 名、类型、QoS 能匹配，网络可达，数据就会由 writer 直接发给匹配上的 reader。反过来说，如果 A、B 的 `ROS_DOMAIN_ID` 不一样，或者主机防火墙挡住了 UDP，或者组播根本不通，即使 `ros2 topic list` 看起来正常，也可能互相收不到。

`ROS_DOMAIN_ID` 默认是 0，它会影响 DDS 的 domain。做多机实验或想隔离两个实验时，我们通常让所有相关终端使用同一个非零 domain。容器、虚拟机、双网卡场景里尤其要注意“到底走哪块网卡”。

### 4.2 Action 其实是“三个 Service + 两个 Topic”

我一开始以为 Action 是一个独立的 DDS 通信原语，实际用 `ros2 action info` 和隐藏端点查询以后，发现 Jazzy 里的 Action 是根据 `.action` 类型生成一组 service/topic，再由 `rcl_action` 在上层组织状态机。

服务端只有 `/count_up` 时，实际存在：

```text
Service:
  /count_up/_action/send_goal    [CountUp_SendGoal]   # 提交目标、拿接受/拒绝
  /count_up/_action/get_result   [CountUp_GetResult]  # 查询最终结果和状态
  /count_up/_action/cancel_goal  [action_msgs/srv/CancelGoal]  # 请求取消

Topic:
  /count_up/_action/feedback     [CountUp_FeedbackMessage]     # 进度
  /count_up/_action/status       [action_msgs/msg/GoalStatusArray]  # 所有 goal 的状态数组
```

具体对应关系：

- 客户端要开始任务，先通过 `send_goal` 发 Goal。服务端的 `goal_callback` 返回接受/拒绝，响应里带 goal ID。Goal 本身和“接受结果”是一个请求-响应过程。
- 执行过程中，服务端通过 feedback topic 发 `CountUp_FeedbackMessage`，里面除了用户的 `CountUp.Feedback`，还有 goal ID，这样客户端才能把反馈和这一次的 goal 对上。
- 结束或取消后，Result 通过 `get_result` service 取回，响应里同时有 `GoalStatus` 和 `Result`。这也解释了为什么只看 `final_count` 不够：同样的 `final_count` 可能对应成功，也可能对应取消，状态由 goal status 决定。
- 取消请求通过 `cancel_goal` service 发出，响应里会列出哪些 goal 正被取消。取消不是 DDS 的“停止发送”命令，而是一个上层状态转换。
- `status` topic 发的是 `GoalStatusArray`。在 Jazzy 默认配置下，我用 `ros2 topic info --verbose` 看到它的 durability 是 TRANSIENT_LOCAL，意思是它保存最后一份状态，晚加入的客户端也能拿到；feedback 发布者的 durability 是 VOLATILE，reliability 是 RELIABLE。这个 QoS 是当前版本/默认配置下的实际值，不代表所有 ROS 2 版本都完全一样，实际调试时应该用 `ros2 topic info --verbose` 再看。

`ros2 node info /count_up_server` 默认只显示“Action Servers”这一项，不列出隐藏的 service/topic；要看全，需要 `ros2 topic list --include-hidden-topics` 和 `ros2 service list --include-hidden-services`。Action 的完整查询输出在 `docs/logs/action_internals.txt`。

这也回答了一个容易混淆的问题：Action 的底层仍然是 DDS 的 topic/service，发反馈、收状态、发目标都要经过 RMW、DDS 和网络；Action 只是 ROS 2 在客户端库和执行器层面提供的“长任务”抽象，不是另一种独立的传输协议。

### 4.3 Fast DDS 和 Cyclone DDS

ROS 2 的 RMW 层是可替换的，Jazzy 里常见的是：

| 对比项 | Fast DDS | Cyclone DDS |
|---|---|---|
| 开发方 | eProsima | Eclipse Foundation |
| 本机版本 | `ros-jazzy-fastrtps` 2.14.8 | `ros-jazzy-cyclonedds` 0.10.5 |
| ROS 2 RMW 包 | `rmw_fastrtps_cpp` 8.4.6，Jazzy 默认 | `rmw_cyclonedds_cpp` 2.2.4，额外安装 |
| 切换方式 | 不设置 `RMW_IMPLEMENTATION`（默认）或设为 `rmw_fastrtps_cpp` | `export RMW_IMPLEMENTATION=rmw_cyclonedds_cpp` |
| 配置特色 | XML profile、Built-in Discovery Server、TCP、共享内存等支持较丰富 | 配置可通过 XML/URI，支持 Iceoryx 共享内存，社区里也有人用它做低延迟/低资源场景 |
| 本次实测 | 所有验收用例和截图默认使用 | 任务 1 的发布/订阅切换运行过，收发数值一致 |

两者都实现了 OMG DDS 和 RTPS，所以 ROS 2 的 API 基本不变，`ros2 topic`、`ros2 action`、`rclpy` 的代码也不用改。真正变化的是发现方式、QoS 映射细节、内存和线程模型、可用的配置项和工具。我在虚拟机里没有做严格的延迟/吞吐 benchmark，所以不能凭感觉说“Cyclone 一定更快”；实际选型要在目标网络、消息频率和 QoS 下测。比较稳妥的做法是同一个通信域里的节点、CLI 工具统一用同一种 RMW，不要一半 Fast DDS 一半 Cyclone DDS，然后期望服务、Action 和类型发现都完全互通。

我实际切换过一次：在任务 1 的两个终端都设置 `RMW_IMPLEMENTATION=rmw_cyclonedds_cpp` 后，发布者和订阅者仍能按 1 秒周期看到 `num1 + num2`；版本和输出记在 `docs/logs/environment.txt`。这也说明 ROS 2 的消息接口和 Action 语义是建立在 RMW/DDS 之上的一层约定。

### 4.4 DDS 发现：为什么不用指定对方的 IP

ROS 2 的节点之间没有“先连服务器再转发”的步骤。每个 Participant 默认通过组播做 SPDP 发现，发现之后用单播交换端点信息；端点匹配成功后建立数据通道。所以只要在同一个 domain、同一个网络能发现，topic 就能通，代码里不需要写对方 IP。

这也带来工程上的坑：虚拟机的多张网卡、桥接模式、防火墙、组播、Wi-Fi 客户端隔离都会影响发现。项目里如果出现“本机两个节点能通，另一台机器不行”，我会先确认 `ROS_DOMAIN_ID`、网卡选择、UDP 端口和组播；多人共用网络时，使用 Discovery Server 或给节点指定单播 peer 会比让所有节点组播更可控。这些是 ROS 2/DDS 的部署问题，不是业务代码的 bug。

### 4.5 ROS 2 真的是必须的吗？主要优势是什么

**不是必须的。** 做机器人通信，可以选择：

- 直接使用 DDS（Fast DDS、Cyclone DDS 等）而不使用 ROS 2 的节点、消息和工具；
- 使用 ROS 1（Noetic 是最后的版本，已经停止支持）；
- 使用 ZeroMQ、MQTT、WebSocket 或自己写 TCP/UDP 协议；
- 使用其他机器人框架或中间件（如 LCM、YARP、Orocos 等）。

如果只是两个 Python 脚本互传几个整数，用 ROS 2 要装一堆依赖、处理 DDS 发现，确实偏重。这个任务本身用 socket 也能完成，甚至更短。

但我实际做完这三个任务后，觉得 ROS 2 的价值不只是“能通信”：

1. **标准接口和类型系统。** `.msg` / `.action` 定义完，Python、C++ 都能生成类型，话题名、字段名、服务/动作语义一致。不用每换一个语言就重新定义协议。
2. **DDS 的能力被包装成了可用接口。** 发现、QoS、可靠/尽力而为、持久化状态这些参数，对上层是 `QoSProfile`、Action 生命周期等概念；我们不用自己写发现协议或重传机制。
3. **工具链和生态。** `ros2 topic/action/service/info`、`rosbag2`、`rviz2`、`rqt`、`launch`、`tf2`，以及 Nav2、MoveIt、Gazebo 等，都是建立在统一接口之上的。做比赛机器人时，这些复用比单次通信更重要。
4. **多语言和模块化。** 视觉节点用 Python、控制节点用 C++ 是常见组合，ROS 2 用标准消息和 DDS 把它们连起来；还可以把节点分布到不同机器/容器里。
5. **去中心化和可扩展。** DDS 不依赖一个中心 master，节点加入/退出和发现是动态的；Action 又提供了一种标准的长任务模式。
6. **社区和资料。** 教程、发行版、问答和第三方包多，遇到问题更容易找到参考。

代价也很明显：需要理解 DDS 的 discovery、QoS、domain，节点多了以后调试要会看 `ros2 node/topic info`；Action 的状态机和取消时机如果不清楚，很容易写出“以为取消了其实已经成功”的代码；还有额外的构建和运行依赖。ROS 2 也不是 RTOS，它不自动保证实时性，配置安全（DDS Security）也不是默认打开的。

至于“ROS 2 是不是就是一个通讯工具”，我的理解是：通信是它的底座，但它还包括节点生命周期、参数、执行器、构建与包管理、标准接口、工具和机器人生态。ROS 2 自己不实现 DDS，而是通过 RMW 选择 Fast DDS、Cyclone DDS 等实现；所以它既是“通信中间件的上层标准”，也是一个机器人软件的开发框架。

---

## 5. 参考和我自己的验证入口

官方资料：

- [ROS 2 Releases](https://docs.ros.org/en/lyrical/Releases.html)
- [REP 2000: ROS 2 Releases and Target Platforms](https://ros.org/reps/rep-2000.html)
- [Understanding ROS 2 Actions](https://docs.ros.org/en/jazzy/Tutorials/Beginner-CLI-Tools/Understanding-ROS2-Actions/Understanding-ROS2-Actions.html)
- [ROS 2 Action design](https://design.ros2.org/articles/actions.html)
- [rclpy action API](https://docs.ros2.org/jazzy/api/rclpy/api/actions.html)
- [About Different Middleware Vendors](https://docs.ros.org/en/jazzy/Concepts/Intermediate/About-Different-Middleware-Vendors.html)
- [Fast DDS Documentation](https://fast-dds.docs.eprosima.com/en/latest/)
- [Cyclone DDS Documentation](https://cyclonedds.io/docs/)

仓库里的验证材料：

- 任务 1 日志：`docs/logs/task1_pub_sub.txt`
- 任务 2 正常完成：`docs/logs/task2_success.txt`
- 任务 2 非法目标：`docs/logs/task2_reject.txt`
- 任务 2 取消：`docs/logs/task2_cancel.txt`
- Action 底层实体查询：`docs/logs/action_internals.txt`
- 环境与 RMW 版本：`docs/logs/environment.txt`
- 四张运行截图：`docs/images/`
