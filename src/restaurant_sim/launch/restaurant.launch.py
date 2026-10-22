import os
from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import IncludeLaunchDescription, SetEnvironmentVariable
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import Command
from launch_ros.actions import Node

def generate_launch_description():
    pkg_ros_ign_gazebo = get_package_share_directory('ros_ign_gazebo')
    pkg_project = get_package_share_directory('restaurant_sim')

    world_file = os.path.join(pkg_project, 'worlds', 'restaurant.sdf')
    
    # Pointing to the new wrapper
    xacro_file = os.path.join(pkg_project, 'urdf', 'tb3_ign.xacro')

    ign_gazebo = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(
            os.path.join(pkg_ros_ign_gazebo, 'launch', 'ign_gazebo.launch.py')
        ),
        launch_arguments={'ign_args': f'-r {world_file}'}.items(),
    )

    # Process XACRO and publish to /robot_description
    robot_state_publisher = Node(
        package='robot_state_publisher',
        executable='robot_state_publisher',
        output='screen',
        parameters=[{
            'robot_description': Command(['xacro ', xacro_file]),
            'use_sim_time': True  # <-- THIS IS CRITICAL
        }],
    )
    
    # Publishes dummy joint states so wheels attach to the body
    joint_state_publisher = Node(
        package='joint_state_publisher',
        executable='joint_state_publisher',
        output='screen',
        parameters=[{'use_sim_time': True}],
    )

    # Spawning directly from the /robot_description topic instead of file
    spawn_robot = Node(
        package='ros_ign_gazebo',
        executable='create',
        arguments=[
            '-world', 'restaurant_world',
            '-name', 'turtlebot3',
            '-topic', 'robot_description',
            '-x', '0.0', '-y', '0.0', '-z', '0.5'
        ],
        output='screen'
    )
    
    # Comprehensive bridge with Clock and TF remapping
    bridge = Node(
        package='ros_ign_bridge',
        executable='parameter_bridge',
        arguments=[
            '/clock@rosgraph_msgs/msg/Clock[ignition.msgs.Clock',
            '/cmd_vel@geometry_msgs/msg/Twist@ignition.msgs.Twist',
            '/odom@nav_msgs/msg/Odometry@ignition.msgs.Odometry',
            '/scan@sensor_msgs/msg/LaserScan@ignition.msgs.LaserScan',
            '/model/turtlebot3/tf@tf2_msgs/msg/TFMessage[ignition.msgs.Pose_V'
        ],
        remappings=[
            ('/model/turtlebot3/tf', '/tf')
        ],
        output='screen'
    )

    return LaunchDescription([
        ign_gazebo,
        joint_state_publisher,
        robot_state_publisher,
        spawn_robot,
        bridge
    ])
