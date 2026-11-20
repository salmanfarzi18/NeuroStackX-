from sqlalchemy.orm import Session
from datetime import datetime
from app.models.models import PromotionCampaign, PromotionStatistic
from sqlalchemy import func

class StatisticsEngine:
    @staticmethod
    def generate_statistics(db: Session):
        """
        Generates and saves daily promotion statistics.
        """
        today = datetime.utcnow().date()
        
        # Check if already exists for today
        stat = db.query(PromotionStatistic).filter(
            func.date(PromotionStatistic.date) == today
        ).first()

        if not stat:
            stat = PromotionStatistic(date=datetime.utcnow())
            db.add(stat)

        # Aggregate metrics
        active_campaigns = db.query(PromotionCampaign).filter(PromotionCampaign.status == "ACTIVE").count()
        completed_campaigns = db.query(PromotionCampaign).filter(PromotionCampaign.status == "COMPLETED").count()
        
        # Calculate sums
        recovery_sum = db.query(func.sum(PromotionCampaign.estimated_revenue_recovery)).filter(PromotionCampaign.status == "ACTIVE").scalar() or 0.0
        prevented_sum = db.query(func.sum(PromotionCampaign.estimated_waste_reduction)).filter(PromotionCampaign.status == "ACTIVE").scalar() or 0.0
        
        stat.active_campaigns = active_campaigns
        stat.completed_campaigns = completed_campaigns
        stat.estimated_recovery = float(recovery_sum)
        stat.estimated_loss_prevented = float(prevented_sum)
        stat.total_promotions_generated = db.query(PromotionCampaign).count()

        db.commit()
        db.refresh(stat)
        return stat
