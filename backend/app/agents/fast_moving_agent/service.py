from sqlalchemy.orm import Session
from datetime import datetime, timedelta
from typing import List
from app.models.models import (
    Product, Sale, Inventory, Forecast, FastMovingAssessment, 
    StockoutPrediction, FastMovingStatistic
)
from app.agents.orchestrator.collaboration import log_collaboration
from .growth_engine import GrowthEngine
from .velocity_engine import VelocityEngine
from .stockout_engine import StockoutEngine
from .revenue_protection_engine import RevenueProtectionEngine
from .safety_stock_engine import SafetyStockEngine
from .procurement_acceleration_engine import ProcurementAccelerationEngine
from .statistics_engine import StatisticsEngine
from .utils import logger
from sqlalchemy import func

class FastMovingAgentService:
    def __init__(self, db: Session):
        self.db = db

    def run_analysis(self):
        """
        Orchestrates the entire Fast Moving Intelligence Pipeline.
        """
        logger.info("Starting Fast Moving Agent analysis...")
        
        # Clear previous active assessments for hygiene (optional, but good practice)
        self.db.query(FastMovingAssessment).update({"status": "ARCHIVED"})
        self.db.commit()

        products = self.db.query(Product).all()
        
        now = datetime.utcnow()
        current_period_start = now - timedelta(days=7)
        previous_period_start = current_period_start - timedelta(days=7)

        for product in products:
            try:
                self._process_product(product, current_period_start, previous_period_start)
            except Exception as e:
                logger.error(f"Error processing product {product.id}: {e}")

        # Generate Statistics
        StatisticsEngine.generate_statistics(self.db)
        logger.info("Fast Moving Agent analysis completed.")

    def _process_product(self, product: Product, current_start: datetime, prev_start: datetime):
        # 1. Gather Data
        current_sales_query = self.db.query(func.sum(Sale.quantity)).filter(
            Sale.product_id == product.id,
            Sale.sale_date >= current_start
        ).scalar()
        current_sales = current_sales_query if current_sales_query else 0

        prev_sales_query = self.db.query(func.sum(Sale.quantity)).filter(
            Sale.product_id == product.id,
            Sale.sale_date >= prev_start,
            Sale.sale_date < current_start
        ).scalar()
        prev_sales = prev_sales_query if prev_sales_query else 0

        inventory = self.db.query(Inventory).filter(Inventory.product_id == product.id).first()
        current_stock = inventory.quantity_on_hand if inventory else 0
        current_safety_stock = inventory.reorder_point if inventory else 10

        forecast = self.db.query(Forecast).filter(Forecast.product_id == product.id).order_by(Forecast.forecast_date.desc()).first()
        forecasted_demand = forecast.forecasted_quantity if forecast else current_sales

        # 2. Growth Engine
        growth_percent = GrowthEngine.calculate_growth_percentage(current_sales, prev_sales)
        growth_class = GrowthEngine.classify_growth(growth_percent)

        # 3. Priority Engine rules
        priority_map = {
            "EXPLOSIVE DEMAND": "P1",
            "HIGH GROWTH": "P2",
            "FAST MOVING": "P3",
            "WATCHLIST": "P4",
            "NORMAL": "P5"
        }
        priority = priority_map.get(growth_class, "P5")

        # 4. Velocity & Stockout
        velocity = VelocityEngine.calculate_velocity(current_sales, 7) # 7 days
        days_until_stockout = StockoutEngine.predict_days_until_stockout(current_stock, velocity)
        stockout_risk = StockoutEngine.classify_risk(days_until_stockout)

        # 5. Score Calculation
        score = self._calculate_fast_moving_score(growth_percent, velocity, current_stock, days_until_stockout)

        # 6. Safety Stock & Revenue
        new_safety_stock = SafetyStockEngine.calculate_new_safety_stock(current_safety_stock, growth_class)
        revenue_loss = RevenueProtectionEngine.estimate_lost_revenue(forecasted_demand, float(product.price))
        
        # 7. Procurement Acceleration
        procurement_priority = ProcurementAccelerationEngine.get_procurement_priority(growth_class, stockout_risk)

        # Build Assessment
        assessment = FastMovingAssessment(
            product_id=product.id,
            product_name=product.name,
            current_stock=current_stock,
            sales_last_period=prev_sales,
            sales_current_period=current_sales,
            growth_percentage=growth_percent,
            sales_velocity=velocity,
            forecasted_demand=forecasted_demand,
            days_until_stockout=days_until_stockout if days_until_stockout < 999 else None,
            fast_moving_score=score,
            priority_level=priority,
            recommended_order_quantity=max(forecasted_demand - current_stock + new_safety_stock, 0),
            recommended_safety_stock=new_safety_stock,
            estimated_lost_revenue=revenue_loss,
            recommended_procurement_priority=procurement_priority,
            demand_momentum_score=min(100.0, max(0.0, growth_percent)),
            status="ACTIVE"
        )
        self.db.add(assessment)

        # Build Stockout Prediction
        if stockout_risk in ["EMERGENCY", "CRITICAL", "HIGH"]:
            predicted_date = datetime.utcnow() + timedelta(days=days_until_stockout) if days_until_stockout < 999 else None
            prediction = StockoutPrediction(
                product_id=product.id,
                current_stock=current_stock,
                forecasted_daily_sales=velocity,
                predicted_stockout_date=predicted_date,
                days_remaining=days_until_stockout if days_until_stockout < 999 else None,
                risk_level=stockout_risk,
                estimated_revenue_loss=revenue_loss
            )
            self.db.add(prediction)

        self.db.commit()

        # Inter-agent communication
        if score > 80 and stockout_risk in ["EMERGENCY", "CRITICAL", "HIGH"]:
            log_collaboration(
                db=self.db,
                source_agent="fast_moving_agent",
                target_agent="procurement_agent",
                product_id=product.id,
                shared_data={
                    "fast_moving_score": score,
                    "growth_class": growth_class,
                    "stockout_risk": stockout_risk,
                    "procurement_priority": procurement_priority,
                    "recommended_order": assessment.recommended_order_quantity
                },
                reason=f"Product {product.name} has {growth_class} and {stockout_risk} stockout risk."
            )

            log_collaboration(
                db=self.db,
                source_agent="fast_moving_agent",
                target_agent="executive_agent",
                product_id=product.id,
                shared_data={
                    "growth_percentage": growth_percent,
                    "revenue_protected": revenue_loss,
                    "priority": priority
                },
                reason=f"Product {product.name} flagged for Fast Moving Intelligence Review."
            )

    def _calculate_fast_moving_score(self, growth_percent: float, velocity: float, stock: int, days_to_stockout: int) -> float:
        score = 0.0
        score += min(50, growth_percent / 2) # max 50 points for growth
        score += min(20, velocity * 2) # max 20 points for velocity
        
        if days_to_stockout < 3:
            score += 30
        elif days_to_stockout < 7:
            score += 20
        elif days_to_stockout < 15:
            score += 10
            
        return round(min(100.0, max(0.0, score)), 2)

    def get_assessments(self):
        return self.db.query(FastMovingAssessment).filter(FastMovingAssessment.status == "ACTIVE").order_by(FastMovingAssessment.fast_moving_score.desc()).all()

    def get_stockout_predictions(self):
        return self.db.query(StockoutPrediction).order_by(StockoutPrediction.days_remaining.asc()).all()

    def get_statistics(self):
        return self.db.query(FastMovingStatistic).order_by(FastMovingStatistic.date.desc()).first()
