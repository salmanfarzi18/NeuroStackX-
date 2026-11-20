from sqlalchemy.orm import Session
from app.models.models import ExpiryStatistic, ExpiryAssessment

def generate_statistics(db: Session):
    """
    Generate daily statistics for all expiry assessments.
    """
    assessments = db.query(ExpiryAssessment).all()
    
    total_batches = len(assessments)
    active_batches = sum(1 for a in assessments if a.status == "ACTIVE")
    expiring_batches = sum(1 for a in assessments if a.risk_level in ["MEDIUM", "HIGH", "CRITICAL", "EMERGENCY"])
    critical_batches = sum(1 for a in assessments if a.risk_level == "CRITICAL")
    emergency_batches = sum(1 for a in assessments if a.risk_level == "EMERGENCY")
    expired_batches = sum(1 for a in assessments if a.risk_level == "EXPIRED")
    
    estimated_loss = sum(a.estimated_loss for a in assessments)
    estimated_recovery = sum(a.estimated_recovery_value for a in assessments)
    
    new_stat = ExpiryStatistic(
        total_batches=total_batches,
        active_batches=active_batches,
        expiring_batches=expiring_batches,
        critical_batches=critical_batches,
        emergency_batches=emergency_batches,
        expired_batches=expired_batches,
        estimated_loss=estimated_loss,
        estimated_recovery=estimated_recovery
    )
    
    db.add(new_stat)
    # db.commit() is handled by the caller
    return new_stat
