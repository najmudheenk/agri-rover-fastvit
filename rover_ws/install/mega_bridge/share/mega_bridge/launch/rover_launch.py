from launch import LaunchDescription
from launch_ros.actions import Node

def generate_launch_description():
    return LaunchDescription([
        # 1. Custom HQ Camera Node (Optimized for Pi 5 PiSP)
        # This replaces v4l2_camera with your custom-built camera_ros node
# 1. Custom HQ Camera Node (Fixed for BGR888)
       Node(
       package='camera_ros',
       executable='camera_node',
       name='camera',
         parameters=[{
            'width': 640,
             'height': 480,
             'format': 'BGR888',
             'camera': '/base/axi/pcie@120000/rp1/i2c@88000/imx477@1a'
             }]
        ),
        Node(
            package='mega_bridge',
            executable='bridge_node',
            name='bridge_node',
            output='screen'
        ),

        # 3. AI Detection (OpenVINO + FastViT)
        Node(
            package='mega_bridge',
            executable='ai_node',
            name='ai_node',
            output='screen'
        ),

        # 4. Data Logger (GPS + CSV + Chart Statistics)
        Node(
            package='mega_bridge',
            executable='logger_node',
            name='logger_node',
            output='screen'
        ),

        # 5. Web Interface (Flask Dashboard + MJPEG Streamer)
        Node(
            package='mega_bridge',
            executable='web_node',
            name='web_node',
            output='screen'
        )
    ])
