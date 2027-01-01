# B3 运动控制 —— Go2 四足机器人：站立、前进、转向、停止；搭载机械臂运放物资块

姓名：禤承麟　方向：B3 运动控制　仓库：https://github.com/Duckcaca/XiaoPing_XuanChenglin

我用官方的 Go2 仿真工程（`unitree_go2_ros2_jazzy`：CHAMP 步态控制器 + Go2 模型 + Gazebo 世界）完成了 B3.1 和 B3.2：B3.1 用 ROS 2 速度指令让 Go2 站立、前进、转向、停止，并读回机身高度、姿态、关节角；B3.2 给 Go2 装一个单关节机械臂 + 吸盘，开到物资块旁夹起，运到目标区放下。官方五个包的代码一行没改，新增内容是一个 Xacro 文件、世界里加一个物资块模型，以及四个不编译的脚本。

环境是 Ubuntu 24.04 + ROS 2 Jazzy + Gazebo Harmonic，物理引擎 bullet-featherstone。CHAMP、robot_localization、ros2_control（gz_ros2_control、joint_trajectory_controller）都是官方原版。

## 快速开始

工作区 `go2_ws`（源码在 `go2_ws/src/unitree_go2_ros2_jazzy`），脚本在 `gripper/`。在本仓库里它们位于 `B3/go2_ws` 和 `B3/gripper`；下文命令按“从零重建”装在家目录的写法给出（`~/go2_ws`、`~/gripper`），在仓库里直接用时把路径换成 `B3/...` 即可，两个 shell 脚本会自动找 `../go2_ws`。新终端默认已 source（`.bashrc` 里有 `source ~/go2_ws/install/setup.bash`）。

### 1. 构建
全新机器先装依赖（只做一次）：`sudo apt install ros-jazzy-ros-gz ros-jazzy-gz-ros2-control ros-jazzy-ros2-controllers ros-jazzy-robot-localization ros-jazzy-teleop-twist-keyboard ros-jazzy-xacro`


```bash
cd ~/go2_ws && colcon build --symlink-install     # 约 1 分钟，5 个包 Done、Failed 为空
```

`--symlink-install` 是为了改 Xacro、世界文件不用重新编译。

### 2. 启动

```bash
bash ~/gripper/b3_启动.sh 1     # B3.1：纯 Go2（官方 unitree_go2_robot.xacro）
bash ~/gripper/b3_启动.sh 2     # B3.2：Go2 + 机械臂吸盘（unitree_go2_robot_arm.xacro）
```

脚本先杀干净上次的 `ros2 launch` / `gz sim`，再执行 `ros2 launch unitree_go2_sim unitree_go2_launch.py`，B3.2 多传一个 `unitree_go2_description_path:=.../unitree_go2_robot_arm.xacro`。约 40 秒后 Gazebo 里狗四腿站直，终端出现 `joint_group_effort_controller ... active`，没有 `already loaded`。

### 3. B3.1：站立、前进、转向、停止

另开终端：

```bash
python3 ~/gripper/b3_1_motion_demo.py                      # 收到 /odom 和 /joint_states 后自动开始
ros2 topic pub -1 /b3_1/run std_msgs/msg/Empty "{}"       # 再跑一遍
python3 ~/gripper/b3_1_motion_demo.py --ros-args -p lin_speed:=0.2 -p t_forward:=5.0   # 改参数
```

依次打印：`[站立]`（基线：机身高度、姿态角、12 关节角）→ `[前进] 位移≈1.2 m  转向≈0°  阶段最大倾角` → `[转向] 转向≈+86°` → `[停止]`，最后是“停止后与站立基线对比”：高度变化、姿态、总位移、总转向、12 个关节角、IMU 模长（≈9.81 m/s² 表示静止站立）。

键盘遥控（可选）：

```bash
ros2 run teleop_twist_keyboard teleop_twist_keyboard -p speed:=0.2 -p turn:=0.5
```

鼠标点一下这个终端，`i` 前进、`,` 后退、`j`/`l` 转向、`k` 停、`q`/`z` 调速。

### 4. B3.2：夹取 → 搬运 → 放下

`b3_启动.sh 2` 启动后，先做一次体检（约 30 秒，六项检查，最后一项会自动发 0.2 m/s 走 3 秒量位移）：

```bash
bash ~/gripper/b3_诊断.sh          # 第 5 项“位移 ≥ 0.2 m”再往下做
```

起夹具节点（这个终端别关，反馈都打在这里）：

```bash
python3 ~/gripper/arm_action_node.py
```

预期打印 `已解除初始吸附` → `上电回正完成，等待指令`。

开车到物资块旁（物资块在正前方 0.8 m，臂够得着的距离约 0.4 m，按两下 `i` 就到）：

```bash
ros2 run teleop_twist_keyboard teleop_twist_keyboard -p speed:=0.2 -p turn:=0.5
```

夹取（任一终端）：

```bash
ros2 topic pub -1 /gripper/pickup std_msgs/msg/Empty "{}"
```

夹具节点打印 `【夹取】下压 → 吸住 → 回正` → `箱子已上背，可以开车了`。用 teleop 低速开到目标区，`k` 停稳，放下：

```bash
ros2 topic pub -1 /gripper/release std_msgs/msg/Empty "{}"
```

夹具节点打印 `【放下】下压 → 松开 → 回正` → `箱子已入区，臂已回正`。

演示完在启动终端 Ctrl+C；下次启动仍用 `b3_启动.sh`，它自带清场。

---

## 文件清单

| 文件 | 性质 | 说明 |
| --- | --- | --- |
| `~/go2_ws/src/unitree_go2_ros2_jazzy/unitree_go2_description/urdf/unitree_go2_robot_arm.xacro` | 新增 | B3.2 模型：`include` 官方 `unitree_go2_robot.xacro`，追加机械臂两个 link / 两个 joint，以及两个 Gazebo 插件 |
| `~/go2_ws/src/unitree_go2_ros2_jazzy/unitree_go2_description/worlds/default.sdf` | 修改 | 官方世界里加一个 `cargo_box` 模型（橙色 0.15×0.10×0.10 m，0.3 kg，位于 (0.8, 0, 0.1)），其余原样 |
| `~/gripper/b3_启动.sh` | 新增 | 清场 + 按模型启动 |
| `~/gripper/b3_1_motion_demo.py` | 新增 | B3.1 演示节点（rclpy） |
| `~/gripper/arm_action_node.py` | 新增 | B3.2 夹具动作节点（rclpy） |
| `~/gripper/b3_诊断.sh` | 新增 | 六项自动检查 |
| `champ`、`champ_base`、`champ_msgs`、`unitree_go2_description`（其余）、`unitree_go2_sim`（官方） | 未改 | 步态控制器、模型、launch、控制器参数 |

## 系统结构

```mermaid
flowchart LR
    T["teleop_twist_keyboard / b3_1_motion_demo.py"] -->|"/cmd_vel  Twist"| QC
    QC["quadruped_controller_node（CHAMP）<br/>步态规划 → 逆运动学"]
    QC -->|"/joint_group_effort_controller/joint_trajectory  200 Hz"| JTC
    subgraph CM["controller_manager（ros2_control，250 Hz）"]
        JSB["joint_states_controller"]
        JTC["joint_group_effort_controller<br/>（effort 接口，PID）"]
    end
    JTC -->|"12 个腿关节 effort"| HW["gz_ros2_control<br/>GazeboSimSystem"] <--> GZ["Gazebo（bullet-featherstone）"]
    HW -->|"/joint_states"| OUT["演示节点 / RViz"]
    GZ -->|"OdometryPublisher /odom、IMU /imu/data"| EKF["robot_localization ×2"] --> OUT
    subgraph ARM["机械臂夹具（B3.2，只走 gz transport）"]
        AN["arm_action_node.py"] -->|"/gripper/cmd_pos  gz.msgs.Double"| JPC["JointPositionController"]
        AN -->|"/gripper/attach /detach  gz.msgs.Empty"| DJ["DetachableJoint（parent=arm_link，child=cargo_box）"]
    end
```

腿的控制链是官方设计：`/cmd_vel` 进 CHAMP，它按 `gait.yaml` 的 trot 步态算每条腿的落足点，逆运动学解出 12 个关节角，以 200 Hz 往 `joint_trajectory_controller` 发一条只有一帧的轨迹；控制器用 `effort` 指令接口和 `ros_control.yaml` 里的 PID（p 100、i 0.2、d 1）算力矩，经 gz_ros2_control 写给 Gazebo。我在这条链上只做“发速度、读状态”和“加一条不影响腿的臂”。

## B3.1 用 ROS 2 控制四足

### 操作

见“快速开始”第 3 步。演示脚本是参数化的：`lin_speed`（默认 0.3 m/s）、`ang_speed`（0.5 rad/s）、`t_forward`（4 s）、`t_turn`（3 s）、`t_stop`（3 s）。

运行时可以同时看数据：

- `ros2 topic echo /joint_states`：静止时 12 个关节位置是站立角；前进时每条腿的三个关节周期性摆动（摆动相抬腿、支撑相后拖），转向时左右两侧髋关节幅值不对称。
- `ros2 topic echo /odom --field pose.pose`：前进 4 秒 `x` 增加约 1.2 m，`y` 基本不动；转向 3 秒 yaw 增加约 86°。
- `ros2 topic echo /imu/data --field linear_acceleration`：静止站立时模长约 9.8 m/s²。
- `ros2 topic hz /joint_group_effort_controller/joint_trajectory`：约 200 Hz，证明 CHAMP 在持续发指令。

### 原理

CHAMP 把 `/cmd_vel` 的线速度、角速度变成一个“身体相对落足点”的位移，再按 trot 步态分四相：每条腿在摆动相沿椭圆轨迹抬腿落点，支撑相以机身速度反向拖动。落足点减去髋关节位置，就是该腿在髋坐标系里的目标 $(x, y, z)$，用解析逆运动学解出髋、大腿、小腿三个关节角。身体的姿态（`/body_pose`）先经 `body_controller_` 把四个落足点整体平移旋转，再做逆解。所以发零速度狗就站住不动、保持站立高度 `nominal_height 0.225 m`，不需要额外的“停止”指令。

逆解出来的只是目标位置，怎么让腿真的到位是 ros2_control 的事：`leg.xacro` 里官方给每个关节声明了 `effort` 指令接口，`joint_trajectory_controller` 以 `effort` 为指令、位置为状态，用 PID 把位置误差变成力矩。这种“位置目标 → PID → 力矩”的接法比直接给位置更接近真机的电流控制。

一个数值上的坑：`gait.yaml` 里 `max_linear_velocity_x 0.3`，而 `teleop_twist_keyboard` 默认速度是 0.5，超出了步态调好的范围，腿摆动跟不上会拖地。所以键盘遥控带 `-p speed:=0.2`。

### 状态从哪来

`/joint_states` 由 `joint_state_broadcaster` 发，`/odom` 是 Gazebo 的 OdometryPublisher（50 Hz）和 IMU 分别进两个 `robot_localization` 的 EKF 融合后的 `/odom`（`two_d_mode`，yaw 取 IMU）。演示节点读 `/odom` 得到机身高度 `pose.position.z`、roll/pitch/yaw 和位移，读 `/joint_states` 打关节角，读 `/imu/data` 判静止。节点把 `use_sim_time` 设为 True，阶段时长按仿真时间算，电脑卡顿时每阶段仍走够仿真时间。

## B3.2 机械臂运放物资块

### 模型

`unitree_go2_robot_arm.xacro` 先 `include` 官方 `unitree_go2_robot.xacro`（整台 Go2 原样生成），再在同一个 `<robot>` 里追加：

| 部件 | 内容 |
| --- | --- |
| `arm_mount_joint`（fixed） | 装在 `trunk` 前上部 `xyz="0.30 0 0.06"` |
| `arm_base_link` | 0.08×0.08×0.02 m 底座，质量 0.001 kg |
| `arm_joint`（revolute，轴 y） | 限位 −120° ~ +95°，effort 30，`damping 0.1`；**0° = 臂水平前伸，−90° = 竖直向上** |
| `arm_link` | 0.32 m 黄色臂杆 + 末端红色圆柱吸盘（半径 0.05 m，中心在 x 0.34 m），总质量 0.05 kg |
| Gazebo 插件 1 | `JointPositionController`，控 `arm_joint`，`position_gain 10`，`initial_position −1.5708`，话题 `/gripper/cmd_pos` |
| Gazebo 插件 2 | `DetachableJoint`，`parent_link arm_link`，`child_model cargo_box`，`detachable true`，话题 `/gripper/attach`、`/gripper/detach` |

用 include 而不是复制官方文件，是为了 B3.1 和 B3.2 共用同一套腿、碰撞体和 `<ros2_control>` 声明，两个模型只在臂上有差别。启动时用 launch 自带的 `unitree_go2_description_path` 参数切换，这个参数同时喂给 `robot_state_publisher`、CHAMP 的 `quadruped_controller_node` 和 `state_estimation_node`，三处看到的是同一个模型。

臂没有接 ros2_control，而是用 Gazebo 自带的 `JointPositionController`，原因有两个：`ros_control.yaml` 里 `joint_trajectory_controller` 的 `joints` 列表是官方的 12 个腿关节，往里加臂要改官方配置；而臂只是单关节、两个预设角度，一个 P 控制器就够。代价是它走 gz transport 不走 ROS 2，所以需要 `arm_action_node.py` 做一层 ROS 2 接口。

吸附用 `DetachableJoint`：它在 `arm_link` 和世界里的 `cargo_box` 之间建一个可拆的固定约束，相当于“真空吸盘吸住箱子”。没有用接触力模拟真空，因为四足步行的震动足以让靠摩擦的抓取滑脱。

### 操作

见“快速开始”第 4 步。顺序是：体检 → 起夹具节点 → teleop 开到箱旁 → `/gripper/pickup` → 开到目标区 → `/gripper/release`。

### 动作序列

`arm_action_node.py` 订阅 `/gripper/pickup`、`/gripper/release`（`std_msgs/Empty`），收到后按预设序列执行：

| 步骤 | 夹取 | 放下 |
| --- | --- | --- |
| 1 | `move(DOWN_DEG=70°)`：臂向前下压，吸盘贴到箱顶 | 同左 |
| 2 | `grip()`：发 `/gripper/attach`，箱子焊到吸盘上 | `release()`：发 `/gripper/detach`，箱子留下 |
| 3 | `move(HOME_DEG=−90°)`：臂竖直向上，箱子坐在狗背上 | 同左 |

每步之间等 2 s 让关节到位（P 控制器约 1 s 收敛），吸附后等 0.5 s。`busy` 标志防止动作没跑完又被触发。臂回正到竖直向上是有意的：箱子的质心落在狗背正上方，不会在行走时把狗往前拽翻。

两个预设角度是实测调出来的：`DOWN_DEG 70°` 让吸盘刚好压在箱顶（箱顶离地 0.2 m，狗停在箱后约 0.4 m），`HOME_DEG −90°` 是平衡位。停车距离偏差 5 cm 以内都能吸到，再远就把 `DOWN_DEG` 减小两三度。

### 上电必须做的一件事

`DetachableJoint` 插件一上电就把 parent 和 child **焊在一起**，不处理的话仿真一开始箱子就直接飞到吸盘上，分不清是吸住的还是初始化送的。所以节点初始化时先等 2 秒发一次 `/gripper/detach`，再把臂回正一次（防止 `initial_position` 没生效、臂前平伸挡路），然后才打印“等待指令”。这个顺序不能反：先 detach 再 move，否则箱子被抬着走。

### 原理：为什么箱子能跟着狗走

`DetachableJoint` 建的约束把 `cargo_box` 并进 `arm_link` 所在的动力学树，箱子变成臂末端的一部分，重量（0.3 kg）由臂关节力矩平衡。臂竖直向上时箱子的重力线基本穿过臂轴，`effort 30` 的限位绰绰有余，行走时四足步态的颠簸只是让约束产生很小的内力。`/gripper/detach` 发来后约束解除，箱子恢复为自由刚体，在重力下落到地面。

## 排错

| 现象 | 先查什么 | 大概率原因和处理 |
| --- | --- | --- |
| 启动后狗趴着，终端有 `already loaded` | `ps aux \| grep gz` | 上次 `gz sim` 没退干净，控制器在旧进程里。用 `b3_启动.sh` 启动（自带 pkill） |
| 狗不动、终端无报错 | `bash ~/gripper/b3_诊断.sh` | 按六项结果定位：节点不在 → 看 launch 终端；控制器非 active → 等 40 s；`/joint_group_effort_controller/joint_trajectory` 无频率 → CHAMP 没发；有频率但位移 0 → 看狗是否翻倒、是否卡住 |
| `ros2 topic hz` 没输出 | 别用 `timeout 3` | `ros2` 命令行自身启动要 1–2 s，3 秒内还没来得及打印就被杀，会误判“没数据”。给 6 秒 |
| 键盘按了狗不动 | `ros2 topic info -v /cmd_vel` | 发布者应是 teleop、订阅者应有 `quadruped_controller_node` 和 `gazebo_bridge`；鼠标点一下 teleop 终端再按键；速度别超 0.3 |
| `ros2 topic pub` 卡在 `Waiting for matching subscription` | `ros2 node list \| grep arm_action` | 夹具节点没起来（终端 B 确认已打印 `等待指令`），或这个终端没 source |
| 一启动箱子就在吸盘上 | 夹具节点是否先打印 `已解除初始吸附` | `DetachableJoint` 默认上电焊接，节点没起或起晚了 |
| 吸不到箱子 | Gazebo 里看吸盘与箱顶间隙 | 停车距离不对或 `DOWN_DEG` 偏小；调 `DOWN_DEG`（步进 2°）或停车位置 |
| 吸住了但开起来狗翻 | 看臂是否竖直向上 | 臂没回正（节点是否打印 `回正` 完成），箱子力矩把狗拽翻 |
| 机器人突然消失 | — | 仿真运行时点了 Gazebo 的 Reset，ros2_control 插件不会重建，只能重启 |
| `b3_启动.sh` 没任何输出就退出 | 脚本里有没有 `set -u` | `set -u` 碰到 colcon `setup.bash` 里未定义的 `$COLCON_TRACE` 直接退出；去掉 `set -u` |

## 演示前的检查

```bash
ros2 pkg prefix unitree_go2_description                      # 能找到包
ros2 control list_controllers                                # 两个都是 active
ros2 topic hz /joint_group_effort_controller/joint_trajectory # 约 200 Hz
ros2 param get /robot_state_publisher robot_description | grep -c arm_link   # 0=纯狗，>0=带臂
gz topic -l | grep gripper                                   # 带臂时应有 cmd_pos / attach / detach
```

Gazebo 左下角实时因子接近 1 才说明机器跑得动。

## 答辩相关

架构图见上面“系统结构”。被问到某个设计在哪里时：

| 问题 | 看哪个文件 |
| --- | --- |
| 腿的关节名、限位、`<ros2_control>` 接口 | `unitree_go2_description/urdf/leg.xacro`（官方） |
| 腿控制器 PID、接口类型 | `unitree_go2_sim/config/ros_control/ros_control.yaml`（官方） |
| 步态参数、速度上限、站立高度 | `unitree_go2_sim/config/gait/gait.yaml`（官方） |
| 启动了哪些节点、模型参数怎么传 | `unitree_go2_sim/launch/unitree_go2_launch.py`（官方） |
| CHAMP 怎么从 `/cmd_vel` 算到关节角 | `champ_base/src/quadruped_controller.cpp`、`champ/include/champ/leg_controller.h`（官方） |
| 机械臂几何、臂控制插件、吸附插件 | `unitree_go2_description/urdf/unitree_go2_robot_arm.xacro` |
| 物资块的位置和尺寸 | `unitree_go2_description/worlds/default.sdf` |
| 夹取/放下动作序列、预设角度 | `~/gripper/arm_action_node.py` |
| B3.1 的速度、时长、读回的状态 | `~/gripper/b3_1_motion_demo.py` |

## 用到的第三方资源

| 资源 | 用途 | 许可 |
| --- | --- | --- |
| [unitree_go2_ros2_jazzy](https://github.com/RobInLabUJI/unitree_go2_ros2_jazzy)（含 [CHAMP](https://github.com/chvmp/champ)） | Go2 模型、launch、步态控制器 | BSD-3-Clause |
| [ros2_controllers](https://github.com/ros-controls/ros2_controllers) | `joint_trajectory_controller`、`joint_state_broadcaster` | Apache-2.0 |
| [gz_ros2_control](https://github.com/ros-controls/gz_ros2_control) | Gazebo 硬件接口 | Apache-2.0 |
| [robot_localization](https://github.com/cra-ros-pkg/robot_localization) | 里程计 EKF | Apache-2.0 |
| [teleop_twist_keyboard](https://github.com/ros-teleop/teleop_twist_keyboard) | 键盘遥控 | BSD |
| Gazebo Harmonic 的 `JointPositionController`、`DetachableJoint` 系统插件 | 臂关节控制、吸附 | Apache-2.0 |
| ROS 2 Jazzy、Gazebo Harmonic | 运行环境、RViz2、命令行工具 | Apache-2.0 |

参考文档：[ROS 2 Jazzy 教程](https://docs.ros.org/en/jazzy/Tutorials.html)、[ros2_control 文档](https://control.ros.org/jazzy/index.html)、[CHAMP 文档](https://github.com/chvmp/champ)。

开发过程中我用 AI 工具辅助查接口、排报错和整理这份文档。`unitree_go2_robot_arm.xacro`、`default.sdf`、两个 Python 节点和 shell 脚本的每一行都是我在仿真里跑过并且能逐行解释的。
