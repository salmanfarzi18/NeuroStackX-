from sqlalchemy.orm import Session
from app.models.models import ExpiryAlert, ExpiryAssessment

def generate_alert(db: Session, assessment: ExpiryAssessment):
    """
    Generate an alert based on the risk level.
    """
    # Create an alert regardless of the level, except maybe for LOW if we want to save space,
    # but requirement says generate LOW, MEDIUM, HIGH, CRITICAL, EMERGENCY, EXPIRED alerts.
    message_mapping = {
        "LOW": f"Batch {assessment.batch_number} is safe for now. Continue monitoring.",
        "MEDIUM": f"Batch {assessment.batch_number} is medium risk. Consider promoting.",
        "HIGH": f"Batch {assessment.batch_number} is high risk. Prepare promotion campaign.",
        "CRITICAL": f"Batch {assessment.batch_number} is critical! Apply immediate discount.",
        "EMERGENCY": f"Batch {assessment.batch_number} is an emergency! Flash sale recommended.",
        "EXPIRED": f"Batch {assessment.batch_number} has EXPIRED. Remove inventory."
    }
    
    alert_message = message_mapping.get(assessment.risk_level, f"Expiry alert for batch {assessment.batch_number}")
    
    # Check if we already have a recent un-sent alert for this assessment? 
    # Or just insert. For simplicity, we just insert.
    new_alert = ExpiryAlert(
        assessment_id=assessment.id,
        alert_type=assessment.risk_level,
        message=alert_message,
        is_sent=False
    )
    db.add(new_alert)
    # db.commit() is handled by the caller
    return new_alert
