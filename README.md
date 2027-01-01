###以下为整理后考核提交的内容
# training_ws — 算法组考核 A 部分实现

<!-- B3:START -->
> 本仓库包含两部分：**A 部分**在根目录（`src/`，即 training_ws），**B3 部分**在 `B3/`（Go2 四足机器人站立/前进/转向/停止 + 搭载机械臂夹取、搬运、放下物资块）。两部分各自独立构建，环境相同：Ubuntu 24.04 + ROS 2 Jazzy + Gazebo Harmonic。

## 仓库结构

| 目录 | 内容 | 文档 |
| --- | --- | --- |
| `src/` | A 部分：`training_control` + 官方三个包 | 本文以下各节 |
| `B3/go2_ws/src/` | B3 部分：官方 `unitree_go2_ros2_jazzy` 五个包 + 带臂 Xacro + 加了物资块的世界 | [docs/README_B3_考核提交版.md](docs/README_B3_考核提交版.md) |
| `B3/gripper/` | B3 脚本：启动、演示、夹具、诊断 | 同上 |
| `docs/` | 两部分的提交版说明、B3 从零重建步骤 | — |
| `演示截图和视频/` | 演示素材 | — |
| `LICENSE`、`NOTICE` | 官方 training_ws 的许可声明（A 部分）；B3 所用的 unitree_go2_ros2_jazzy 为 BSD-3-Clause | — |

### B3 快速开始

```bash
sudo apt install ros-jazzy-ros-gz ros-jazzy-gz-ros2-control ros-jazzy-ros2-controllers ros-jazzy-robot-localization ros-jazzy-teleop-twist-keyboard ros-jazzy-xacro   # 全新机器只做一次
cd B3/go2_ws && colcon build --symlink-install     # 只做一次，约 1 分钟
bash B3/gripper/b3_启动.sh 1                       # B3.1 纯 Go2；参数 2 = 带机械臂
python3 B3/gripper/b3_1_motion_demo.py              # 另一个终端：站立 → 前进 → 转向 → 停止
```

B3.2（夹取 → 搬运 → 放下）的完整流程、原理和排错见 [docs/README_B3_考核提交版.md](docs/README_B3_考核提交版.md)。`B3/` 里有 `COLCON_IGNORE`，在根目录 `colcon build` 不会把 Go2 的包混进 A 部分的工作区。

<!-- B3:END -->

姓名：禤承麟　方向：B3 运动控制　仓库：https://github.com/Duckcaca/XiaoPing_XuanChenglin

我在官方发放的 `training_ws` 里新增了一个 `training_control` 功能包，用 ros2_control 把机器人的四个轮子、四个机械臂关节接进控制器，完成了 A1–A4：一键启动仿真、键盘遥控底盘、机械臂轨迹运动、用吸盘吸起物资块。官方的三个包我一行都没改，所有新增内容都在 `training_control` 里。

环境是 Ubuntu 24.04 + ROS 2 Jazzy + Gazebo Harmonic，用到的 ros2_control 4.50、ros2_controllers 4.43、gz_ros2_control 1.2.20 都是 apt 安装的原版，没有打补丁。

## 快速开始

每个新终端先 source 一下（`.bashrc` 里配好了的话可以跳过）：

```bash
source /opt/ros/jazzy/setup.bash
source ~/training_ws/install/local_setup.bash
```

### 1. 构建

第一次或者改过 `training_control` 里的文件后执行：

```bash
cd ~/training_ws
colcon build --symlink-install
source install/local_setup.bash
```

构建完成后 `install/` 下会出现 `training_control`。如果缺依赖，先跑一次 `rosdep install --from-paths src --ignore-src --rosdistro jazzy -y`。

### 2. 启动 (见截图1,2)

```bash
ros2 launch training_control control.launch.py                 # 默认，车从入口出生
ros2 launch training_control control.launch.py spawn:=pickup   # A3/A4 用，车停在物资块前
```

启动后 Gazebo 和 RViz 两个窗口会弹出来，启动日志里能看到三个控制器依次 `Configured and activated`。另开一个终端确认一下：
###(见截图3)

```bash 
ros2 control list_controllers     # joint_state_broadcaster / diff_drive_controller / arm_controller 都是 active
ros2 topic hz /joint_states       # 100 Hz 左右
```

### 3. A2：遥控底盘 （见视频1）

```bash
ros2 run teleop_twist_keyboard teleop_twist_keyboard --ros-args \
  -p use_sim_time:=true -p stamped:=true \
  --remap cmd_vel:=/diff_drive_controller/cmd_vel
```

鼠标点一下这个终端，`i` 前进、`,` 后退、`j`/`l` 左右转、`k` 停车，`q`/`z` 调速度。松手之后车会在半秒内自己停下来。

想看数据的话再开一个终端：

```bash
ros2 topic echo /joint_states                                   # 轮子转速
ros2 topic echo /diff_drive_controller/odom --field pose.pose   # 里程计
```

### 4. A3：机械臂轨迹 （见视频2）

先用 `spawn:=pickup` 启动，然后发送 P0 → P1 这段轨迹（初始姿态到物资块上方）：

```bash
ros2 action send_goal /arm_controller/follow_joint_trajectory \
  control_msgs/action/FollowJointTrajectory \
  "{trajectory: {joint_names: [arm_1_joint, arm_2_joint, arm_3_joint, arm_4_joint], \
   points: [{positions: [0.0, 0.0, 0.0, 0.0], time_from_start: {sec: 1}}, \
            {positions: [0.0, 0.813, -0.308, 1.066], time_from_start: {sec: 4}}]}}"
```

机械臂大约 3 秒平滑到位，终端打印 `Goal finished with status: SUCCEEDED`。

### 5. A4：吸取物资块 （见视频2）

接着上面的状态，先开一个终端监听密封反馈：

```bash
ros2 topic echo /suction/sealed
```

然后依次执行：

```bash
# 开吸盘，上面监听的终端会变成 data: true
ros2 service call /suction/set std_srvs/srv/SetBool "{data: true}"

# 抬升，物资块跟着离开地面
ros2 action send_goal /arm_controller/follow_joint_trajectory \
  control_msgs/action/FollowJointTrajectory \
  "{trajectory: {joint_names: [arm_1_joint, arm_2_joint, arm_3_joint, arm_4_joint], \
   points: [{positions: [0.0, 0.813, -0.308, 1.066], time_from_start: {sec: 1}}, \
            {positions: [0.0, 0.626, -0.714, 1.659], time_from_start: {sec: 4}}]}}"

# 放回接近位
ros2 action send_goal /arm_controller/follow_joint_trajectory \
  control_msgs/action/FollowJointTrajectory \
  "{trajectory: {joint_names: [arm_1_joint, arm_2_joint, arm_3_joint, arm_4_joint], \
   points: [{positions: [0.0, 0.626, -0.714, 1.659], time_from_start: {sec: 1}}, \
            {positions: [0.0, 0.813, -0.308, 1.066], time_from_start: {sec: 3}}]}}"

# 关吸盘，物资块落下
ros2 service call /suction/set std_srvs/srv/SetBool "{data: false}"

# 回初始姿态
ros2 action send_goal /arm_controller/follow_joint_trajectory \
  control_msgs/action/FollowJointTrajectory \
  "{trajectory: {joint_names: [arm_1_joint, arm_2_joint, arm_3_joint, arm_4_joint], \
   points: [{positions: [0.0, 0.813, -0.308, 1.066], time_from_start: {sec: 1}}, \
            {positions: [0.0, 0.0, 0.0, 0.0], time_from_start: {sec: 3.5}}]}}"
```

如果下次打开 Gazebo 看到的是旧场景，说明有进程没退干净，清一下再启动：

```bash
pkill -9 -f "ros2 launch"; pkill -9 -f "gz sim"; pkill -9 -f rviz2; pkill -9 -f robot_state_publisher
```

---

下面按题目说明每一步用了哪些文件、为什么这样做，以及出问题时怎么查。

## A1 工程搭建

### 用到的文件

| 文件 | 说明 |
| --- | --- |
| `training_control/urdf/training_robot_control.urdf.xacro` | 给官方模型加上 ros2_control 接口和 Gazebo 插件 |
| `training_control/config/controllers.yaml` | 三个控制器的类型和参数 |
| `training_control/launch/control.launch.py` | 一键启动入口 |
| `training_control/package.xml`、`CMakeLists.txt` | 依赖声明；把配置文件安装到 `share/` |
| `training_control/rviz/training_robot.rviz` | RViz 配置 |
| `training_description/urdf/platform.xacro`（官方） | 机器人模型，我只引用不改 |
| `training_bringup/launch/sim.launch.py`（官方） | 仿真启动，通过 `robot_xacro:=` 换成我的模型 |

### 思路

官方的 `platform.xacro` 只有模型，关节没有接 ros2_control，ROS 2 是控制不了它的。最直接的办法是往官方文件里加 `<ros2_control>` 标签，但这样官方包就被改了，以后官方更新还得手动合并。所以我写了一个扩展 Xacro，先 `include` 官方文件并调用它的 `training_platform` 宏，这样整台机器人原样生成出来，然后我再在同一个 `<robot>` 里追加自己的东西。启动时把 `robot_xacro` 参数指向我的文件，官方 `sim.launch.py` 本身支持这个参数。

整体结构：

```mermaid
flowchart LR
    KB["teleop_twist_keyboard"] -->|"/diff_drive_controller/cmd_vel"| DDC
    CLI["ros2 action send_goal"] -->|"/arm_controller/follow_joint_trajectory"| JTC
    subgraph CM["controller_manager（在 Gazebo 进程内，100 Hz）"]
        JSB["joint_state_broadcaster"]
        DDC["diff_drive_controller"]
        JTC["arm_controller<br/>(joint_trajectory_controller)"]
    end
    DDC -->|"轮关节 velocity 指令"| HW
    JTC -->|"臂关节 position 指令"| HW
    HW["gz_ros2_control 硬件接口<br/>GazeboSimSystem"] <-->|"读状态 / 写指令"| GZ["Gazebo 物理引擎"]
    JSB -->|"/joint_states"| OUT["RViz2 / 命令行"]
    DDC -->|"/diff_drive_controller/odom<br/>TF: odom → base_footprint"| OUT
```

### 扩展 Xacro

```xml
<xacro:include filename="$(find training_description)/urdf/platform.xacro"/>
<xacro:training_platform with_sensors="$(arg sensors)"/>

<ros2_control name="TrainingRobotSystem" type="system">
  <hardware>
    <plugin>gz_ros2_control/GazeboSimSystem</plugin>
  </hardware>
  <joint name="front_left_wheel_joint">
    <command_interface name="velocity"/>   <!-- 轮子给速度 -->
    <state_interface name="position"/>
    <state_interface name="velocity"/>
  </joint>
  <!-- 其余三个轮关节相同 -->
  <joint name="arm_1_joint">
    <command_interface name="position"/>   <!-- 机械臂给位置 -->
    <state_interface name="position"/>
    <state_interface name="velocity"/>
  </joint>
  <!-- 其余三个臂关节相同 -->
</ros2_control>

<gazebo>
  <plugin filename="gz_ros2_control-system" name="gz_ros2_control::GazeboSimROS2ControlPlugin">
    <parameters>$(find training_control)/config/controllers.yaml</parameters>
  </plugin>
</gazebo>
```

轮子和机械臂用不同的指令接口是有意为之：轮子需要一直转，给目标速度最自然；机械臂要到某个角度，直接给目标角度，Gazebo 的关节伺服会自己跟过去。

这里有两个插件容易混。`<gazebo>` 标签里的 `GazeboSimROS2ControlPlugin` 是系统插件，负责在 Gazebo 里创建 `controller_manager` 并告诉它去读哪个 yaml；`<hardware>` 里的 `GazeboSimSystem` 是硬件插件，负责真正读写关节。

### 控制器配置

```yaml
controller_manager:
  ros__parameters:
    update_rate: 100
    use_sim_time: true
    joint_state_broadcaster:
      type: joint_state_broadcaster/JointStateBroadcaster
    diff_drive_controller:
      type: diff_drive_controller/DiffDriveController
    arm_controller:
      type: joint_trajectory_controller/JointTrajectoryController

diff_drive_controller:
  ros__parameters:
    left_wheel_names: ["front_left_wheel_joint", "rear_left_wheel_joint"]
    right_wheel_names: ["front_right_wheel_joint", "rear_right_wheel_joint"]
    wheel_separation: 0.30
    wheel_radius: 0.07
    publish_rate: 50.0
    cmd_vel_timeout: 0.5
    use_stamped_vel: true
    enable_odom_tf: true
    odom_frame_id: odom
    base_frame_id: base_footprint

arm_controller:
  ros__parameters:
    use_sim_time: true
    joints: [arm_1_joint, arm_2_joint, arm_3_joint, arm_4_joint]
    command_interfaces: [position]
    state_interfaces: [position, velocity]
    allow_partial_joints_goal: false
```

轮距 0.30 和轮半径 0.07 不是随手填的，是从 `platform.xacro` 里读出来的（`wheel_y = 0.15` 左右各一个，`wheel_radius = 0.07`）。`cmd_vel_timeout` 对应 A2 要求的自动停车，`enable_odom_tf` 对应里程计 TF。

### 启动文件

`control.launch.py` 做三件事：引入官方 `sim.launch.py` 并传入模型路径、`sensors`、`spawn`；启动三个 `spawner` 让 `controller_manager` 加载并激活控制器；启动 RViz。

```python
sim = IncludeLaunchDescription(
    PythonLaunchDescriptionSource(str(bringup_share / 'launch' / 'sim.launch.py')),
    launch_arguments={
        'robot_xacro': robot_xacro,
        'sensors': LaunchConfiguration('sensors'),
        'spawn': LaunchConfiguration('spawn'),
    }.items(),
)

spawners = [
    Node(package='controller_manager', executable='spawner',
         arguments=['joint_state_broadcaster', '--controller-manager', '/controller_manager']),
    Node(package='controller_manager', executable='spawner',
         arguments=['diff_drive_controller', '--controller_manager', '/controller_manager']),
    Node(package='controller_manager', executable='spawner',
         arguments=['arm_controller', '--controller-manager', '/controller_manager']),
]

return LaunchDescription([
    DeclareLaunchArgument('sensors', default_value='false'),
    DeclareLaunchArgument('spawn', default_value='start', choices=['start', 'pickup']),
    sim, *spawners, rviz,
])
```

`spawner` 会自己等 `/controller_manager` 的服务可用再发请求，所以不需要人为加延时。`spawn` 的默认值一开始写成了空字符串，结果传给官方启动文件时报 `provided value "" is not valid`，因为官方那边限定了只能是 `start` 或 `pickup`。改成默认 `start` 就好了。

### 一个容易踩的坑

`$(find training_control)` 解析到的是 `install/` 目录，不是 `src/`。所以改完 yaml 或 Xacro 必须 `colcon build --symlink-install --packages-select training_control`，再重启仿真。改了没反应的时候，先用 `ros2 param get /diff_drive_controller cmd_vel_timeout` 看控制器实际读到的值，大概率还是旧的。

`package.xml` 里的依赖全是 `exec_depend`，`CMakeLists.txt` 只有一行 `install(DIRECTORY ...)`，因为这个包不编译任何 C++ 代码，只是把配置文件装进去。

## A2 底盘控制

### 用到的文件

| 文件 | 说明 |
| --- | --- |
| `training_control/config/controllers.yaml` | `diff_drive_controller` 段：轮关节名、轮距轮半径、超时停车、里程计 TF |
| `training_control/urdf/training_robot_control.urdf.xacro` | 四个轮关节的 `velocity` 指令接口 |
| `teleop_twist_keyboard`（ROS 2 官方包） | 键盘遥控，运行时通过参数配置 |

### 操作和检查

命令见上面“快速开始”第 3 步。遥控时可以同时看数据：

- `ros2 topic echo /joint_states`：静止时四个轮子的 `velocity` 是 0；按住 `i` 时四个轮子都在 7.1 rad/s 左右（0.5 m/s 除以 0.07 m 的轮半径）；按住 `l` 时右边两个轮子明显比左边快，这就是差速转向。
- `ros2 topic echo /diff_drive_controller/odom --field pose.pose`：前进约 2 秒，`x` 增加约 1 m，`y` 基本不动。
- `ros2 run tf2_ros tf2_echo odom base_footprint`：输出的数值应该和 `odom` 里的 `position` 一致。
- 自动停车：按住 `i` 之后松手，半秒左右车停住，轮速归零。车行进中直接 Ctrl+C 关掉键盘节点，效果一样。

### 原理

按键之后，`teleop_twist_keyboard` 往 `/diff_drive_controller/cmd_vel` 发一条 `TwistStamped`，里面是车体的线速度和角速度。`diff_drive_controller` 收到后按差速运动学把它拆成左右轮转速（`r` 是轮半径，`b` 是轮距）：

```text
ω_left  = (v − ω · b / 2) / r
ω_right = (v + ω · b / 2) / r
```

然后写进四个轮关节的 `velocity` 指令接口，Gazebo 让轮子转起来。直行时两边一样快，转向时两边有速度差。

键盘节点只在按键的瞬间发一条消息，不会一直发。`cmd_vel_timeout: 0.5` 的意思是控制器超过 0.5 秒没收到新指令，就把输出速度清零，所以松手就停。

里程计走的是另一条路：控制器读的是轮子的**反馈**转速，而不是它自己发出去的指令。用上面的公式反过来算出 `v` 和 `ω`，再按时间积分得到 `x`、`y`、`yaw`，发到 `/diff_drive_controller/odom`，同时发 TF `odom → base_footprint`。轮子打滑或者轮径有误差时积分会累积，这是轮式里程计的固有特点。

还有一个坑值得记一下：teleop 默认发的是 `Twist`，而控制器这边 `use_stamped_vel: true` 等的是 `TwistStamped`。类型对不上的时候 ROS 2 不报任何错，就是连不上，表现为“按什么车都不动”。所以启动 teleop 一定要带 `-p stamped:=true`。排查这类问题用 `ros2 topic info -v /diff_drive_controller/cmd_vel`，能看到发布者和订阅者各自的类型。

## A3 机械臂控制

### 用到的文件

| 文件 | 说明 |
| --- | --- |
| `training_control/scripts/a3_arm_ik.py` | 离线算出三个姿态的关节角并检查限位 |
| `training_control/config/controllers.yaml` | `arm_controller` 段：四个关节名，`position` 指令接口 |
| `training_description/urdf/platform.xacro`（官方） | 机械臂的几何尺寸和关节限位 |
| `training_bringup/launch/sim.launch.py`、`training_sim/config/field.yaml`（官方） | `spawn:=pickup` 时车的位置 |

### 预设关节角

机械臂四个关节，`arm_1` 绕 Z 轴转，这个任务里一直保持 0，让臂朝车头方向；`arm_2/3/4` 绕 Y 轴转，在竖直平面里运动。题目允许用预设关节角，而 `spawn:=pickup` 的抓取位置是固定的，所以我直接离线算。

抓取要求吸盘口 `suction_tip` 朝下，这个姿态条件等价于 `θ2 + θ3 + θ4 = 90°`。加上这个约束之后，吸盘口在腕轴正下方 0.12 m，问题就变成了：找一组 `θ2`、`θ3` 让腕轴落到目标位置，然后 `θ4 = 90° − θ2 − θ3`。`a3_arm_ik.py` 先在限位范围内粗网格搜索，再做局部精修。

| 路点 | 含义 | suction_tip 目标 (x, z) | arm_1 | arm_2 | arm_3 | arm_4 |
| --- | --- | --- | --- | --- | --- | --- |
| P0 | 初始姿态 | 约 (0.495, 0.448) | 0.000 | 0.000 | 0.000 | 0.000 |
| P1 | 接近（块顶上方 10 mm） | (0.445, 0.210) | 0.000 | +0.813 | −0.308 | +1.066 |
| P2 | 抬升（上提 9 cm） | (0.445, 0.300) | 0.000 | +0.626 | −0.714 | +1.659 |

单位是 rad。物资块边长 0.20 m，顶面离地约 0.20 m，P1 留了 10 mm 间隙。每个角度都对照了 `platform.xacro` 的限位：

| 关节 | 限位 (rad) | 用到的最大值 |
| --- | --- | --- |
| arm_1_joint | −3.14 ~ 3.14 | 0.000 |
| arm_2_joint | −1.5 ~ 1.5 | +0.813 |
| arm_3_joint | −1.5 ~ 1.4 | −0.714 |
| arm_4_joint | −1.7 ~ 1.97 | +1.659 |

想复现可以直接跑脚本，它会打印角度、限位检查和正运动学验证的误差：

```bash
python3 ~/training_ws/src/training_control/scripts/a3_arm_ik.py
```

### 操作

命令见“快速开始”第 4 步。发送前先用 `ros2 topic echo /joint_states --once` 看一眼当前角度，轨迹的第一个路点要填这个值，因为 `joint_trajectory_controller` 会检查首点和当前状态是否一致，差太多直接拒绝目标，返回 `REJECTED`。刚启动时臂是全 0，所以第一个路点就是 `[0, 0, 0, 0]`。

发送后另开终端 `ros2 topic echo /joint_states`，能看到四个臂关节的 `position` 在 3 秒内平滑变成目标值，过程中 `velocity` 不为 0，到位后归零。

### 原理

`joint_trajectory_controller` 收到一条轨迹后，在两个路点之间按时间插值，每个控制周期算出“这一刻各关节应该在哪”，写进 `position` 指令接口。`time_from_start` 是从轨迹开始算起的到达时刻，第一段轨迹里第一个点是第 1 秒、第二个点是第 4 秒，中间 3 秒就是运动时间。

## A4 吸取物资块

### 用到的文件

| 文件 | 说明 |
| --- | --- |
| `training_sim/src/suction_system.cpp`（官方） | 吸盘仿真插件，提供服务 `/suction/set` 和话题 `/suction/sealed` |
| `training_sim/config/field.yaml`、`training_bringup/launch/sim.launch.py`（官方） | 物资块位置和 `spawn:=pickup` 的落点 |
| `training_control` 的配置和启动文件 | 启动 `arm_controller`，执行下探和抬升轨迹 |

### 操作

命令见“快速开始”第 5 步，顺序是：`spawn:=pickup` 启动 → 轨迹到 P1 → 监听 `/suction/sealed` → 开吸盘 → 看到监听变成 `data: true` → 轨迹到 P2 抬升 → 物资块跟着离地 → 放回 P1 → 关吸盘 → 物资块落下 → 回初始姿态。

验收看三点：开吸盘后 `sealed` 是 `true`；抬升过程中物资块随末端离开地面，`sealed` 一直是 `true`；关吸盘后物资块落回地面，`sealed` 变回 `false`。

### 原理

`/suction/set` 的返回值 `success: true` 只说明请求收到了，不代表吸住了。真正吸没吸住要看 `/suction/sealed`，它是吸盘插件根据物理状态发布的。

插件判断能不能密封的条件在 `suction_system.cpp` 的 `can_seal` 里：吸盘口朝下（法向和块顶法向的点积小于 −0.98）、吸盘口到块顶的间隙在 1 到 13 mm 之间、吸盘口离块中心每轴不超过 0.071 m。三个条件都满足时，它在物理引擎里把吸盘和物资块连起来，并把 `sealed` 置为 `true`。

所以流程必须是先下探、再开吸盘、等 `sealed` 变成 `true` 之后才抬升。如果没密封就抬，物资块会留在原地。P1 的 10 mm 间隙就是为了让这个条件稳定满足。

如果监听终端开得比状态发布晚，加 `--qos-durability transient_local` 可以拿到最近一次状态。

## 出问题时怎么查

| 现象 | 先查什么 | 大概率原因和处理 |
| --- | --- | --- |
| 车不动，终端没报错 | `ros2 topic info -v /diff_drive_controller/cmd_vel` | 发布者是 `Twist`、订阅者是 `TwistStamped`，teleop 加 `-p stamped:=true` |
| 控制器不是 `active` | `ros2 control list_hardware_interfaces`，再看启动日志里 `spawner` 的输出 | 模型没换成扩展版、yaml 关节名写错、或者改完没重新构建 |
| 改了 yaml 没效果 | `ros2 param get /diff_drive_controller cmd_vel_timeout` | 读的是 `install/` 里的旧文件，重新构建并重启 |
| 轨迹被拒绝 | `ros2 topic echo /joint_states --once` | 首个路点不是当前角度，或者目标角超限 |
| 开了吸盘但 `sealed` 是 `false` | 看 Gazebo 里吸盘口和块顶的距离 | 间隙太大或没对准，重新下探 |
| RViz 里模型不动，Gazebo 里在动 | `ros2 run tf2_ros tf2_echo odom base_footprint` | TF 没发布，或者 RViz 的 Fixed Frame 不是 `odom` |
| `/joint_states` 没数据 | `ros2 control list_controllers` | `joint_state_broadcaster` 没激活 |
| 打开 Gazebo 是旧场景 | `ps aux \| grep gz` | 上次的进程没退，全部杀掉重启 |
| 机器人突然消失 | — | 仿真运行时点了 Gazebo 的 Reset，控制插件不会重建，只能整套重启 |

## 演示前的检查

```bash
ros2 pkg prefix training_control                                   # 能找到包
ros2 control list_controllers                                      # 三个都是 active
ros2 topic hz /joint_states                                        # 约 100 Hz
diff ~/training_ws/src/training_control/config/controllers.yaml \
     ~/training_ws/install/training_control/share/training_control/config/controllers.yaml   # 没有输出说明配置是最新的
```

另外看一眼 Gazebo 左下角的实时因子，接近 1 才说明机器跑得动。

## A5 答辩相关

架构图见 A1 的“思路”一节。被问到某个设计在哪里时：

| 问题 | 看哪个文件 |
| --- | --- |
| 关节名、限位 | `training_description/urdf/platform.xacro` |
| 哪些关节能控制、用什么接口 | `training_control/urdf/training_robot_control.urdf.xacro` |
| 控制器类型和参数 | `training_control/config/controllers.yaml` |
| 启动了什么、顺序如何 | `training_control/launch/control.launch.py` |
| `spawn:=pickup` 的位置怎么来的 | `training_bringup/launch/sim.launch.py`、`training_sim/config/field.yaml` |
| 吸盘怎么判断密封 | `training_sim/src/suction_system.cpp` |
| 机械臂角度怎么算的 | `training_control/scripts/a3_arm_ik.py` |

## 用到的第三方资源

| 资源 | 用途 | 许可 |
| --- | --- | --- |
| [ros2_controllers](https://github.com/ros-controls/ros2_controllers) | `diff_drive_controller`、`joint_trajectory_controller`、`joint_state_broadcaster` | Apache-2.0 |
| [gz_ros2_control](https://github.com/ros-controls/gz_ros2_control) | Gazebo 硬件接口 | Apache-2.0 |
| [teleop_twist_keyboard](https://github.com/ros-teleop/teleop_twist_keyboard) | 键盘遥控 | BSD |
| ROS 2 Jazzy、Gazebo Harmonic | 运行环境、RViz2、命令行工具 | Apache-2.0 |

参考文档：[ROS 2 Jazzy 教程](https://docs.ros.org/en/jazzy/Tutorials.html)、[ros2_control 文档](https://control.ros.org/jazzy/index.html)。

开发过程中我用 AI 工具辅助查接口、排报错和整理这份文档。`controllers.yaml`、扩展 Xacro、`control.launch.py` 和逆解脚本里的每一项配置都是我自己核对过并且在仿真里跑通的，答辩时可以逐行解释。

> 其中部分解释性内容和代码由AI生成




# 移动机器人考核仿真（此处为原文）

本工作区提供 Gazebo 场地、四轮差速机器人模型、四自由度机械臂和吸盘仿真。公共题从这里接入 ros2_control。

## 构建与启动

使用 Ubuntu 24.04。先安装 ROS 2 Jazzy、rosdep 和 colcon。首次使用 rosdep 时先运行 `sudo rosdep init`。在新终端进入 `training_ws`，执行以下命令安装 Gazebo Harmonic 依赖并启动仿真。

```bash
unset AMENT_PREFIX_PATH COLCON_PREFIX_PATH CMAKE_PREFIX_PATH
unset ROS_PACKAGE_PATH PYTHONPATH LD_LIBRARY_PATH

source /opt/ros/jazzy/setup.bash &&
rosdep update &&
rosdep install --from-paths src --ignore-src --rosdistro jazzy -y &&
source /opt/ros/jazzy/setup.bash &&
colcon build --symlink-install &&
source install/local_setup.bash &&
ros2 launch training_bringup sim.launch.py
```

安装后第二次加载 Jazzy 会将新装的 Gazebo 库加入搜索路径。若此前构建失败，可将构建命令改为 `colcon build --symlink-install --cmake-clean-cache`，让 CMake 重新查找依赖。

启动后，`training_robot` 出现在入口区，场地内有八个带标签的物资块、四色放置区和两根低挡杆。底盘和机械臂在接入控制前是被动关节。用 `gui:=false` 仅启动服务端。ROS 节点可设 `use_sim_time:=true` 跟随 `/clock`。

## 模型与控制接入

- `training_description` 的 `urdf/platform.xacro` 定义 `training_platform` 宏。可在自己的 Xacro 中引用它并添加控制接口，启动时用 `robot_xacro:=/绝对路径/你的模型.urdf.xacro` 传入。
- 四个轮关节为 `front_left_wheel_joint`、`rear_left_wheel_joint`、`front_right_wheel_joint`、`rear_right_wheel_joint`。四个臂关节为 `arm_1_joint` 至 `arm_4_joint`。轮半径、左右轮距和关节限位可从模型读取。底盘参考系为 `base_footprint`，吸盘口中心为 `suction_tip`。
- 公共题使用 ROS 2 官方 `teleop_twist_keyboard`，可安装 `ros-jazzy-teleop-twist-keyboard`。按你的控制器接口设置速度话题与消息类型。使用带时间戳的消息时，键盘节点也应使用仿真时间。

## 固定抓取工位

启动时添加 `spawn:=pickup`，机器人会在近排物资前启动，车头朝世界坐标系 +X，目标块中心在车头方向约 0.445 米处（以 `base_footprint` 为参考）。物资块边长为 0.20 米，静置后顶面离地约 0.20 米。计算抓取姿态时，令 `suction_tip` 的 +X 轴朝下，吸盘口对准物资块顶面内部，并保留约 1–13 毫米间隙。

| 接口 | 用途 |
| --- | --- |
| `/suction/set`，`std_srvs/srv/SetBool` | `true` 开启吸盘，`false` 关闭并释放物资。服务返回值表示开关请求已收到。 |
| `/suction/sealed`，`std_msgs/msg/Bool` | 仿真中的吸附状态。后启动的订阅端可使用 `transient_local` 获取最近一次状态。 |

吸附成功后，物资块应随吸盘一起抬起。重新启动仿真即可恢复固定工位。

## 视觉与导航

场地中有食品、工具、仪器和药品四类物资，每类两块。默认 `seed:=7` 固定远排标签顺序，`bar_gap:=1.0` 将挡杆间通道设为 1 米。完成默认场地的验收后，可更换种子或将通道宽度设在 0.85–1.05 米内，测试场景变化。

启动日志会打印场地文件所在目录，也可用 `run_directory:=/绝对路径/输出目录` 指定。该目录包含 `training_room.sdf` 和两份可加载的栅格地图。地图 `field.yaml` 包含围墙和挡杆，`localization.yaml` 包含围墙。导航题可从源码中的 `src/training_sim/config/field.yaml` 读取前排物资的位置、类别顺序和对应放置区。

用 `sensors:=true` 开启 RGB-D 相机和三维雷达。RGB、深度和相机内参分别发布在 `/training/camera/image`、`/training/camera/depth_image`、`/training/camera/camera_info`，点云发布在 `/training/lidar/points`。使用自定义机器人 Xacro 时，可将启动参数 `sensors` 转交给模型宏的 `with_sensors` 参数。

模型来源和许可见同目录的 `NOTICE` 与 `LICENSE`。


