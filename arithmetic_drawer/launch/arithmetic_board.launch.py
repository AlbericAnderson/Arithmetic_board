from launch import LaunchDescription
from launch_ros.actions import Node
from launch.actions import ExecuteProcess, TimerAction
from launch.actions import DeclareLaunchArgument
from launch.substitutions import LaunchConfiguration

def generate_launch_description():
    # Define launch arguments
    num1_arg = DeclareLaunchArgument(
        'num1',
        default_value='12', 
        description='Number 1'
    )
    
    num2_arg = DeclareLaunchArgument(
        'num2',
        default_value='94', 
        description='Number 2'
    )
    
    operation_arg = DeclareLaunchArgument(
        'operation',
        default_value='add',
        description='operation'
    )
    
    return LaunchDescription([
        num1_arg,
        num2_arg,
        operation_arg,
        
        # Start turtlesim
        Node(
            package='turtlesim',
            executable='turtlesim_node',
            name='turtlesim',
            output='screen'
        ),
        
        # Set background to black
        TimerAction(
            period=2.0,
            actions=[
                ExecuteProcess(
                    cmd=['ros2', 'param', 'set', '/turtlesim',
                    'background_r', '0'],
                    output='screen'
                ),
            ]
        ),
        TimerAction(
            period=2.5,
            actions=[
                ExecuteProcess(
                    cmd=['ros2', 'param', 'set', '/turtlesim',
                    'background_g', '0'],
                    output='screen'
                ),
            ]
        ),
        TimerAction(
            period=3.0,
            actions=[
                ExecuteProcess(
                    cmd=['ros2', 'param', 'set', '/turtlesim',
                    'background_b', '0'],
                    output='screen'
                ),
            ]
        ),
        TimerAction(
            period=3.5,
            actions=[
                ExecuteProcess(
                    cmd=['ros2', 'service', 'call', '/clear',
                    'std_srvs/srv/Empty'],
                    output='screen'
                ),
            ]
        ),
        
        # Start drawer nodes for turtles 1, 2 and 3
        TimerAction(
            period=4.0,
            actions=[
                Node(
                    package='arithmetic_drawer',
                    executable='drawer_node',
                    name='drawer_node1',
                    output='screen',
                    parameters=[
                        {'turtle_name': 'turtle1'},
                    ]
                ),
            ]
        ),
        TimerAction(
            period=4.0,
            actions=[
                Node(
                    package='arithmetic_drawer',
                    executable='drawer_node',
                    name='drawer_node2',
                    output='screen',
                    parameters=[
                        {'turtle_name': 'turtle2'},
                    ]
                ),
            ]
        ),
        TimerAction(
            period=4.0,
            actions=[
                Node(
                    package='arithmetic_drawer',
                    executable='drawer_node',
                    name='drawer_node3',
                    output='screen',
                    parameters=[
                        {'turtle_name': 'turtle3'},
                    ]
                ),
            ]
        ),
        
        # Start digit drawer nodes for turtles 1,2 and 3
        TimerAction(
            period=4.5,
            actions=[
                Node(
                    package='arithmetic_drawer',
                    executable='digit_drawer_node',
                    name='digit_drawer_node1',
                    output='screen',
                    parameters=[
                        {'turtle_name': 'turtle1'},
                    ]
                ),
            ]
        ),
        TimerAction(
            period=4.5,
            actions=[
                Node(
                    package='arithmetic_drawer',
                    executable='digit_drawer_node',
                    name='digit_drawer_node2',
                    output='screen',
                    parameters=[
                        {'turtle_name': 'turtle2'},
                    ]
                ),
            ]
        ),
        TimerAction(
            period=4.5,
            actions=[
                Node(
                    package='arithmetic_drawer',
                    executable='digit_drawer_node',
                    name='digit_drawer_node3',
                    output='screen',
                    parameters=[
                        {'turtle_name': 'turtle3'},
                    ]
                ),
            ]
        ),
        
        # Start main node
        TimerAction(
            period=5.0,
            actions=[
                Node(
                    package='arithmetic_drawer',
                    executable='main_node',
                    name='main_node',
                    output='screen',
                    parameters=[
                        {'num1': LaunchConfiguration('num1')},
                        {'num2': LaunchConfiguration('num2')},
                        {'operation': LaunchConfiguration('operation')}
                    ]
                ),
            ]
        ),
    ])