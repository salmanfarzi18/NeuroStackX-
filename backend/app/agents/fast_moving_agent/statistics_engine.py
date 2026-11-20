from sqlalchemy.orm import Session
from app.models.models import FastMovingAssessment, StockoutPrediction, FastMovingStatistic
from datetime import datetime
from sqlalchemy import func

class StatisticsEngine:
    """
    Generates summary statistics for the fast moving product intelligence engine.
    """

    @staticmethod
    def generate_statistics(db: Session):
        fast_moving_products = db.query(FastMovingAssessment).filter(
            FastMovingAssessment.priority_level.in_(["P1", "P2", "P3"])
        ).count()
        
        critical_products = db.query(FastMovingAssessment).filter(
            FastMovingAssessment.priority_level == "P1"
        ).count()
        
        predicted_stockouts = db.query(StockoutPrediction).filter(
            StockoutPrediction.risk_level.in_(["EMERGENCY", "CRITICAL"])
        ).count()
        
        estimated_revenue_protected = db.query(func.sum(FastMovingAssessment.estimated_lost_revenue)).filter(
            FastMovingAssessment.priority_level.in_(["P1", "P2", "P3"])
        ).scalar() or 0.0
        
        average_growth_rate = db.query(func.avg(FastMovingAssessment.growth_percentage)).filter(
            FastMovingAssessment.growth_percentage > 0
        ).scalar() or 0.0

        stat = FastMovingStatistic(
            date=datetime.utcnow(),
            fast_moving_products=fast_moving_products,
            critical_products=critical_products,
            predicted_stockouts=predicted_stockouts,
            estimated_revenue_protected=estimated_revenue_protected,
            average_growth_rate=average_growth_rate,
            created_at=datetime.utcnow()
        )
        
        db.add(stat)
        db.commit()
