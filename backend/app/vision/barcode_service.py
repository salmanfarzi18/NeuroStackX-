import cv2
import numpy as np

try:
    from pyzbar.pyzbar import decode
except ImportError:
    decode = None

class BarcodeService:
    def __init__(self):
        pass

    def scan_barcode(self, frame: np.ndarray) -> str:
        if decode is None:
            return None
            
        try:
            # Convert to grayscale for better reading
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            # Pyzbar decode
            barcodes = decode(gray)
            
            for barcode in barcodes:
                barcode_data = barcode.data.decode("utf-8")
                return barcode_data
        except Exception as e:
            print(f"Barcode decoding failed: {e}")
            
        return None

barcode_service = BarcodeService()
