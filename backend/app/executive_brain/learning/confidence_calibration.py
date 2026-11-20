"""
Confidence Calibration
Adjusts confidence models by comparing predicted vs actual outcomes.
"""
from typing import Dict, Any

class ConfidenceCalibration:
    @staticmethod
    def calibrate(predicted_confidence: float, actual_success: bool) -> Dict[str, Any]:
        """
        Calculates calibration error and drift.
        """
        actual_score = 1.0 if actual_success else 0.0
        calibration_error = abs(predicted_confidence - actual_score)
        
        # Determine drift direction
        drift = "overconfident" if predicted_confidence > actual_score else "underconfident"
        if calibration_error < 0.1:
            drift = "calibrated"

        return {
            "predicted_confidence": predicted_confidence,
            "actual_outcome_score": actual_score,
            "calibration_error": calibration_error,
            "drift_trend": drift,
            "adjustment_factor": -0.05 if drift == "overconfident" else 0.05 if drift == "underconfident" else 0.0
        }
