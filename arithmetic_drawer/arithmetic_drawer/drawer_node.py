import rclpy
from rclpy.node import Node
from arithmetic_interfaces.action import DrawerCommand
from geometry_msgs.msg import Twist
from turtlesim.msg import Pose
from turtlesim.srv import SetPen, TeleportAbsolute
import math
import time
import json


from rclpy.action import ActionServer, GoalResponse, CancelResponse
from rclpy.action.server import ServerGoalHandle



class DrawerNode(Node):
    def __init__(self):
        super().__init__('drawer_node')
        
        # Turtle name parameter
        self.declare_parameter('turtle_name', 'turtle1') # Default to 'turtle1'
        self.turtle_name_ = self.get_parameter('turtle_name').value
            
        self.current_pos_ = [0.0,0.0,0.0]
        self.pen_active_ = True
        self.teleport_target_ = None
        self.teleport_done_ = True
        # Create service server
        # Create the Action Server
        self.draw_action_server_ = ActionServer( 
            self, 
            DrawerCommand, 
            f"{self.turtle_name_}_draw_action", 
            goal_callback=self.goal_callback, 
            execute_callback=self.execute_callback,
            cancel_callback=self.cancel_callback,
            #callback_group=ReentrantCallbackGroup()
        )
        # Create publishers/subscribers
        self.turtle_subscriber_ = self.create_subscription(Pose,f"/{self.turtle_name_}/pose", self.pose_callback, 10)
        self.velocity_cmd_publisher_ = self.create_publisher(Twist, f"/{self.turtle_name_}/cmd_vel", 10)
        # Create service clients for set_pen and teleport
        self.set_pen_client_ =  self.create_client(SetPen, f"/{self.turtle_name_}/set_pen")
        self.teleport_client_ = self.create_client(TeleportAbsolute, f"/{self.turtle_name_}/teleport_absolute")
        self.get_logger().info(f"Drawer Node has been started for {self.turtle_name_}.")
    
    def cancel_callback(self, goal_handle: ServerGoalHandle):

        self.get_logger().info("DrawerCommand Received a cancel request")

        return CancelResponse.ACCEPT

    def goal_callback(self, goal_request: DrawerCommand.Goal):

        self.get_logger().info("DrawerCommand Received a goal request")
        return GoalResponse.ACCEPT
    
    

    def execute_callback(self, goal_handle: ServerGoalHandle):

        result = DrawerCommand.Result()
        # Get request
        request = goal_handle.request
        # Get turtle name from request
        points_json = request.points_json
        points = json.loads(points_json)
        
        self.get_logger().info(f"Received draw command with points: {points} for turtle {self.turtle_name_}")
        # Iterate through points and draw
        for i in range(len(points)):
            point = points[i]
            target_x = point[0]
            target_y = point[1]
            pen_on = False if i == 0 else True
            self.get_logger().info(f"Drawing to ({target_x}, {target_y}) with pen {'ON' if pen_on else 'OFF'}")
            
            # If pen_on is False, use teleport_absolute
            # If pen_on is True, calculate path and use cmd_vel
            if pen_on:
                self.move_with_drawing(target_x, target_y)
            else:
                future = self.move_without_drawing(target_x, target_y)
                # Wait for the service response
                rclpy.spin_until_future_complete(self, future)
                if future.result() is not None:
                    self.get_logger().info("Teleportation completed.")
            
            time.sleep(0.5)  # small delay to ensure drawing completes
            
        # move the turtle to 1,1
        future = self.move_without_drawing(1.0, 1.0)
        # Wait for the service response
        rclpy.spin_until_future_complete(self, future)
        if future.result() is not None:
            self.get_logger().info("Teleportation completed to 1.1.")
        
        time.sleep(0.5)  # small delay to ensure drawing completes
        # Finalize the goal
        goal_handle.succeed()
        result.success = True
        return result
        

    
    def pose_callback(self, msg: Pose):
        #self.current_pos_[0] = msg.x
        #self.current_pos_[1] = msg.y
        #self.current_pos_[2] = msg.theta
        self.get_logger().debug(f"Current position: ({msg.x}, {msg.y}), theta: {msg.theta}")
        
        
        
    def move_with_drawing(self, target_x, target_y):
        # Subscribe to pose, calculate angle, rotate, move forward
        if self.current_pos_ is None:
            self.get_logger().error(f"{self.turtle_name_}  Current position is unknown.")
            return
        self.get_logger().info(f"{self.turtle_name_} Moving with drawing to ({target_x}, {target_y})")
        self.get_logger().info(f"Current pos: {self.current_pos_}")
        delta_x = target_x - self.current_pos_[0]
        delta_y = target_y - self.current_pos_[1]
        angle_to_target = math.atan2(delta_y, delta_x)
        # Rotate turtle to face target
        twist_msg = Twist()
        angle_rotated = self.current_pos_[2]
        while abs(angle_rotated - angle_to_target) > 0.1:
            twist_msg.angular.z = 1.0 if (angle_to_target - self.current_pos_[2]) > 0 else -1.0
            self.velocity_cmd_publisher_.publish(twist_msg)
            time.sleep(0.1)
            angle_rotated += twist_msg.angular.z * 0.1
            #break
            
        twist_msg.angular.z = 0.0
        self.velocity_cmd_publisher_.publish(twist_msg)
        
        # Move forward to target
        distance = math.sqrt(delta_x**2 + delta_y**2)
        traveled = 0.0
        while traveled < distance:
            twist_msg.linear.x = 1.0
            self.velocity_cmd_publisher_.publish(twist_msg)
            time.sleep(0.1)
            #self.get_logger().info(f"Traveled: {traveled}, Target distance: {distance}")
            
            traveled += 0.1  # Approximate distance traveled
        twist_msg.linear.x = 0.0
        self.velocity_cmd_publisher_.publish(twist_msg)
        
        #update current position and angle
        self.current_pos_[0] = target_x
        self.current_pos_[1] = target_y
        self.current_pos_[2] = angle_to_target
        self.get_logger().info(f"Reached target ({target_x}, {target_y})")
        
        
    def move_without_drawing(self, target_x, target_y):
        
        self.teleport_done_ = False
        # Save teleport target
        self.teleport_target_ = (target_x, target_y)
        # Turn off pen, teleport, turn on pen
        self.set_pen_client_.wait_for_service()
        set_pen_request = SetPen.Request()
        set_pen_request.off = 1
        future = self.set_pen_client_.call_async(set_pen_request)
        # Wait for the service response
        rclpy.spin_until_future_complete(self, future)
        if future.result() is not None:
            self.get_logger().info("Pen turned OFF for teleportation.")
            self.callback_set_pen_response(future)
        return future
    
    def callback_set_pen_response(self, future):
        response = future.result()
        self.pen_active_ = False if self.pen_active_ else True
        self.get_logger().info(f"Pen turned {'ON' if self.pen_active_ else 'OFF'}.")
        
        # Teleport if pen is off
        if not self.pen_active_:
            # Now teleport
            self.teleport_client_.wait_for_service()
            teleport_request = TeleportAbsolute.Request()
            teleport_request.x = self.teleport_target_[0]
            teleport_request.y = self.teleport_target_[1]
            teleport_request.theta = 0.0
            future = self.teleport_client_.call_async(teleport_request)
            
            # Wait for the service response
            rclpy.spin_until_future_complete(self, future)
            if future.result() is not None:
                self.get_logger().info("Teleportation command sent.")
                self.callback_teleport_response(future)
                
                # update current position and angle
                self.current_pos_[0] = self.teleport_target_[0]
                self.current_pos_[1] = self.teleport_target_[1]
                self.current_pos_[2] = 0
    
    def callback_teleport_response(self, future):
        response = future.result()
        self.get_logger().info(f"{self.turtle_name_} teleported.")
        # Turn pen back on
        self.set_pen_client_.wait_for_service()
        set_pen_request = SetPen.Request()
        set_pen_request.off = 0
        # Pen color white
        set_pen_request.r = 255
        set_pen_request.g = 255
        set_pen_request.b = 255
        set_pen_request.width = 2
        
        future = self.set_pen_client_.call_async(set_pen_request)
        # Wait for the service response
        rclpy.spin_until_future_complete(self, future)
        if future.result() is not None:
            self.get_logger().info("Pen turned ON after teleportation.")
            self.callback_set_pen_response(future)
        
def main(args=None):
    rclpy.init(args=args)
    node = DrawerNode()
    rclpy.spin(node)
    rclpy.shutdown()