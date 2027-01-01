#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""arm_action_node —— 双状态预设动作节点（B3.2 夹取/放下）

两种状态，命令行一键切换：
  夹取: ros2 topic pub -1 /gripper/pickup  std_msgs/msg/Empty "{}"
  放下: ros2 topic pub -1 /gripper/release std_msgs/msg/Empty "{}"

内部动作序列（预设，时序可调）：
  夹取: 臂下压(DOWN) → attach 吸住 → 臂回正(HOME，竖直向上平衡位)
  放下: 臂下压(DOWN) → detach 松开 → 臂回正(HOME)

依赖：ROS 2 (rclpy) + 命令行 gz topic（无 gz python 绑定依赖）
用法：python3 arm_action_node.py   （仿真和 CHAMP 起来之后再运行）
"""

import math
import subprocess
import time

import rclpy
from rclpy.node import Node
from std_msgs.msg import Empty

# ============ 可调参数（联调时改这里） ============
CMD_POS = "/gripper/cmd_pos"      # gz JointPositionController 命令话题
ATTACH = "/gripper/attach"        # 吸附话题（gripper_mount.sdf 里已指定）
DETACH = "/gripper/detach"        # 释放话题

DOWN_DEG = 70.0     # 下压角：臂从水平向前下方压的角度。吸盘垫面贴箱顶即可，
                    # 空隙>2cm就加大，穿模就减小（步进2°调）
HOME_DEG = -90.0    # 回正角：臂竖直向上，箱子坐在吸盘上，质心落在狗背上（平衡位）

T_MOVE = 2.0        # 每次臂动作后的等待时间(s)，等关节到位
T_GRIP = 0.5        # attach/detach 后的稳定等待(s)
# =================================================


def gz_pub(topic: str, msg_type: str, payload: str) -> None:
    """通过 gz 命令行向 gz transport 话题发布一条消息；失败时把 gz 的报错打出来"""
    r = subprocess.run(
        ["gz", "topic", "-t", topic, "-m", msg_type, "-p", payload],
        check=False, capture_output=True, text=True,
    )
    if r.returncode != 0 or r.stderr.strip():
        print(f"[gz_pub] {topic} ({msg_type}) 返回码={r.returncode}\n"
              f"{r.stderr.strip() or r.stdout.strip()}")


class ArmActionNode(Node):

    def __init__(self) -> None:
        super().__init__("arm_action_node")
        self.busy = False
        self.create_subscription(Empty, "/gripper/pickup", self.on_pickup, 10)
        self.create_subscription(Empty, "/gripper/release", self.on_release, 10)
        # 上电序列：先解除 DetachableJoint 的默认初始焊接（否则一启动箱子就吸在吸盘上）
        time.sleep(2.0)
        gz_pub(DETACH, "gz.msgs.Empty", "")
        self.get_logger().info("已解除初始吸附（ DetachableJoint 默认上电即焊上）")
        time.sleep(0.5)
        # 回正一次：防止 initial_position 未生效时臂前平伸挡路
        self.move(HOME_DEG)
        self.get_logger().info("上电回正完成，等待指令")

    # ---- 基础动作 ----
    def move(self, deg: float) -> None:
        gz_pub(CMD_POS, "gz.msgs.Double", f"data: {math.radians(deg):.4f}")
        time.sleep(T_MOVE)

    def grip(self) -> None:
        gz_pub(ATTACH, "gz.msgs.Empty", "")
        time.sleep(T_GRIP)

    def release(self) -> None:
        gz_pub(DETACH, "gz.msgs.Empty", "")
        time.sleep(T_GRIP)

    # ---- 状态一：夹取 ----
    def on_pickup(self, _msg: Empty) -> None:
        if self.busy:
            self.get_logger().warn("上一个动作还没跑完，忽略本次触发")
            return
        self.busy = True
        self.get_logger().info("【夹取】下压 → 吸住 → 回正")
        self.move(DOWN_DEG)
        self.grip()
        self.move(HOME_DEG)
        self.get_logger().info("【夹取】完成，箱子已上背，可以开车了")
        self.busy = False

    # ---- 状态二：放下 ----
    def on_release(self, _msg: Empty) -> None:
        if self.busy:
            self.get_logger().warn("上一个动作还没跑完，忽略本次触发")
            return
        self.busy = True
        self.get_logger().info("【放下】下压 → 松开 → 回正")
        self.move(DOWN_DEG)
        self.release()
        self.move(HOME_DEG)
        self.get_logger().info("【放下】完成，箱子已入区，臂已回正")
        self.busy = False


def main() -> None:
    rclpy.init()
    node = ArmActionNode()
    node.get_logger().info(
        "夹具节点就绪。触发命令：\n"
        '  夹取: ros2 topic pub -1 /gripper/pickup  std_msgs/msg/Empty "{}"\n'
        '  放下: ros2 topic pub -1 /gripper/release std_msgs/msg/Empty "{}"'
    )
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    except Exception as e:  # Ctrl+C 时 rclpy 内部先关了 context，再 spin 会抛错，属正常退出
        print(f"\n节点退出：{e}")
    try:
        node.destroy_node()
        rclpy.shutdown()
    except Exception:
        pass


if __name__ == "__main__":
    main()
