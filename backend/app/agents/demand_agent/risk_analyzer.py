import numpy as np
from sqlalchemy.orm import Session
from app.models import models
from app.agents.demand_agent.utils import logger

class DemandRiskAnalyzer:
    def __init__(self, db: Session):
        self.db = db

    def analyze_product_risk(self, product_id: int, forecast: dict) -> dict:
        """
        Analyzes stock-out risk, classifies product velocity, estimates safety stocks,
        and compiles the unified Demand Intelligence Summary.
        """
        product = self.db.query(models.Product).filter(models.Product.id == product_id).first()
        inventory = self.db.query(models.Inventory).filter(models.Inventory.product_id == product_id).first()
        
        current_stock = inventory.quantity_on_hand if inventory else 0
        reorder_point = inventory.reorder_point if inventory else 10
        product_name = product.name if product else "Unknown SKU"
        
        forecast_7 = forecast["forecast_7d"]
        forecast_14 = forecast["forecast_14d"]
        forecast_30 = forecast["forecast_30d"]
        growth = forecast["growth_rate"]
        confidence = forecast["confidence_score"]
        
        # 1. Velocity Classification
        if growth > 0.15:
            demand_class = "Fast Moving"
        elif growth < -0.15:
            demand_class = "Slow Moving"
        else:
            demand_class = "Medium Moving"
            
        # 2. Risk Level Assessment
        if current_stock <= 0 or current_stock < forecast_7:
            risk_level = "Critical"
        elif current_stock < forecast_14:
            risk_level = "High"
        elif current_stock < forecast_30:
            risk_level = "Medium"
        else:
            risk_level = "Low"
            
        # 3. Recommended Safety Stock
        # Buffer recommendation is forecast demand * 1.25, ensuring it stays above reorder threshold
        recommended_safety = int(np.round(max(reorder_point, forecast_7 * 1.25)))
        
        # 4. Business Insight Generator
        growth_pct = int(growth * 100)
        daily_sales_rate = forecast_7 / 7.0
        
        days_to_stockout = 999
        if daily_sales_rate > 0:
            days_to_stockout = max(0, int(current_stock / daily_sales_rate))
            
        insights = []
        if growth_pct > 15:
            insights.append(f"Demand increased by {growth_pct}% compared to last month.")
        elif growth_pct < -15:
            insights.append(f"Sales are declining by {abs(growth_pct)}% over the past weeks.")
            
        if days_to_stockout <= 5:
            insights.append(f"Stock-out is expected within {days_to_stockout} days.")
        elif risk_level in ["Critical", "High"]:
            insights.append(f"Stock levels are below safety thresholds for predicted outflows.")
            
        if not insights:
            insights.append("Product demand is steady and stock buffer is healthy.")
            
        generated_insight = " ".join(insights)
        
        return {
            "product_id": product_id,
            "product_name": product_name,
            "current_stock": current_stock,
            "forecast_7_day": forecast_7,
            "forecast_14_day": forecast_14,
            "forecast_30_day": forecast_30,
            "confidence_score": confidence,
            "demand_classification": demand_class,
            "risk_level": risk_level,
            "recommended_safety_stock": recommended_safety,
            "generated_insight": generated_insight
        }
