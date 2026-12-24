import os

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node


def generate_launch_description():
    pkg_share = get_package_share_directory('tb3_gezgin_py')
    varsayilan_param_dosyasi = os.path.join(pkg_share, 'config', 'noktalar.yaml')

    params_file_arg = DeclareLaunchArgument(
        'params_file',
        default_value=varsayilan_param_dosyasi,
        description='5 hedef noktanin okunacagi YAML parametre dosyasi yolu',
    )

    use_sim_time_arg = DeclareLaunchArgument(
        'use_sim_time',
        default_value='true',
        description='Simulasyon saati (/clock) kullanilsin mi',
    )

    gezgin_dugumu = Node(
        package='tb3_gezgin_py',
        executable='bes_nokta_gezgin',
        name='bes_nokta_gezgin',
        output='screen',
        emulate_tty=True,
        parameters=[
            LaunchConfiguration('params_file'),
            {'use_sim_time': LaunchConfiguration('use_sim_time')},
        ],
    )

    return LaunchDescription([
        params_file_arg,
        use_sim_time_arg,
        gezgin_dugumu,
    ])
