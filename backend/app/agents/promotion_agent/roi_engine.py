from app.models.models import PromotionCampaign, PromotionPerformance

class PromotionROIEngine:
    """
    Calculates ROI and effectiveness of completed promotion campaigns.
    ROI Formula: (Revenue Gain - Promotion Cost) / Promotion Cost
    """
    
    @staticmethod
    def calculate_effectiveness(performance: PromotionPerformance) -> float:
        """
        Calculates a 0-100 effectiveness score based on sales lift and waste reduction.
        """
        if not performance:
            return 0.0
            
        sales_lift = performance.sales_after - performance.sales_before
        waste_reduction = performance.waste_before - performance.waste_after
        revenue_gain = performance.revenue_after - performance.revenue_before
        
        # A simple weighted heuristic for effectiveness
        # Max score is capped at 100
        score = 0
        if sales_lift > 0:
            score += min(50, (sales_lift / max(1, performance.sales_before)) * 50)
        
        if waste_reduction > 0:
            score += min(30, (waste_reduction / max(1, performance.waste_before)) * 30)
            
        if revenue_gain > 0:
            score += min(20, (revenue_gain / max(1, performance.revenue_before)) * 20)
            
        return round(min(100.0, max(0.0, score)), 2)

    @staticmethod
    def calculate_roi(revenue_gain: float, promotion_cost: float) -> float:
        """
        Standard ROI calculation.
        """
        if promotion_cost <= 0:
            return round(revenue_gain * 100, 2) # Infinite ROI represented as a multiple
        return round(((revenue_gain - promotion_cost) / promotion_cost) * 100, 2)
