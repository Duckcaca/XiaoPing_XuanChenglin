#!/usr/bin/env bash
# B3 一键启动：先杀干净残留，再按模型启动 Gazebo 仿真
#   bash ~/gripper/b3_启动.sh 1   → B3.1 纯狗模型
#   bash ~/gripper/b3_启动.sh 2   → B3.2 狗带机械臂模型
# 合格标准（约 40 秒后）：狗四腿站直；本终端出现 joint_group_effort_controller ... active，且没有 "already loaded"

MODEL="${1:-1}"
# 定位工作区：脚本在 ~/gripper 时用 ~/go2_ws；放在仓库 B3/gripper 时用 ../go2_ws
HERE="$(cd "$(dirname "$(readlink -f "$0")")" && pwd)"
if [ -f "$HERE/../go2_ws/install/setup.bash" ]; then source "$HERE/../go2_ws/install/setup.bash"; else source ~/go2_ws/install/setup.bash; fi

pkill -f "ros2 launch" 2>/dev/null; pkill -f "gz sim" 2>/dev/null; sleep 2
if pgrep -f "gz sim" >/dev/null; then pkill -9 -f "gz sim"; sleep 1; fi

URDF="$(ros2 pkg prefix unitree_go2_description)/share/unitree_go2_description/urdf"
if [ "$MODEL" = "2" ]; then
    echo ">>> 启动 B3.2：狗带机械臂（unitree_go2_robot_arm.xacro）"
    exec ros2 launch unitree_go2_sim unitree_go2_launch.py \
        unitree_go2_description_path:="$URDF/unitree_go2_robot_arm.xacro"
else
    echo ">>> 启动 B3.1：纯狗（unitree_go2_robot.xacro）"
    exec ros2 launch unitree_go2_sim unitree_go2_launch.py
fi
