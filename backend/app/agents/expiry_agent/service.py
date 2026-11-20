from sqlalchemy.orm import Session
from datetime import datetime, timezone
import pytz

from app.models.models import ProductBatch, ExpiryAssessment, ExpiryStatistic
from app.agents.expiry_agent.risk_engine import calculate_days_remaining, calculate_risk_score, determine_risk_level
from app.agents.expiry_agent.loss_engine import calculate_estimated_loss
from app.agents.expiry_agent.recovery_engine import calculate_expected_recovery
from app.agents.expiry_agent.recommendation_engine import determine_priority_level, generate_recommendation
from app.agents.expiry_agent.alert_engine import generate_alert
from app.agents.expiry_agent.statistics_engine import generate_statistics
from app.agents.expiry_agent.utils import get_unit_cost

class ExpiryAgentService:
    def __init__(self, db: Session):
        self.db = db

    def run_assessment(self):
        """
        Main execution loop for Expiry Intelligence Agent.
        Scans all active batches and performs calculations.
        """
        # We need timezone-aware current date if expiry_date is timezone-aware.
        # But our DB models usually use datetime.utcnow. Let's use utcnow.
        current_date = datetime.utcnow()
        
        # Load active batches
        batches = self.db.query(ProductBatch).filter(ProductBatch.remaining_quantity > 0).all()
        
        assessments_generated = 0
        alerts_generated = 0
        
        for batch in batches:
            if not batch.product:
                continue
            
            # Days remaining
            days_remaining = calculate_days_remaining(batch.expiry_date, current_date)
            
            # Risk Score
            risk_score = calculate_risk_score(days_remaining)
            
            # Risk Level
            risk_level = determine_risk_level(days_remaining)
            
            # Priority
            priority_level = determine_priority_level(risk_level)
            
            # Unit Cost
            unit_cost = get_unit_cost(batch.product, batch)
            
            # Estimated Loss
            estimated_loss = calculate_estimated_loss(batch.remaining_quantity, unit_cost)
            
            # Estimated Recovery
            estimated_recovery = calculate_expected_recovery(estimated_loss, risk_level)
            
            # Recommendation
            recommendation_text, action_required = generate_recommendation(risk_level)
            
            # Check if assessment exists
            assessment = self.db.query(ExpiryAssessment).filter(ExpiryAssessment.batch_id == batch.id).first()
            
            is_new = False
            if not assessment:
                assessment = ExpiryAssessment(
                    batch_id=batch.id,
                    product_id=batch.product_id,
                    batch_number=batch.batch_number,
                    expiry_date=batch.expiry_date
                )
                self.db.add(assessment)
                is_new = True
            
            # Update fields
            assessment.remaining_quantity = batch.remaining_quantity
            assessment.days_remaining = days_remaining
            assessment.risk_score = risk_score
            assessment.risk_level = risk_level
            assessment.priority_level = priority_level
            assessment.estimated_loss = estimated_loss
            assessment.estimated_recovery_value = estimated_recovery
            assessment.recommendation = recommendation_text
            assessment.action_required = action_required
            assessment.status = "ACTIVE"
            assessment.updated_at = current_date
            
            self.db.commit()
            self.db.refresh(assessment)
            assessments_generated += 1
            
            # Update batch status if needed
            if risk_level == "EXPIRED":
                batch.status = "EXPIRED"
            elif risk_level in ["CRITICAL", "EMERGENCY"]:
                batch.status = "CRITICAL"
            elif risk_level in ["MEDIUM", "HIGH"]:
                batch.status = "EXPIRING_SOON"
            self.db.commit()
            
            # Generate Alert
            # In a real system, we'd check if we already alerted this level recently.
            # For phase 9, we generate alerts if risk_level is one of the target ones.
            # Actually, let's just generate alert and save to DB.
            alert = generate_alert(self.db, assessment)
            self.db.commit()
            alerts_generated += 1

        # Generate Statistics
        generate_statistics(self.db)
        self.db.commit()
        
        return {
            "message": "Expiry assessment completed successfully.",
            "scanned_batches": len(batches),
            "assessments_generated": assessments_generated,
            "alerts_generated": alerts_generated
        }

    def get_assessments(self):
        return self.db.query(ExpiryAssessment).order_by(ExpiryAssessment.days_remaining.asc()).all()

    def get_critical(self):
        return self.db.query(ExpiryAssessment).filter(ExpiryAssessment.risk_level == 'CRITICAL').all()

    def get_emergency(self):
        return self.db.query(ExpiryAssessment).filter(ExpiryAssessment.risk_level == 'EMERGENCY').all()

    def get_expired(self):
        return self.db.query(ExpiryAssessment).filter(ExpiryAssessment.risk_level == 'EXPIRED').all()

    def get_latest_statistics(self):
        return self.db.query(ExpiryStatistic).order_by(ExpiryStatistic.date.desc()).first()

    def get_product_assessments(self, product_id: int):
        return self.db.query(ExpiryAssessment).filter(ExpiryAssessment.product_id == product_id).all()
