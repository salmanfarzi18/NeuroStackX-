from sqlalchemy.orm import Session
from datetime import datetime
from app.models.models import Product, Inventory, Forecast, Recommendation, InventoryRecommendation
from app.agents.inventory_agent.analyzer import InventoryAnalyzer
from app.agents.inventory_agent.utils import logger
from app.agents.orchestrator.collaboration import log_collaboration

class InventoryAgentService:
    def __init__(self, db: Session):
        self.db = db

    def run_for_product(self, product_id: int, demand_summary: dict = None) -> dict:
        """Runs the inventory optimization logic for a single product."""
        # 1. Fetch current stock
        inv = self.db.query(Inventory).filter(Inventory.product_id == product_id).first()
        current_stock = inv.quantity_on_hand if inv else 0
        
        # 2. Get forecast demand & velocity from demand summary
        if demand_summary is None:
            # Fallback mock/query from forecasts table
            forecasts_db = self.db.query(Forecast).filter(Forecast.product_id == product_id).all()
            forecast_7d = sum(f.forecasted_quantity for f in forecasts_db if (f.forecast_date - datetime.utcnow()).days <= 7)
            forecast_30d = sum(f.forecasted_quantity for f in forecasts_db if (f.forecast_date - datetime.utcnow()).days <= 30)
            velocity = "Medium Moving"
            confidence = 0.90
        else:
            forecast_7d = demand_summary["forecast_7_day"]
            forecast_30d = demand_summary["forecast_30_day"]
            velocity = demand_summary["demand_classification"]
            confidence = demand_summary["confidence_score"]

        # Log collaboration between Demand Agent and Inventory Agent
        log_collaboration(
            db=self.db,
            source_agent="demand_agent",
            target_agent="inventory_agent",
            product_id=product_id,
            shared_data={"forecast_7_day": forecast_7d, "forecast_30_day": forecast_30d, "velocity": velocity},
            reason=f"Forecast demand is {forecast_7d} (7d) / {forecast_30d} (30d) and velocity is {velocity}."
        )

        # 3. Analyze
        analysis = InventoryAnalyzer.analyze(current_stock, forecast_7d, forecast_30d, velocity)
        
        # Save to InventoryRecommendations table
        self.db.query(InventoryRecommendation).filter(InventoryRecommendation.product_id == product_id).delete()
        
        rec_db = InventoryRecommendation(
            product_id=product_id,
            current_stock=current_stock,
            forecast_demand=forecast_30d,
            safety_stock=analysis["safety_stock"],
            recommended_order_quantity=analysis["recommended_order_quantity"],
            inventory_health_score=analysis["inventory_health_score"],
            confidence_score=confidence,
            created_at=datetime.utcnow()
        )
        self.db.add(rec_db)
        
        # 4. Generate & Save standard recommendation
        self.db.query(Recommendation).filter(
            Recommendation.product_id == product_id,
            Recommendation.agent_id == "inventory_agent"
        ).delete()
        
        health = analysis["inventory_health_score"]
        priority = "Low"
        if health < 30.0:
            priority = "Critical"
        elif health < 70.0:
            priority = "High"
        elif health < 90.0:
            priority = "Medium"
            
        roq = analysis["recommended_order_quantity"]
        prod = self.db.query(Product).filter(Product.id == product_id).first()
        product_name = prod.name if prod else "Product"
        
        description = f"Inventory health is {health}%. Current stock: {current_stock}. Safety buffer: {analysis['safety_stock']}."
        if roq > 0:
            description += f" Recommendation: Order {roq} units to restock."
        else:
            description += " Recommendation: Maintain current stock levels."
            
        recommendation_type = "low_stock" if roq > 0 else "optimal_stock"
        
        unified_rec = Recommendation(
            product_id=product_id,
            type=recommendation_type,
            title=f"Inventory Optimization for {product_name}",
            description=description,
            action_status="pending",
            impact_score=float(1.0 - (health / 100.0)),
            confidence_score=confidence,
            priority=priority,
            agent_id="inventory_agent",
            created_at=datetime.utcnow()
        )
        self.db.add(unified_rec)
        self.db.commit()
        
        logger.info(f"Inventory Optimization complete for product {product_id} (Health: {health}%, ROQ: {roq})")
        
        return {
            "agent_name": "inventory_agent",
            "product_id": product_id,
            "recommendation": description,
            "confidence_score": confidence,
            "priority": priority,
            "generated_at": datetime.utcnow().isoformat(),
            "current_stock": current_stock,
            "forecast_demand": forecast_30d,
            **analysis
        }
