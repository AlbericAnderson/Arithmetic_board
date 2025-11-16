# Arithmetic Board Drawer - ROS2 Project

## Project Overview

Arithmetic Board Drawer is a ROS2-based project that uses multiple turtles in turtlesim to draw arithmetic operations on the screen. The system demonstrates distributed computing using ROS2 actions and services, where different turtles collaborate to display mathematical expressions including numbers, operators, and results.

The project features:
- **Three turtles** working in coordination
- **Digit drawing** for numbers 0-9
- **Symbol drawing** for mathematical operations (+, -, ×)
- **Custom ROS2 actions** for drawing commands
- **Parameterized operations** for flexibility

## Prerequisites

### Required Software
- **ROS2 Jazzy Jalisco** (or compatible ROS2 distribution)
- **Python 3.8+**
- **turtlesim** package (`ros-ros2-turtlesim`)

### Required Python Packages
- **rclpy** (included with ROS2)
- **geometry_msgs** (included with ROS2)
- **std_msgs** (included with ROS2)
- **turtlesim** (included with ROS2)

## Build Instructions

```bash
# Navigate to your ROS2 workspace
cd ~/ros2_ws

# Build the arithmetic packages
colcon build --packages-select arithmetic_interfaces arithmetic_drawer

# Source the workspace
source install/setup.bash

```

## Testing Instructions and Example Commands with Expected Output

### Testing drawer_node
The drawer_node handles the low-level drawing commands for individual turtles


```bash
# Terminal 1: Start turtlesim
ros2 run turtlesim turtlesim_node

# Terminal 2: Run drawer node for turtle1
ros2 run arithmetic_drawer drawer_node --ros-args -p turtle_name:=turtle1

# Terminal 3: Test with a simple action call
ros2 action send_goal /turtle1_draw_action arithmetic_interfaces/action/DrawerCommand "{points_json: '[[1.0, 1.0], [5.0, 5.0], [8.0, 2.0]]'}"

```
#### Expected Output:
- Terminal 2 should show: "Drawer Node has been started for turtle1."
- Terminal 3 should show goal acceptance and turtle1 moving to draw the specified points


### Testing digit_drawer_node
The digit_drawer_node converts digit requests into drawing segments.


```bash
# Terminal 1: Start turtlesim
ros2 run turtlesim turtlesim_node

# Terminal 2: Run drawer node (prerequisite)
ros2 run arithmetic_drawer drawer_node --ros-args -p turtle_name:=turtle1

# Terminal 3: Run digit drawer node
ros2 run arithmetic_drawer digit_drawer_node --ros-args -p turtle_name:=turtle1

# Terminal 4: Test digit drawing
ros2 action send_goal /turtle1_draw_digit_action arithmetic_interfaces/action/DrawDigit "{digit: 7, start_x: 5.0, start_y: 5.0}"

#draw line symbol (possibles are line,+,-,×)
ros2 action send_goal /turtle1_draw_symbol_action arithmetic_interfaces/action/DrawSymbol "{type: 'line', start_x: 2.0, start_y: 5.0, size: 6.0}"

```
#### Expected Output:
- Terminal 3 should show digit processing messages
- Terminal 4 should show goal acceptance
- Turtle1 should draw the number '7' at position (5.0, 5.0)


### Testing main_node
The main_node coordinates the complete arithmetic operation display (possible operations 'add','subtract','multiply').


```bash
# Terminal 1: Start turtlesim
ros2 run turtlesim turtlesim_node

# Terminal 2: Run main node with addition 
ros2 run arithmetic_drawer main_node --ros-args -p num1:=34 -p num2:=26 -p operation:=add

# Using main node with subtraction
ros2 run arithmetic_drawer main_node --ros-args -p num1:=50 -p num2:=25 -p operation:=subtract

# Using main node with multiplication
ros2 run arithmetic_drawer main_node --ros-args -p num1:=6 -p num2:=7 -p operation:=multiply

```

#### Expected Output:
- Three turtles will be spawned (turtle1, turtle2, turtle3)
- The arithmetic operation "34 + 26" will be drawn on screen
- A line will separate the operation from the result
- The result "60" will be displayed below the line

### Using the Launch File
The launch file automates the entire setup process:


```bash
# Basic usage with default parameters (12 + 94)
ros2 launch arithmetic_drawer arithmetic_board.launch.py

# Custom arithmetic operation
ros2 launch arithmetic_drawer arithmetic_board.launch.py num1:=45 num2:=38 operation:=subtract

# Multiplication example
ros2 launch arithmetic_drawer arithmetic_board.launch.py num1:=9 num2:=8 operation:=multiply

```

#### Expected Output:
- The operation "50 - 25" will be displayed with the result "25" below the line (the system automatically handles negative results by swapping numbers)
- The operation "6 × 7" will be displayed using the multiplication symbol with the result "42" below the line



## Known Issues and Limitations

### Current Limitations

- **Drawing Speed** : Drawing operations are sequential and may be slow for complex expressions. In addition, small delays are intentionally added between segments for visibility
- **Screen Boundaries** : Numbers drawn near screen edges may be only partially visible
- **Operation Support** : Currently supports addition, subtraction, and multiplication. Division is not implemented
- **Error Handling** : Limited error handling for service call failures and no retry mechanism for failed drawing operations

### Turtle-Specific Issues
- **Initial Positioning**: Turtles may occasionally spawn in non really optimal positions
- **Pen and Background State Management**: Occasional issues with pen state during teleportation and setting background to black
- **Coordinate System**: Drawing coordinates are relative and may require adjustment for different screen sizes



