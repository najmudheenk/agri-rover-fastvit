import rclpy
from rclpy.node import Node
from geometry_msgs.msg import Twist
from std_msgs.msg import String, Bool
import serial
import time

class RoverMaster(Node):
    def __init__(self):
        super().__init__('rover_master')
        
        # --- Serial Configuration ---
        # Adjust '/dev/ttyACM0' to your specific Arduino port
        try:
            self.ser = serial.Serial('/dev/ttyUSB0', 9600, timeout=1)
            self.get_logger().info("Connected to Arduino Mega at 9600 baud")
        except Exception as e:
            self.get_logger().error(f"Failed to connect to Serial: {e}")

        # --- State Variables ---
        self.is_auto = False

        # --- Subscribers ---
        # 1. Manual Drive (from teleop_twist_keyboard or Web Panel)
        self.create_subscription(Twist, '/cmd_vel', self.manual_drive_callback, 10)
        
        # 2. Mode Switch (True = Auto, False = Manual)
        self.create_subscription(Bool, '/toggle_auto', self.mode_callback, 10)

        # 3. AI Result Listener (Triggered by your disease detection node)
        self.create_subscription(String, '/ai_status', self.ai_callback, 10)

        self.get_logger().info("Rover Bridge Node is Ready. Default: MANUAL MODE")

    def mode_callback(self, msg):
        self.is_auto = msg.data
        if self.is_auto:
            self.get_logger().info("Switching to AUTONOMOUS SCAN MODE")
            self.run_auto_sequence()
        else:
            self.get_logger().info("Switching to MANUAL MODE")
            self.ser.write(b'S') # Ensure motors stop on mode switch

    def manual_drive_callback(self, msg):
        if self.is_auto:
            return  # Ignore manual inputs if in Auto mode

        # Map Twist messages to your Arduino characters
        if msg.linear.x > 0.1:
            self.ser.write(b'F')
        elif msg.linear.x < -0.1:
            self.ser.write(b'B')
        elif msg.angular.z > 0.1:
            self.ser.write(b'R')
        elif msg.angular.z < -0.1:
            self.ser.write(b'L')
        else:
            self.ser.write(b'S')

    def wait_for_arduino(self):
        """Wait until Arduino sends 'READY' back"""
        while True:
            line = self.ser.readline().decode('utf-8').strip()
            if "READY" in line:
                return True
            time.sleep(0.01)

    def run_auto_sequence(self):
        """Autonomous Loop: Move -> Stop -> Scan -> Repeat"""
        try:
            while self.is_auto and rclpy.ok():
                # Step 1: Move 0.2m
                self.get_logger().info("Moving 0.2 meters...")
                self.ser.write(b'm')
                self.wait_for_arduino()

                # Step 2: Servo Panning and Scanning
                angles = [45, 90, 135]
                for angle in angles:
                    if not self.is_auto: break
                    
                    self.get_logger().info(f"Panning Servo to {angle} degrees...")
                    cmd = f"s {angle}\n"
                    self.ser.write(cmd.encode())
                    self.wait_for_arduino()
                    
                    # Step 3: Trigger AI Inference (Optional trigger message)
                    self.get_logger().info("Triggering AI Inference...")
                    # Insert your AI trigger code here

                time.sleep(1) # Small pause before next 0.2m move

        except Exception as e:
            self.get_logger().error(f"Auto Loop Error: {e}")

    def ai_callback(self, msg):
        # This can be used to log results or stop the rover if a disease is found
        self.get_logger().info(f"AI Update: {msg.data}")

def main(args=None):
    rclpy.init(args=args)
    node = RoverMaster()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        node.ser.write(b'S') # Stop motors on exit
    finally:
        node.destroy_node()
        rclpy.shutdown()

if __name__ == '__main__':
    main()
