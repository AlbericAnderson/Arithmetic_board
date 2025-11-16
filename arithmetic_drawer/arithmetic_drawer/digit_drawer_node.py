import rclpy
from rclpy.node import Node
from arithmetic_interfaces.action import DrawDigit, DrawSymbol, DrawerCommand
from rclpy.action import ActionClient
from rclpy.action.client import ClientGoalHandle, GoalStatus

from rclpy.action import ActionServer, GoalResponse, CancelResponse
from rclpy.action.server import ServerGoalHandle

import time
import json


class DigitDrawerNode(Node):
    def __init__(self):
        super().__init__('digit_drawer_node')
        
        # Turtle name parameter
        self.declare_parameter('turtle_name', 'turtle1') # Default to 'turtle1'
        self.turtle_name_ = self.get_parameter('turtle_name').value
        
        self._get_result_future = None
        self._get_symbol_result_future = None
        # Create action server for DrawDigit
        self.drawer_digit_action_ = ActionServer( 
            self, 
            DrawDigit, 
            f"{self.turtle_name_}_draw_digit_action", 
            goal_callback=self.goal_callback, 
            execute_callback=self.execute_callback,
            cancel_callback=self.cancel_callback,
            #callback_group=ReentrantCallbackGroup()
        )
        
        # Create action server for DrawSymbol
        self.drawer_symbol_action_ = ActionServer( 
            self, 
            DrawSymbol, 
            f"{self.turtle_name_}_draw_symbol_action", 
            goal_callback=self.symbol_goal_callback, 
            execute_callback=self.symbol_execute_callback,
            cancel_callback=self.symbol_cancel_callback,
            #callback_group=ReentrantCallbackGroup()
        )
        # Create action client for DrawerCommand
        self.drawer_client_ = ActionClient(self,DrawerCommand, f"{self.turtle_name_}_draw_action")
        self.get_logger().info(f"Digit Drawer Node has been started for {self.turtle_name_}_draw_action.")
        
    def symbol_cancel_callback(self, goal_handle: ServerGoalHandle):

        self.get_logger().info("DrawSymbol Received a cancel request")

        return CancelResponse.ACCEPT

    def symbol_goal_callback(self, goal_request: DrawSymbol.Goal):

        self.get_logger().info("DrawSymbol Received a goal request")
        return GoalResponse.ACCEPT
    
    

    def symbol_execute_callback(self, goal_handle: ServerGoalHandle) :
        
        response = DrawSymbol.Result()
        # Get request
        request = goal_handle.request
        self.get_logger().info(f"Received request to draw symbol: {request.type} with size {request.size} at ({request.start_x}, {request.start_y})")
        # Get type and type
        type = request.type
        size = request.size
        start_x = request.start_x
        start_y = request.start_y
        
        
        segments = self.get_symbol_points(type,start_x,start_y,size)
        # Draw segments
        self.drawer_client_.wait_for_server()
        future = self.call_drawer_command(segments)
        while self._get_symbol_result_future is None:
            self.get_logger().info("Waiting for drawer response...")
            rclpy.spin_once(self)
        
        self.get_logger().info("Drawer responded...")
        # wait for drawing to complete
        rclpy.spin_until_future_complete(self, self._get_symbol_result_future)
        if future.result() is not None:
            self.get_logger().info(f"Segments drawn.")

        self.get_logger().info(f"Symbol {type} drawn.")
        self._get_symbol_result_future = None
        
        # Finalize the goal
        goal_handle.succeed()
        response.success = True
        response.message = "Number done."
        return response
    
    
    
    def cancel_callback(self, goal_handle: ServerGoalHandle):

        self.get_logger().info("DrawerCommand Received a cancel request")

        return CancelResponse.ACCEPT

    def goal_callback(self, goal_request: DrawerCommand.Goal):

        self.get_logger().info("DrawerCommand Received a goal request")
        return GoalResponse.ACCEPT
    
    

    def execute_callback(self, goal_handle: ServerGoalHandle) :
        
        response = DrawDigit.Result()
        # Get request
        request = goal_handle.request
        self.get_logger().info(f"Received request to draw number: {request.digit} at ({request.start_x}, {request.start_y})")
        # Get digit, start position
        number = request.digit
        start_x = request.start_x
        start_y = request.start_y
        
        
        #split number into digits
        digits = [int(d) for d in str(number)]
        offset = 0.0
        for digit in digits:
            # Get segment coordinates for this digit
            segments = self.get_digit_points(digit, start_x + offset, start_y)
            # Draw segments
            self.drawer_client_.wait_for_server()
            future = self.call_drawer_command(segments)
            while self._get_result_future is None:
                self.get_logger().info("Waiting for drawer response...")
                rclpy.spin_once(self)
            
            self.get_logger().info("Drawer responded...")
            # wait for drawing to complete
            rclpy.spin_until_future_complete(self, self._get_result_future)
            if future.result() is not None:
                self.get_logger().info(f"Segments drawn.")

            self.get_logger().info(f"Digit {digit} drawn.")
            self._get_result_future = None
            offset += 1.5 # space between digits
            if digit != 1:
                offset+=0.5
            time.sleep(0.5) # small delay between digits
        
        # Finalize the goal
        goal_handle.succeed()
        response.success = True
        response.message = "Number done."
        return response
    
    
    def call_drawer_command(self, points):
        
        self.get_logger().info(f"Calling drawer command for turtle with points: {points}")
        while not self.drawer_client_.wait_for_server(1.0):
            self.get_logger().warn("Waiting for draw_action server...")
        
        goal = DrawerCommand.Goal()
        goal.points_json = json.dumps(points)
        future = self.drawer_client_.send_goal_async(goal)
        future.add_done_callback(self.goal_response_callback)
            
        return future

    def goal_response_callback(self, future):

        self.goal_handle_ = future.result() # ClientGoalHandle

        if self.goal_handle_.accepted:
            self.get_logger().info("Goal got accepted")
            self._get_result_future = self.goal_handle_.get_result_async()
            self._get_result_future.add_done_callback(self.callback_drawer_response)
        else:
            self.get_logger().info("Goal got rejected")
            
        
    def callback_drawer_response(self, future):
        status = future.result().status
        response_ = future.result().result
        self.get_logger().info("DrawerCommand action response received.")
        if status == GoalStatus.STATUS_SUCCEEDED:
            self.get_logger().info("Success")

        elif status == GoalStatus.STATUS_ABORTED:
            self.get_logger().error("Aborted")

        elif status == GoalStatus.STATUS_CANCELED:
            self.get_logger().warn("Canceled")
        
        return

            
    
    def get_digit_points(self,digit, start_x, start_y):
        
        segments = {
            0: [(start_x, start_y),(start_x, start_y+2.0), (start_x+1.2, start_y+2.0),
            (start_x+1.2, start_y), (start_x-0.2, start_y+0.15)],
            
            1: [(start_x+0.5, start_y),(start_x+0.5, start_y+2.0), (start_x-0.2, start_y+1.5)],
            
            2: [(start_x, start_y+2.0), (start_x+1.2, start_y+2.0),
            (start_x+1.2, start_y+1.0), (start_x, start_y+1.0),
            (start_x, start_y), (start_x+1.2, start_y)],
            
            3: [(start_x, start_y+2.0), (start_x+1.2, start_y+2.0),
            (start_x+1.2, start_y+1.0), (start_x, start_y+1.0), (start_x+1.2, start_y+1.0),
            (start_x+1.2, start_y), (start_x, start_y)],
            
            4: [(start_x, start_y+2.0), (start_x, start_y+1.0),
            (start_x+1.2, start_y+1.0), (start_x+1.2, start_y+2.0),
            (start_x+1.2, start_y)],
            
            5: [(start_x+1.2, start_y+2.0), (start_x, start_y+2.0),
            (start_x, start_y+1.0), (start_x+1.2, start_y+1.0),
            (start_x+1.2, start_y), (start_x, start_y)],
            
            6: [(start_x+1.2, start_y+2.0), (start_x, start_y+2.0),
            (start_x, start_y), (start_x+1.2, start_y), (start_x+1.2,
            start_y+1.0), (start_x, start_y+1.0)],
            
            7: [(start_x, start_y+2.0), (start_x+1.2, start_y+2.0),
            (start_x+1.2, start_y)],
            
            8: [(start_x, start_y+2.0), (start_x+1.2, start_y+2.0),
            (start_x+1.2, start_y), (start_x, start_y), (start_x,
            start_y+2.0), (start_x, start_y+1.0), (start_x+1.2,
            start_y+1.0)],
            
            9: [(start_x, start_y), (start_x+1.2, start_y), (start_x+1.2,
            start_y+2.0), (start_x, start_y+2.0), (start_x, start_y+1.0),
            (start_x+1.2, start_y+1.0)],
        }
        points = segments[digit]
        #if digit in [0,1]:
        #    points.insert(0, (start_x, start_y))  # Move to start position first
        return points
    
    def get_symbol_points(self, symbol_type, start_x, start_y, size=1.0):
        
        # Scale the coordinates based on size
        s = size
        start_x = start_x -1 # draw a little bit to the left
        
        
        points_all = {
            # Addition symbol '+'
            'add': [
                (start_x, start_y + s),           # Center to top
                (start_x, start_y + 2*s),         # Top point
                (start_x, start_y + s),           # Back to center
                (start_x - s, start_y + s),       # Center to left
                (start_x - 2*s, start_y + s),     # Left point
                (start_x - s, start_y + s),       # Back to center
                (start_x, start_y + s),           # Center to right
                (start_x + 2*s, start_y + s),     # Right point
                (start_x + s, start_y + s),       # Back to center
                (start_x, start_y + s),           # Center to bottom
                (start_x, start_y)                # Bottom point
            ],
            
            # subtraction symbol '-'
            'subtract': [
                (start_x, start_y),     # Left end
                (start_x + 2.5*s, start_y)      # Right end
            ],
            
            # Multiplication symbol '×'
            'multiply': [
                (start_x - 1.5*s, start_y),       # Bottom-left
                (start_x + 1.5*s, start_y + 2*s), # Top-right
                (start_x, start_y + s),           # Back to center
                (start_x - 1.5*s, start_y + 2*s), # Top-left  
                (start_x + 1.5*s, start_y)        # Bottom-right
            ],
            
            # Horizontal line '---'
            'line': [
                (start_x, start_y),     # Left end
                (start_x + s, start_y)      # Right end
            ],
        }
        
        if symbol_type not in points_all:
            raise ValueError(f"Unknown symbol type: {symbol_type}")
        
        return points_all[symbol_type]

    
def main(args=None):
    rclpy.init(args=args)
    node = DigitDrawerNode()
    rclpy.spin(node)
    rclpy.shutdown()