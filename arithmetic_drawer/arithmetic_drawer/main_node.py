import rclpy
from rclpy.node import Node
from arithmetic_interfaces.action import DrawDigit, DrawSymbol
from turtlesim.srv import Spawn, SetPen
from std_srvs.srv import Empty
from rclpy.action import ActionClient
from rcl_interfaces.srv import SetParameters
from rcl_interfaces.msg import Parameter, ParameterValue, ParameterType

import time


class MainNode(Node):
    def __init__(self):
        super().__init__('main_node')
        # Declare parameters: num1, num2, operation
        
        self.draw_digit_result_future = None
        self.draw_symbol_result_future = None
        
        self.declare_parameter('num1', 34)
        self.num1_ = self.get_parameter('num1').value
        
        self.declare_parameter('num2', 26)
        self.num2_ = self.get_parameter('num2').value
        
        self.declare_parameter('operation', 'add') 
        self.operation_ = self.get_parameter('operation').value
        
        self.turtle_names_ = ["turtle1", "turtle2", "turtle3"]
        # Create action client for DrawDigit
        self.drawer_digit_clients_ = {}
        self.drawer_symbols_clients_ = {}
        for turtle_name in self.turtle_names_:
            self.drawer_digit_clients_[turtle_name] = ActionClient(self,DrawDigit, f"{turtle_name}_draw_digit_action")
            self.drawer_symbols_clients_[turtle_name] = ActionClient(self,DrawSymbol, f"{turtle_name}_draw_symbol_action")
        
        #service clients for spawning turtles and clearing screen
        self.spawn_turtle_client_ = self.create_client(Spawn, 'spawn')
        self.clear_client_ = self.create_client(Empty, '/clear')
        self.get_logger().info("Main node has been started.")
        
    def setup_environment(self):
        
        # Clear screen
        while not self.clear_client_.wait_for_service(1.0):
            self.get_logger().warn("Waiting for clear service...")
        request = Empty.Request()
        future = self.clear_client_.call_async(request)
        # wait for clear to complete
        rclpy.spin_until_future_complete(self, future)
        if future.result() is not None:
            self.callback_clear_response(future)
    
        # Spawn 02 other turtles for drawing
        self.spawn_turtle('turtle2', 3.5, 5.0, 0.0) # operator + number 2
        self.spawn_turtle('turtle3', 3.5, 5.0, 0.0) # line + result
    
    def spawn_turtle(self, name, x, y, theta):
        while not self.spawn_turtle_client_.wait_for_service(1.0):
            self.get_logger().warn("Waiting for spawn service...")
        request = Spawn.Request()
        request.name = name
        request.x = x
        request.y = y
        request.theta = theta
        future = self.spawn_turtle_client_.call_async(request)
        future.add_done_callback(self.spawn_turtle_callback)
    
    def spawn_turtle_callback(self, future):
        response = future.result()
        self.get_logger().info(f"Turtle spawned: {response.name}")
    
    def callback_clear_response(self, future):
        response = future.result()
        self.get_logger().info("Clear service call completed.")
    
    def draw_arithmetic_board(self):
    
        # Get parameters
        num1 = self.num1_
        num2 = self.num2_
        operation = self.operation_
        
        if len(str(num1)) > 2:
            self.get_logger().error("Unsupported operation. Operand and result me be 02 digits")
            return
        
        if len(str(num1)) > 2:
            self.get_logger().error("Unsupported operation. Operand and result me be 02 digits")
            return
        
        # Calculate result
        if operation == 'add':
            result = num1 + num2
        elif operation == 'subtract':
            result = abs(num1 - num2)
            if num2 > num1:
                temp = num2
                num2 = num1
                num1 = temp
        elif operation == 'multiply':
            result = num1 * num2
        else:
            self.get_logger().error("Unsupported operation.")
            return
        
        if len(str(result)) > 2:
            self.get_logger().error("Unsupported operation. Operand and result me be 02 digits")
            return
        
        
        #set up environment
        self.setup_environment()
        
        # Draw first number
        self.draw_number(num1, 4.5, 8.0, turtle_name='turtle1')
        
        # Draw operator
        self.draw_symbol(operation, 3.5, 6.0, 0.3, turtle_name='turtle2')
        
        # Draw second number
        self.draw_digit_result_future = None
        self.draw_number(num2, 4.5, 5.0, turtle_name='turtle3')
            
        
        # Draw line
        self.draw_symbol("line",2.5, 4.0, 7.0, turtle_name='turtle2')
            
        # Draw result
        self.draw_number(result, 4.5, 1.0, turtle_name='turtle3')
        
    def draw_number(self, number, start_x, start_y, turtle_name='turtle1'):
        # Split number into two digits
        future = self.call_draw_number(number, start_x, start_y, turtle_name)
        # wait for drawing to complete
        rclpy.spin_until_future_complete(self, future)
        if future.result() is not None:
            self.get_logger().info(f"Number {number} drawn.")
            self.goal_response_callback(future)
        
        time.sleep(0.5) # small delay between digits
            
    
    def call_draw_number(self, number, x, y, turtle_name):
        while not self.drawer_digit_clients_[turtle_name].wait_for_server(1.0):
            self.get_logger().warn("Waiting for draw_digit service...")
            
        self.get_logger().info(f"Calling draw_digit service for number {number} at ({x},{y})")
        
        self.drawer_digit_clients_[turtle_name].wait_for_server()
        goal = DrawDigit.Goal()
        goal.digit = number
        goal.start_x = x
        goal.start_y = y
        goal.turtle_name = turtle_name
        future = self.drawer_digit_clients_[turtle_name].send_goal_async(goal)
        future.add_done_callback(self.goal_response_callback)
        return future 
    
    def goal_response_callback(self, future):

        self.goal_handle_ = future.result() # ClientGoalHandle

        if self.goal_handle_.accepted:
            self.get_logger().info("Goal got accepted")
            self.draw_digit_result_future = self.goal_handle_.get_result_async()
            self.draw_digit_result_future.add_done_callback(self.callback_draw_digit_response)
        else:
            self.get_logger().info("Goal got rejected")
            
    
    def symbol_goal_response_callback(self, future):

        self.goal_handle_ = future.result() # ClientGoalHandle

        if self.goal_handle_.accepted:
            self.get_logger().info("Symbol Goal got accepted")
            self.draw_symbol_result_future = self.goal_handle_.get_result_async()
            self.draw_symbol_result_future.add_done_callback(self.callback_draw_symbol_response)
        else:
            self.get_logger().info("Symbol Goal got rejected")
            
    def callback_draw_digit_response(self, future):
        response = future.result()
        self.get_logger().info("DrawDigit action response: " + str(response))
        
    def callback_draw_symbol_response(self, future):
        response = future.result()
        self.get_logger().info("DrawSymbol action response: " + str(response))
        
        
    def draw_symbol(self, type, x, y,size,turtle_name='turtle2'):
        self.get_logger().info(f"Drawing symbol {type} at ({x},{y})")
        
        while not self.drawer_symbols_clients_[turtle_name].wait_for_server(1.0):
            self.get_logger().warn("Waiting for draw_symbols service...")
        
        self.drawer_symbols_clients_[turtle_name].wait_for_server()
        goal = DrawSymbol.Goal()
        goal.type = type
        goal.start_x = x
        goal.start_y = y
        goal.size = size
        future = self.drawer_symbols_clients_[turtle_name].send_goal_async(goal)
        future.add_done_callback(self.symbol_goal_response_callback)
        return future 
        
        
def main(args=None):
    rclpy.init(args=args)
    node = MainNode()
    node.draw_arithmetic_board()
    rclpy.shutdown()