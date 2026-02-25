import rclpy
from rclpy.node import Node
from sensor_msgs.msg import NavSatFix
from std_msgs.msg import String
import csv
import os
import json

class DataLogger(Node):
    def __init__(self):
        super().__init__('data_logger')
        
        # Subscribers
        self.create_subscription(NavSatFix, '/gps/fix', self.gps_callback, 10)
        self.create_subscription(String, '/detection_status', self.ai_callback, 10)
        
        # Publishers (to send chart data to the Web Node)
        self.chart_pub = self.create_publisher(String, '/web_chart_data', 10)
        
        self.current_gps = [0.0, 0.0]
        self.log_file = 'disease_history.csv'
        
        # Initialize CSV if it doesn't exist
        if not os.path.exists(self.log_file):
            with open(self.log_file, 'w', newline='') as f:
                writer = csv.writer(f)
                writer.writerow(['Timestamp', 'Disease', 'Lat', 'Long'])

    def gps_callback(self, msg):
        self.current_gps = [msg.latitude, msg.longitude]

    def ai_callback(self, msg):
        disease_name = msg.data.split(' ')[0] # Extract name from string
        timestamp = self.get_clock().now().to_msg().sec
        
        # 1. Log to CSV
        with open(self.log_file, 'a', newline='') as f:
            writer = csv.writer(f)
            writer.writerow([timestamp, disease_name, self.current_gps[0], self.current_gps[1]])
        
        # 2. Generate Statistics for the Web Chart
        self.publish_stats()

    def publish_stats(self):
        # Count occurrences of each disease
        stats = {}
        with open(self.log_file, 'r') as f:
            reader = csv.DictReader(f)
            for row in reader:
                d = row['Disease']
                stats[d] = stats.get(d, 0) + 1
        
        # Send as JSON string to the Web Node
        msg = String()
        msg.data = json.dumps(stats)
        self.chart_pub.publish(msg)

def main():
    rclpy.init()
    node = DataLogger()
    rclpy.spin(node)
    rclpy.shutdown()
