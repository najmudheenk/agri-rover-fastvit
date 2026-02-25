import rclpy, serial, time, threading
from rclpy.node import Node
from geometry_msgs.msg import Twist
from std_msgs.msg import Bool, Int32, String

class BridgeNode(Node):
    def __init__(self):
        super().__init__('bridge_node')
        try:
            self.ser = serial.Serial('/dev/ttyUSB0', 9600, timeout=1)
            self.get_logger().info("Connected to Arduino Mega")
        except:
            self.get_logger().error("SERIAL PORT NOT FOUND!")
            
        self.auto_mode = False
        self.ai_pub = self.create_publisher(Bool, '/ai_enable', 10)
        self.create_subscription(Twist, '/cmd_vel', self.drive_callback, 10)
        self.create_subscription(Bool, '/toggle_auto', self.auto_callback, 10)
        self.create_subscription(Int32, '/servo_angle', self.servo_callback, 10)

    def auto_callback(self, msg):
        self.auto_mode = msg.data
        if self.auto_mode:
            threading.Thread(target=self.autonomous_loop, daemon=True).start()
        else:
            self.ser.write(b'S') # Stop motors

    def autonomous_loop(self):
        while self.auto_mode and rclpy.ok():
            # 1. Drive Forward
            self.ser.write(b'F')
            time.sleep(2.0)
            self.ser.write(b'S')
            time.sleep(1.0)

            # 2. Sequential Scan
            for angle in [45, 90, 135]:
                if not self.auto_mode: break
                
                # Move Servo
                self.ser.write(f"s {angle}\n".encode())
                time.sleep(3.0) # WAIT for servo to complete move
                
                self.get_logger().info(f"Scanning at {angle} deg...")
                self.ai_pub.publish(Bool(data=True)) 
                
                # 10s Window with Interrupt Checks
                for _ in range(10):
                    if not self.auto_mode: break
                    time.sleep(1.0)
                
                self.ai_pub.publish(Bool(data=False))

    def drive_callback(self, msg):
        if self.auto_mode: return
        if msg.linear.x > 0.1: self.ser.write(b'F')
        elif msg.linear.x < -0.1: self.ser.write(b'B')
        elif msg.angular.z > 0.1: self.ser.write(b'R')
        elif msg.angular.z < -0.1: self.ser.write(b'L')
        else: self.ser.write(b'S')

    def servo_callback(self, msg):
        if not self.auto_mode:
            self.ser.write(f"s {msg.data}\n".encode())

def main():
    rclpy.init()
    node = BridgeNode()
    try:
        rclpy.spin(node)
    except:
        node.ser.write(b'S')
    finally:
        rclpy.shutdown()

if __name__ == '__main__':
    main()
