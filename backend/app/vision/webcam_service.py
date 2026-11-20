import cv2
import threading
from typing import Optional
import numpy as np

class WebcamService:
    def __init__(self):
        self.camera: Optional[cv2.VideoCapture] = None
        self.is_running = False
        self.lock = threading.Lock()

    def start(self):
        with self.lock:
            if not self.is_running:
                # 0 is usually the built-in laptop webcam
                self.camera = cv2.VideoCapture(0)
                if not self.camera.isOpened():
                    self.camera = None
                    return False
                self.is_running = True
            return True

    def stop(self):
        with self.lock:
            if self.is_running and self.camera:
                self.camera.release()
                self.camera = None
                self.is_running = False
            return True

    def capture_frame(self) -> Optional[np.ndarray]:
        with self.lock:
            if not self.is_running or not self.camera:
                return None
            
            ret, frame = self.camera.read()
            if not ret:
                return None
            return frame

    def get_status(self):
        return self.is_running

webcam_service = WebcamService()
