import os

class YoloService:
    def __init__(self):
        self.models_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(__file__)))), "models", "vision")
        self.model_path = os.getenv("YOLO_MODEL_PATH") or os.path.join(self.models_dir, "best.pt")
        self.model = None

    def load_model(self):
        if not os.path.exists(self.model_path):
            return False
        if self.model is None:
            from ultralytics import YOLO

            self.model = YOLO(self.model_path)
        return True

    def detect(self, image):
        if not self.load_model():
            return []

        results = self.model(image, conf=0.25, verbose=False)
        detections = []
        for result in results:
            boxes = result.boxes
            for box in boxes:
                cls_id = int(box.cls[0])
                class_name = self.model.names[cls_id]
                confidence = float(box.conf[0])
                bbox = box.xyxy[0].tolist()
                
                detections.append({
                    "product": class_name,
                    "confidence": confidence,
                    "bbox": bbox
                })
        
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
