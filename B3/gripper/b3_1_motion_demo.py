#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""b3_1_motion_demo —— B3.1：用 ROS 2 指令控制 Go2 站立 / 前进 / 转向 / 停止，并打印机身与关节状态

运行（先起仿真 ros2 launch unitree_go2_sim unitree_go2_launch.py）：
    python3 b3_1_motion_demo.py                                   # 启动后自动跑一遍
    ros2 topic pub -1 /b3_1/run std_msgs/msg/Empty "{}"           # 再跑一遍
可调参数：
    python3 b3_1_motion_demo.py --ros-args -p lin_speed:=0.3 -p ang_speed:=0.5 -p t_forward:=4.0

原理：向 /cmd_vel 发 geometry_msgs/Twist（linear.x 前进速度，angular.z 转向速度），
      CHAMP 步态控制器据此规划落足点并驱动 12 个关节；发零速即停止，四足保持站立。
      状态从 /odom（机身高度、姿态角、位移）、/joint_states（12 关节角）读取。
"""

import math
import time

import rclpy
from rclpy.node import Node
from rclpy.parameter import Parameter
from geometry_msgs.msg import Twist
from sensor_msgs.msg import JointState, Imu
from nav_msgs.msg import Odometry
from std_msgs.msg import Empty


def yaw_of(q) -> float:
    return math.atan2(2.0 * (q.w * q.z + q.x * q.y), 1.0 - 2.0 * (q.y * q.y + q.z * q.z))


def roll_pitch(q):
    sinr = max(-1.0, min(1.0, 2.0 * (q.w * q.x + q.y * q.z)))
    roll = math.asin(sinr)
    pitch = math.atan2(2.0 * (q.w * q.y - q.z * q.x), 1.0 - 2.0 * (q.x * q.x + q.y * q.y))
    return roll, pitch


class B31Demo(Node):

    def __init__(self, **kwargs) -> None:
        super().__init__("b3_1_motion_demo", **kwargs)
        p = self.declare_parameter
        self.lin = p("lin_speed", 0.30).value      # m/s  （teleop 默认 0.5 偏快，四足建议 0.2~0.3）
        self.ang = p("ang_speed", 0.50).value      # rad/s
        self.t_fwd = p("t_forward", 4.0).value      # s    → 约 1.2 m
        self.t_turn = p("t_turn", 3.0).value        # s    → 约 86°
        self.t_stop = p("t_stop", 3.0).value        # s
        self.cmd_topic = p("cmd_topic", "/cmd_vel").value
        self.auto_run = p("auto_run", True).value
        # use_sim_time 由 Node 自动声明，默认值在 main() 里覆盖为 True：跟随 /clock，电脑卡顿时阶段时长仍按仿真时间算
        self.use_sim = self.get_parameter("use_sim_time").value

        self.js = None          # 最新 JointState
        self.odom = None        # 最新 Odometry
        self.imu = None         # 最新 Imu
        self.create_subscription(JointState, "/joint_states", self.cb_js, 10)
        self.create_subscription(Odometry, "/odom", self.cb_odom, 10)
        self.create_subscription(Imu, "/imu/data", self.cb_imu, 10)
        self.pub = self.create_publisher(Twist, self.cmd_topic, 10)
        self.create_subscription(Empty, "/b3_1/run", lambda _m: self.start(), 10)

        # 阶段状态机（非阻塞，20Hz 定时器推进，订阅回调照常更新状态）
        self.busy = False
        self.phases = []        # [(名字, vx, wz, 时长)]
        self.phase_idx = 0
        self.phase_t0 = 0.0
        self.phase_snap = None
        self.max_tilt = 0.0
        self.base = None        # 站立基线
        self.create_timer(0.05, self.tick)

        self.get_logger().info(
            f"B3.1 演示节点就绪：cmd_vel→{self.cmd_topic}，"
            f"前进 {self.lin} m/s×{self.t_fwd}s，转向 {self.ang} rad/s×{self.t_turn}s"
        )
        if self.auto_run:
            # 不用定时器做启动等待：仿真时钟会从 0 跳到当前仿真时间，定时等待会瞬间到期。
            # 改为：收到 /odom 和 /joint_states 且稳定 2 秒（墙钟）后自动开始；20 秒没数据则给排查提示。
            self._ready_t = None
            self._launched_t = time.time()
            self._hinted = False
            self._started = False

    def auto_start_check(self) -> None:
        if self._started:
            return
        now = time.time()
        if self.odom is not None and self.js is not None:
            if self._ready_t is None:
                self._ready_t = now
                print(f"已收到状态数据（/odom、/joint_states），稳定 2 秒后开始演示……")
            elif now - self._ready_t >= 2.0:
                self._started = True
                self.start()
            return
        if not self._hinted and now - self._launched_t > 20.0:
            self._hinted = True
            print("20 秒仍未收到 /odom 或 /joint_states，排查：\n"
                  "  1) 这个终端有没有 source ~/go2_ws/install/setup.bash\n"
                  "  2) ros2 topic list | grep -E 'odom|joint_states'   有没有这两个话题\n"
                  "  3) ros2 topic hz /joint_states                     有没有数据在发\n"
                  "  4) Gazebo 里狗是不是趴着、左下角暂停键有没有被按")

    # ---- 状态回调 ----
    def cb_js(self, msg: JointState) -> None:
        self.js = msg

    def cb_odom(self, msg: Odometry) -> None:
        self.odom = msg
        roll, pitch = roll_pitch(msg.pose.pose.orientation)
        self.max_tilt = max(self.max_tilt, abs(roll), abs(pitch))

    def cb_imu(self, msg: Imu) -> None:
        self.imu = msg

    # ---- 状态快照与打印 ----
    def snap(self) -> dict:
        o = self.odom
        roll, pitch = roll_pitch(o.pose.pose.orientation)
        p = o.pose.pose.position
        return dict(x=p.x, y=p.y, z=p.z, roll=roll, pitch=pitch, yaw=yaw_of(o.pose.pose.orientation))

    @staticmethod
    def fmt(s: dict) -> str:
        return (f"x={s['x']:+.2f} y={s['y']:+.2f} 高度z={s['z']:.3f}  "
                f"roll={math.degrees(s['roll']):+5.1f}° pitch={math.degrees(s['pitch']):+5.1f}° "
                f"yaw={math.degrees(s['yaw']):+6.1f}°")

    def print_joints(self) -> None:
        if self.js is None:
            print("  [关节] 暂无 /joint_states 数据")
            return
        items = [f"{n}={math.degrees(v):+5.1f}" for n, v in zip(self.js.name, self.js.position)]
        for i in range(0, len(items), 4):
            print("  [关节°] " + "  ".join(items[i:i + 4]))

    # ---- 演示流程 ----
    def start(self) -> None:
        if self.busy:
            self.get_logger().warn("演示进行中，忽略本次触发")
            return
        if self.odom is None or self.js is None:
            self.get_logger().error("还没收到 /odom 或 /joint_states，确认仿真已启动且桥接正常")
            return
        self.phases = [
            ("站立(基线)",    0.0,      0.0,      1.0),
            ("前进",          self.lin, 0.0,      self.t_fwd),
            ("停止(稳住)",    0.0,      0.0,      1.5),
            ("转向",          0.0,      self.ang, self.t_turn),
            ("停止(稳住)",    0.0,      0.0,      1.5),
            ("停止(保持站立)", 0.0,     0.0,      self.t_stop),
        ]
        self.busy = True
        self.phase_idx = 0
        self.max_tilt = 0.0
        self.base = None
        self.phase_t0 = self.now()
        self.phase_snap = self.snap()
        print("\n========== B3.1 演示开始：站立 → 前进 → 转向 → 停止 ==========")

    def now(self) -> float:
        return self.get_clock().now().nanoseconds / 1e9   # 仿真时钟（use_sim_time=True 时跟随 /clock）

    def tick(self) -> None:
        if self.auto_run:
            self.auto_start_check()
        if not self.busy:
            return
        name, vx, wz, dur = self.phases[self.phase_idx]
        t = Twist()
        t.linear.x = vx
        t.angular.z = wz
        self.pub.publish(t)
        if self.now() - self.phase_t0 < dur:
            return
        # ---- 阶段结束：汇报 ----
        cur = self.snap()
        moved = math.hypot(cur["x"] - self.phase_snap["x"], cur["y"] - self.phase_snap["y"])
        dyaw = math.degrees(cur["yaw"] - self.phase_snap["yaw"])
        print(f"[{name}] {dur:.1f}s  位移 {moved:.2f} m  转向 {dyaw:+.1f}°  "
              f"阶段最大倾角 {math.degrees(self.max_tilt):.1f}°")
        print("  [机身] " + self.fmt(cur))
        if name == "站立(基线)":
            self.base = cur
            self.print_joints()
        # ---- 切换到下一阶段 ----
        self.phase_idx += 1
        self.max_tilt = 0.0
        self.phase_snap = cur
        self.phase_t0 = self.now()
        if self.phase_idx >= len(self.phases):
            self.busy = False
            self.pub.publish(Twist())
            self.finish(cur)

    def finish(self, cur: dict) -> None:
        print("---------- 停止后与站立基线对比（证明回到站立）----------")
        if self.base is not None:
            print(f"  高度变化   {cur['z'] - self.base['z']:+.3f} m  （基线 {self.base['z']:.3f}）")
            print(f"  姿态       roll {math.degrees(cur['roll']):+.1f}°  pitch {math.degrees(cur['pitch']):+.1f}°"
                  f"  （基线 {math.degrees(self.base['roll']):+.1f}° / {math.degrees(self.base['pitch']):+.1f}°）")
            print(f"  总位移     {math.hypot(cur['x'] - self.base['x'], cur['y'] - self.base['y']):.2f} m"
                  f"   总转向 {math.degrees(cur['yaw'] - self.base['yaw']):+.1f}°")
        self.print_joints()
        if self.imu is not None:
            a = self.imu.linear_acceleration
            print(f"  IMU       |a| = {math.sqrt(a.x*a.x + a.y*a.y + a.z*a.z):.2f} m/s²（≈9.81 表示静止站立）")
        print('========== 演示结束。再跑一次：ros2 topic pub -1 /b3_1/run std_msgs/msg/Empty "{}" ==========\n')


def main() -> None:
    rclpy.init()
    # 默认跟随仿真时钟；-p use_sim_time:=false 可切回墙上时钟
    node = B31Demo(parameter_overrides=[Parameter("use_sim_time", value=True)])
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    try:
        node.destroy_node()
        rclpy.shutdown()
    except Exception:
        pass


if __name__ == "__main__":
    main()
