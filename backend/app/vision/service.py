from sqlalchemy.orm import Session
from app.vision.webcam_service import webcam_service
from app.vision.yolo_service import yolo_service
from app.vision.database_service import database_service
from app.vision.training_service import training_service
from app.vision.audit_service import audit_service
from app.vision.schemas import ScanResponse, DetectionResponse
from datetime import datetime

class VisionAgentService:
    def __init__(self):
        pass

    def train_model(self):
        # We can trigger it asynchronously, but for simple MVP we might just do it.
        # But wait, YOLO training blocks. We should probably run it in a thread if we want true async.
        # We'll just call it and it will return false if already running.
        import threading
        thread = threading.Thread(target=training_service.train_yolo)
        thread.start()
        return {"status": "started", "message": "Training started in background"}

    def get_training_status(self):
        return training_service.get_status()

    def start_webcam(self):
        success = webcam_service.start()
        return {"status": "success" if success else "error", "message": "Webcam started" if success else "Failed to start webcam"}

    def stop_webcam(self):
        success = webcam_service.stop()
        return {"status": "success" if success else "error", "message": "Webcam stopped" if success else "Failed to stop webcam"}

    def single_frame_scan(self, db: Session):
        frame = webcam_service.capture_frame()
        if frame is None:
            # Fallback for testing when camera might be not available: create dummy frame
            import numpy as np
            frame = np.zeros((480, 640, 3), dtype=np.uint8)

        detections = yolo_service.detect(frame)
        results, image_path, total_objects, unknown_objects = database_service.process_detection(db, detections, frame)

        response_detections = []
        for det, res in zip(detections, results):
            inv_details = res.get("inventory_details", {})
            audit = res.get("audit")
            debug_info = res.get("debug", {})
            response_detections.append(DetectionResponse(
                product_name=det["product"],
                count=det["count"],
                confidence=det["confidence"],
                bbox=det.get("bbox"),
                category=inv_details.get("category"),
                current_stock=inv_details.get("current_stock"),
                batch=inv_details.get("batch"),
                expiry=inv_details.get("expiry"),
                supplier=inv_details.get("supplier"),
                status=audit.status if audit else res.get("detection").status,
                yolo_label=debug_info.get("yolo_label"),
                yolo_confidence=debug_info.get("yolo_confidence"),
                yolo_threshold=debug_info.get("yolo_threshold"),
                reason=debug_info.get("reason")
            ))

        return ScanResponse(
            detections=response_detections,
            image_path=image_path,
            timestamp=datetime.utcnow(),
            total_objects=total_objects,
            unknown_objects=unknown_objects
        )

    def capture_scan(self, db: Session, req):
        import base64
        from binascii import Error as EncodingError
        from io import BytesIO
        import numpy as np
        import cv2
        from PIL import Image

        image_data = req.image_data
        if image_data.startswith("data:"):
            prefix, _, image_data = image_data.partition(",")
            if prefix not in {"data:image/jpeg;base64", "data:image/png;base64"}:
                return {"error": "Choose a JPEG or PNG image.", "status_code": 422}
        try:
            image_bytes = base64.b64decode(image_data, validate=True)
            with Image.open(BytesIO(image_bytes)) as image:
                if image.format not in {"JPEG", "PNG"} or image.width * image.height > 8_500_000:
                    return {"error": "Choose a JPEG or PNG image under 8.5 megapixels.", "status_code": 422}
                image.verify()
        except (EncodingError, ValueError, OSError, Image.DecompressionBombError):
            return {"error": "The image could not be read.", "status_code": 422}
        if not yolo_service.load_model():
            return {"error": "The trained vision model is unavailable.", "status_code": 503}
        nparr = np.frombuffer(image_bytes, np.uint8)
        frame = cv2.imdecode(nparr, cv2.IMREAD_COLOR)

        if frame is None:
            return {"error": "The image could not be read.", "status_code": 422}

        detections = yolo_service.detect(frame)

        results, image_path, total_objects, unknown_objects = database_service.process_detection(db, detections, frame)

        response_detections = []
        for det, res in zip(detections, results):
            inv_details = res.get("inventory_details", {})
            audit = res.get("audit")
            debug_info = res.get("debug", {})
            response_detections.append(DetectionResponse(
                product_name=det["product"],
                count=det.get("count", 1),
                confidence=det["confidence"],
                bbox=det.get("bbox"),
                category=inv_details.get("category"),
                current_stock=inv_details.get("current_stock"),
                batch=inv_details.get("batch"),
                expiry=inv_details.get("expiry"),
                supplier=inv_details.get("supplier"),
                status=audit.status if audit else res.get("detection").status,
                yolo_label=debug_info.get("yolo_label"),
                yolo_confidence=debug_info.get("yolo_confidence"),
                yolo_threshold=debug_info.get("yolo_threshold"),
                reason=debug_info.get("reason")
            ))

        return ScanResponse(
            detections=response_detections,
            image_path=image_path,
            timestamp=datetime.utcnow(),
            total_objects=total_objects,
            unknown_objects=unknown_objects
        )

    def get_system_status(self):
        train_status = training_service.get_status()
        return {
            "model_loaded": yolo_service.load_model(),
            "camera_connected": webcam_service.get_status(),
            "last_detection": None, # Could fetch from DB
            "training_date": train_status["training_date"],
            "dataset_size": train_status["dataset_size"]
        }

vision_agent_service = VisionAgentService()
