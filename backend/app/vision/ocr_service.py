import re
import numpy as np
try:
    import easyocr
except ImportError:
    easyocr = None

class OCRService:
    def __init__(self):
        self.reader = None

    def _init_reader(self):
        if easyocr is not None and self.reader is None:
            # Load English, minimal logging
            self.reader = easyocr.Reader(['en'], gpu=False, verbose=False)

    def extract_text(self, frame: np.ndarray) -> dict:
        self._init_reader()
        if self.reader is None:
            return {}

        try:
            # reader.readtext accepts numpy arrays
            results = self.reader.readtext(frame)
            full_text = " ".join([text for _, text, _ in results])
            
            # Simple regex to extract Expiry Date and Batch Number
            extracted = {}
            
            # Batch extraction (e.g. Batch: JJ2026A or BATCH NO. JJ2026A)
            # Or just looking for patterns like 2 letters followed by numbers and letter
            batch_match = re.search(r'(?:BATCH|LOT)[^\w]*([A-Z]{2}\d{4}[A-Z])', full_text, re.IGNORECASE)
            if batch_match:
                extracted["batch_number"] = batch_match.group(1).upper()
            else:
                # Fallback generic batch format check: 2 letters, 4 digits, 1 letter
                fallback = re.search(r'\b([A-Z]{2}\d{4}[A-Z])\b', full_text)
                if fallback:
                    extracted["batch_number"] = fallback.group(1).upper()
                    
            # Expiry extraction (e.g. EXP: 2026-12-20 or 12/2026)
            # For simplicity, look for YYYY-MM-DD or DD/MM/YYYY
            exp_match = re.search(r'(?:EXP|USE BY|BEST BEFORE)[^\d]*(\d{4}-\d{2}-\d{2}|\d{2}/\d{2}/\d{4})', full_text, re.IGNORECASE)
            if exp_match:
                extracted["expiry_date"] = exp_match.group(1)
            else:
                # Fallback: Just look for a date format in the text
                fallback_date = re.search(r'\b(\d{4}-\d{2}-\d{2}|\d{2}/\d{2}/\d{4})\b', full_text)
                if fallback_date:
                    extracted["expiry_date"] = fallback_date.group(1)
                    
            # MFG extraction
            mfg_match = re.search(r'(?:MFG|MFR|PKD|PROD)[^\d]*(\d{4}-\d{2}-\d{2}|\d{2}/\d{2}/\d{4}|\d{2}/\d{4})', full_text, re.IGNORECASE)
            if mfg_match:
                extracted["mfg_date"] = mfg_match.group(1)

            # MRP extraction
            mrp_match = re.search(r'(?:MRP|RS\.?|INR)[^\d]*(\d+(?:\.\d{1,2})?)', full_text, re.IGNORECASE)
            if mrp_match:
                extracted["mrp"] = f"Rs. {mrp_match.group(1)}"

            # Weight extraction
            weight_match = re.search(r'\b(\d+(?:\.\d+)?\s*(?:kg|g|gm|ml|l|mg|oz|lb)s?)\b', full_text, re.IGNORECASE)
            if weight_match:
                extracted["weight"] = weight_match.group(1).lower()

            return extracted
        except Exception as e:
            print(f"OCR failed: {e}")
            return {}

ocr_service = OCRService()
