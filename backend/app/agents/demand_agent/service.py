from datetime import datetime, timedelta
from sqlalchemy.orm import Session
from app.models import models
from app.agents.demand_agent.predictor import DemandPredictor
from app.agents.demand_agent.risk_analyzer import DemandRiskAnalyzer
from app.agents.demand_agent.utils import logger

class DemandAgentService:
    def __init__(self, db: Session):
        self.db = db
        self.predictor = DemandPredictor(db)
        self.risk_analyzer = DemandRiskAnalyzer(db)

    async def run_pipeline(self):
        """Runs the entire forecasting pipeline for all products in the database."""
        logger.info("Executing Demand Intelligence forecasting pipeline...")
        products = self.db.query(models.Product).all()
        today = datetime.utcnow()
        
        # Ensure models are trained
        self.predictor.ensure_models_loaded()
        
        for prod in products:
            try:
                # 1. Execute prediction
                forecast = self.predictor.predict_product_demand(prod.id)
                
                # 2. Analyze stockout risk and build summary
                summary = self.risk_analyzer.analyze_product_risk(prod.id, forecast)
                
                # 3. Store forecasts in database
                # Clear existing forecasts for this product first to avoid duplicate stale predictions
                self.db.query(models.Forecast).filter(
                    models.Forecast.product_id == prod.id,
                    models.Forecast.agent_id == "demand_agent"
                ).delete()
                
                # Insert 7, 14, 30 day targets
                forecasts_to_add = [
                    models.Forecast(
                        product_id=prod.id,
                        forecast_date=today + timedelta(days=7),
                        forecasted_quantity=summary["forecast_7_day"],
                        confidence_score=summary["confidence_score"],
                        agent_id="demand_agent"
                    ),
                    models.Forecast(
                        product_id=prod.id,
                        forecast_date=today + timedelta(days=14),
                        forecasted_quantity=summary["forecast_14_day"],
                        confidence_score=summary["confidence_score"],
                        agent_id="demand_agent"
                    ),
                    models.Forecast(
                        product_id=prod.id,
                        forecast_date=today + timedelta(days=30),
                        forecasted_quantity=summary["forecast_30_day"],
                        confidence_score=summary["confidence_score"],
                        agent_id="demand_agent"
                    ),
                ]
                self.db.add_all(forecasts_to_add)
                
                # 4. Generate & Store Recommendations/Insights
                # Only insert recommendations if we find stockout threats or slow-moving excesses
                rec_type = None
                rec_title = ""
                rec_desc = summary["generated_insight"]
                rec_impact = 0.5
                
                if summary["risk_level"] in ["Critical", "High"]:
                    rec_type = "low_stock"
                    rec_title = f"Alert: Stockout Threat for {prod.name}"
                    rec_impact = 0.9 if summary["risk_level"] == "Critical" else 0.8
                elif summary["demand_classification"] == "Slow Moving" and summary["current_stock"] >= 15:
                    rec_type = "slow_moving"
                    rec_title = f"Excess Holding Cost for {prod.name}"
                    rec_impact = 0.6
                    
                if rec_type:
                    # Clean existing pending recommendations from demand_agent for this product to avoid duplicates
                    self.db.query(models.Recommendation).filter(
                        models.Recommendation.product_id == prod.id,
                        models.Recommendation.agent_id == "demand_agent",
                        models.Recommendation.action_status == "pending"
                    ).delete()
                    
                    new_rec = models.Recommendation(
                        product_id=prod.id,
                        type=rec_type,
                        title=rec_title,
                        description=rec_desc,
                        action_status="pending",
                        impact_score=rec_impact,
                        agent_id="demand_agent"
                    )
                    self.db.add(new_rec)
                    
                self.db.commit()
                logger.info(f"Forecasting completed for product SKU: {prod.sku} (Risk: {summary['risk_level']})")
                
            except Exception as e:
                self.db.rollback()
                logger.error(f"Failed to generate forecast for product ID {prod.id}: {e}")
                
        logger.info("Demand Intelligence forecasting pipeline execution finished.")

    def get_demand_summary(self, product_id: int) -> dict:
        """Returns the Demand Intelligence Summary for a single product."""
        # Ensure models are loaded
        self.predictor.ensure_models_loaded()
        
        forecast = self.predictor.predict_product_demand(product_id)
        summary = self.risk_analyzer.analyze_product_risk(product_id, forecast)
        return summary

    def get_all_demand_summaries(self) -> list:
        """Returns the Demand Intelligence Summary list for all products."""
        products = self.db.query(models.Product).all()
        summaries = []
        for prod in products:
            try:
                summaries.append(self.get_demand_summary(prod.id))
            except Exception as e:
                logger.error(f"Error compiling summary for product {prod.id}: {e}")
        return summaries
