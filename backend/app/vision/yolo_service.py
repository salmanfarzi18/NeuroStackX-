import os
from ultralytics import YOLO

class YoloService:
    def __init__(self):
        self.models_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(__file__)))), "models", "vision")
        self.model_path = os.path.join(self.models_dir, "best.pt")
        self.model = None

    def load_model(self):
        if not os.path.exists(self.model_path):
            return False
        if self.model is None:
            self.model = YOLO(self.model_path)
        return True

    def detect(self, image):
        if not self.load_model():
            return []

        # DEBUG STEP 2 & 6: Lower threshold further to see if model is detecting at very low confidences
        results = self.model(image, conf=0.10)
        detections = []
        
        # DEBUG STEP 4: Save raw YOLO output to logs/yolo_raw_output.json
        import json
        log_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), "logs")
        os.makedirs(log_dir, exist_ok=True)
        log_file_path = os.path.join(log_dir, "yolo_raw_output.json")
        
        raw_outputs = []
        for result in results:
            boxes = result.boxes
            for box in boxes:
                cls_id = int(box.cls[0])
                class_name = self.model.names[cls_id]
                confidence = float(box.conf[0])
                bbox = box.xyxy[0].tolist()
                
                raw_outputs.append({
                    "class_id": cls_id,
                    "label": class_name,
                    "confidence": confidence,
                    "bbox": bbox
                })
                
                # Add all detected products
                detections.append({
                    "product": class_name,
                    "confidence": confidence,
                    "bbox": bbox
                })
        
        with open(log_file_path, "w") as f:
            json.dump(raw_outputs, f, indent=4)
        
        print("--- YOLO RAW INFERENCE ---")
        print(json.dumps(raw_outputs, indent=4))
        print("--------------------------")

        # Aggregate counts
        aggregated = {}
        for det in detections:
            prod = det["product"]
            if prod not in aggregated:
                aggregated[prod] = {
                    "product": prod,
                    "count": 0,
                    "confidence": 0.0,
                    "bbox": det["bbox"]
                }
            aggregated[prod]["count"] += 1
            aggregated[prod]["confidence"] = max(aggregated[prod]["confidence"], det["confidence"]) # Store max conf

        return list(aggregated.values())

yolo_service = YoloService()
