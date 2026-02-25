import rclpy
from rclpy.node import Node
from sensor_msgs.msg import Image
from std_msgs.msg import String, Bool
from cv_bridge import CvBridge
import cv2, openvino as ov, numpy as np, os

class AIDetector(Node):
    def __init__(self):
        super().__init__('ai_node')
        self.bridge = CvBridge()
        self.ai_active = False 
        self.frame_count = 0
        
        base_path = os.path.dirname(__file__)
        model_path = os.path.join(base_path, "fastvit_openvino.xml")
        
        core = ov.Core()
        model = core.read_model(model=model_path)
        self.compiled_model = core.compile_model(model=model, device_name="CPU")
        self.output_layer = self.compiled_model.output(0)
        
        # This list now covers all 6 potential outputs to prevent the WARN error
        self.classes = [
            'Healthy',           # Index 0
            'Late_Blight',        # Index 1
            'Septoria',           # Index 2
            'Leaf_Mold',          # Index 3 (Fallback)
            'Mite_Damage',        # Index 4 (Fallback)
            'Unknown_Object'      # Index 5 (Fallback)
        ]
        
        self.create_subscription(Image, '/camera/image_raw', self.process_image, 10)
        self.create_subscription(Bool, '/ai_enable', self.ai_toggle_callback, 10)
        self.pub = self.create_publisher(String, '/ai_status', 10)
        self.get_logger().info("AI Node Initialized. Ready for 6-class detection.")

    def ai_toggle_callback(self, msg):
        self.ai_active = msg.data

    def process_image(self, msg):
        if not self.ai_active: return
        self.frame_count += 1
        if self.frame_count % 3 != 0: return 

        try:
            frame = self.bridge.imgmsg_to_cv2(msg, "bgr8")
            resized = cv2.resize(frame, (224, 224))
            
            # Match your FastViT Training Normalization
            rgb = cv2.cvtColor(resized, cv2.COLOR_BGR2RGB).astype(np.float32) / 255.0
            blob = (rgb - np.array([0.485, 0.456, 0.406])) / np.array([0.229, 0.224, 0.225])
            blob = blob.transpose(2, 0, 1)[None, ...]

            res = self.compiled_model([blob])[self.output_layer]
            
            # Find index of highest probability
            idx = np.argmax(res[0])
            
            # Safety check to prevent "Index Out of Range"
            if idx < len(self.classes):
                label = self.classes[idx]
                
                # SENSITIVITY CHECK: If Healthy but not 100% sure, show suspicion
                confidence = res[0][idx]
                if label == 'Healthy' and confidence < 0.95:
                    label = "SUSPECT: CHECK LEAF"
            else:
                label = "Index Error"

            self.pub.publish(String(data=label))
            
        except Exception as e:
            self.get_logger().error(f"Inference error: {e}")

def main():
    rclpy.init()
    rclpy.spin(AIDetector())
    rclpy.shutdown()

if __name__ == '__main__': main()
