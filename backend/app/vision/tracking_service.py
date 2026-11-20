try:
    import supervision as sv
except ImportError:
    sv = None

class TrackingService:
    def __init__(self):
        self.tracker = None
        if sv is not None:
            # Initialize ByteTrack
            self.tracker = sv.ByteTrack()
            
    def track_detections(self, detections: list, frame_shape=None):
        if self.tracker is None or not detections:
            return detections
            
        import numpy as np
        
        # Prepare inputs for supervision (xyxy, confidence, class_id)
        xyxy = []
        confidences = []
        class_ids = []
        product_names = []
        
        for idx, det in enumerate(detections):
            bbox = det.get("bbox")
            if bbox:
                xyxy.append(bbox)
                confidences.append(det.get("confidence", 0.0))
                class_ids.append(idx) # Using idx since YOLO service currently drops class_id, but it's fine for simple tracking
                product_names.append(det.get("product"))
                
        if not xyxy:
            return detections
            
        xyxy_np = np.array(xyxy)
        conf_np = np.array(confidences)
        class_ids_np = np.array(class_ids)
        
        # Create supervision Detections object
        sv_detections = sv.Detections(
            xyxy=xyxy_np,
            confidence=conf_np,
            class_id=class_ids_np
        )
        
        # Update tracker
        tracked_detections = self.tracker.update_with_detections(sv_detections)
        
        # Reconstruct detections with tracker IDs
        results = []
        for i in range(len(tracked_detections.xyxy)):
            tracker_id = tracked_detections.tracker_id[i] if tracked_detections.tracker_id is not None else None
            cls_idx = tracked_detections.class_id[i]
            
            # Map back to original product name
            product = product_names[cls_idx] if cls_idx < len(product_names) else "Unknown"
            
            results.append({
                "product": product,
                "confidence": float(tracked_detections.confidence[i]),
                "bbox": tracked_detections.xyxy[i].tolist(),
                "tracker_id": int(tracker_id) if tracker_id is not None else None
            })
            
        return results

tracking_service = TrackingService()
