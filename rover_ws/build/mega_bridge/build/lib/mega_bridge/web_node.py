import os, threading, rclpy, cv2, json
from flask import Flask, render_template, Response
from flask_socketio import SocketIO
from cv_bridge import CvBridge
from sensor_msgs.msg import Image
from std_msgs.msg import Bool, String, Int32
from geometry_msgs.msg import Twist

app = Flask(__name__)
# 'threading' mode is most stable for ROS 2 on Pi 5
socketio = SocketIO(app, cors_allowed_origins="*", async_mode='threading')
bridge = CvBridge()
latest_frame = None

class WebNode:
    def __init__(self):
        self.node = rclpy.create_node('web_bridge')
        self.current_label = "Standby"
        
        # Publishers
        self.cmd_pub = self.node.create_publisher(Twist, '/cmd_vel', 10)
        self.auto_pub = self.node.create_publisher(Bool, '/toggle_auto', 10)
        self.ai_pub = self.node.create_publisher(Bool, '/ai_enable', 10)
        self.servo_pub = self.node.create_publisher(Int32, '/servo_angle', 10)
        
        # Subscribers
        self.node.create_subscription(Image, '/camera/image_raw', self.image_callback, 10)
        self.node.create_subscription(String, '/ai_status', self.ai_result_callback, 10)
        self.node.create_subscription(String, '/web_chart_data', self.chart_callback, 10)

    def ai_result_callback(self, msg):
        self.current_label = msg.data
        socketio.emit('new_detection', {'label': msg.data})

    def chart_callback(self, msg):
        try:
            socketio.emit('update_charts', json.loads(msg.data))
        except: pass

    def image_callback(self, msg):
        global latest_frame
        try:
            cv_img = bridge.imgmsg_to_cv2(msg, "bgr8")
            # Overlay result on video
            color = (0, 255, 0) if "Healthy" in self.current_label else (0, 0, 255)
            cv2.rectangle(cv_img, (5, 5), (350, 45), (0, 0, 0), -1)
            cv2.putText(cv_img, f"AI: {self.current_label}", (15, 35), 
                        cv2.FONT_HERSHEY_SIMPLEX, 0.8, color, 2)
            latest_frame = cv_img
        except: pass

@socketio.on('joystick_move')
def handle_joy(data):
    msg = Twist()
    msg.linear.x = float(data['y']) * 0.6
    msg.angular.z = float(data['x']) * -1.0
    ros_web.cmd_pub.publish(msg)

@socketio.on('manual_servo')
def handle_servo(data):
    msg = Int32()
    msg.data = int(data['angle'])
    ros_web.servo_pub.publish(msg)

@socketio.on('toggle_ai')
def handle_ai(data):
    ros_web.ai_pub.publish(Bool(data=bool(data['active'])))

@socketio.on('toggle_mode')
def handle_mode(data):
    ros_web.auto_pub.publish(Bool(data=bool(data['autonomous'])))

def gen_frames():
    while True:
        if latest_frame is not None:
            # Low quality (30-35) prevents the "Too many packets" error on Wi-Fi
            ret, buf = cv2.imencode('.jpg', latest_frame, [cv2.IMWRITE_JPEG_QUALITY, 35])
            yield (b'--frame\r\nContent-Type: image/jpeg\r\n\r\n' + buf.tobytes() + b'\r\n')

@app.route('/video_feed')
def video_feed(): return Response(gen_frames(), mimetype='multipart/x-mixed-replace; boundary=frame')

@app.route('/')
def index(): return render_template('index.html')

def main():
    global ros_web
    rclpy.init()
    ros_web = WebNode()
    # Start ROS spinning in a separate thread so Flask can run
    threading.Thread(target=lambda: rclpy.spin(ros_web.node), daemon=True).start()
    
    # allow_unsafe_werkzeug=True is required for Ubuntu/Production environments
    socketio.run(app, host='0.0.0.0', port=5000, log_output=False, allow_unsafe_werkzeug=True)

if __name__ == '__main__': main()
