from sqlalchemy.orm import Session
from app.models.models import PromotionCampaign
from sqlalchemy import func

class CampaignLearningEngine:
    """
    Analyzes historical campaigns to determine the best strategy based on effectiveness.
    """
    
    def __init__(self, db: Session):
        self.db = db

    def analyze_historical_performance(self):
        """
        Groups campaigns by type and averages their effectiveness score (0-100).
        """
        results = (
            self.db.query(
                PromotionCampaign.campaign_type,
                func.avg(PromotionCampaign.campaign_effectiveness).label('avg_effectiveness'),
                func.count(PromotionCampaign.id).label('total_campaigns')
            )
            .filter(PromotionCampaign.campaign_effectiveness.isnot(None))
            .group_by(PromotionCampaign.campaign_type)
            .all()
        )
        
        strategy_report = []
        best_type = None
        highest_score = -1.0
        
        for r in results:
            avg_eff = round(r.avg_effectiveness, 2) if r.avg_effectiveness else 0.0
            strategy_report.append({
                "campaign_type": r.campaign_type,
                "average_effectiveness": avg_eff,
                "total_campaigns": r.total_campaigns
            })
            
            if avg_eff > highest_score:
                highest_score = avg_eff
                best_type = r.campaign_type
                
        return {
            "strategies": strategy_report,
            "recommended_strategy": best_type if best_type else "DISCOUNT"
        }
