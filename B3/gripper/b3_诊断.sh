#!/usr/bin/env bash
# B3 自动诊断：仿真起来 40 秒后，在【另一个终端】运行：bash ~/gripper/b3_诊断.sh
# 用途：键盘/脚本控狗不动时，30 秒内指出是哪一层断了。
# 定位工作区：脚本在 ~/gripper 时用 ~/go2_ws；放在仓库 B3/gripper 时用 ../go2_ws
HERE="$(cd "$(dirname "$(readlink -f "$0")")" && pwd)"
if [ -f "$HERE/../go2_ws/install/setup.bash" ]; then source "$HERE/../go2_ws/install/setup.bash"; else source ~/go2_ws/install/setup.bash; fi

echo "==== 1. 节点（期望：quadruped_controller_node 在；带臂跑夹具时还应有 arm_action_node）"
ros2 node list | grep -E "quadruped_controller|state_estimation|arm_action" | sed 's/^/  /' \
    || echo "  ✗ 没找到 CHAMP 节点 → 看 launch 终端里 quadruped_controller 的报错"

echo "==== 2. 控制器（期望：两个都是 active；inactive/unconfigured = 腿没力)"
ros2 control list_controllers 2>&1 | sed 's/^/  /'

echo "==== 3. 当前模型"
n=$(timeout 5 ros2 param get /robot_state_publisher robot_description 2>/dev/null | grep -c 'name="arm_link"')
[ "${n:-0}" -gt 0 ] && echo "  带臂（robot_arm.xacro）" || echo "  纯狗（unitree_go2_robot.xacro）"

echo "==== 4. CHAMP 腿指令频率（期望 ~200 Hz；无输出 = CHAMP 没在发指令)"
timeout 6 ros2 topic hz /joint_group_effort_controller/joint_trajectory 2>&1 | grep -m1 "average rate" \
    || echo "  ✗ 6 秒内无消息 → 第 1 项的节点是否真的活着、launch 终端是否报错"

echo "==== 5. 走动测试：发 0.2 m/s 持续 3 秒，量 /odom 位移"
odom_x() { timeout 5 ros2 topic echo /odom --once --field pose.pose.position.x 2>/dev/null | head -1; }
x0=$(odom_x)
timeout 3 ros2 topic pub -r 10 /cmd_vel geometry_msgs/msg/Twist "{linear: {x: 0.2}}" >/dev/null 2>&1
sleep 1; x1=$(odom_x)
d=$(awk -v a="${x0:-0}" -v b="${x1:-0}" 'BEGIN{printf "%.3f", b-a}')
echo "  位移 = $d m  →  ≥0.2 正常；<0.05 = 走不动（看 Gazebo 里狗是否趴着/翻倒，第 2 项是否 active，第 4 项有没有频率）"

if [ "${n:-0}" -gt 0 ]; then
    echo "==== 6. 带臂：gz 夹具话题（期望：cmd_pos / attach / detach 三个）"
    timeout 10 gz topic -l 2>/dev/null | grep gripper | sed 's/^/  /' || echo "  ✗ 没有夹具话题 → 机器人没加载成带臂模型"
fi
echo "==== 把以上输出整体复制发回即可"
