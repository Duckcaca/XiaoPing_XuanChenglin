"""A1 控制器启动：一键拉起 Gazebo 仿真 + 注入扩展模型 + 激活全部控制器。

用法：ros2 launch training_control control.launch.py
可选：sensors:=true 开相机雷达（透传给 xacro 的 with_sensors）
"""

from ament_index_python.packages import get_package_share_path
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, IncludeLaunchDescription
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node


def generate_launch_description():
    control_share = get_package_share_path('training_control')
    bringup_share = get_package_share_path('training_bringup')
    robot_xacro = str(control_share / 'urdf' / 'training_robot_control.urdf.xacro')

    sim = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(str(bringup_share / 'launch' / 'sim.launch.py')),
        launch_arguments={
            'robot_xacro': robot_xacro,
            'sensors': LaunchConfiguration('sensors'),
            'spawn': LaunchConfiguration('spawn'),
        }.items(),
    )

    # 三个 spawner：向 Gazebo 内的 /controller_manager 注册并激活控制器
    spawners = [
        Node(package='controller_manager', executable='spawner',
             arguments=['joint_state_broadcaster', '--controller-manager', '/controller_manager']),
        Node(package='controller_manager', executable='spawner',
             arguments=['diff_drive_controller', '--controller-manager', '/controller_manager']),
        Node(package='controller_manager', executable='spawner',
             arguments=['arm_controller', '--controller-manager', '/controller_manager']),
    ]

    rviz = Node(package='rviz2', executable='rviz2', output='screen',
                arguments=['-d', str(control_share / 'rviz' / 'training_robot.rviz')],
                parameters=[{'use_sim_time': True}])

    return LaunchDescription([
        DeclareLaunchArgument('sensors', default_value='false',
                              description='透传给模型宏 with_sensors：开启相机与雷达'),
        DeclareLaunchArgument('spawn', default_value='start',
                              description='空=默认出生点；pickup=物资块前固定抓取工位'),
        sim,
        *spawners,
        rviz,
    ])
