import logging
import uuid
import time
from datetime import datetime
from sqlalchemy.orm import Session

from app.models.models import PredictionHistory
from app.agents.predictive_intelligence.forecast_engine import DemandForecastEngine
from app.agents.predictive_intelligence.inventory_prediction_engine import InventoryPredictionEngine
from app.agents.predictive_intelligence.supplier_prediction_engine import SupplierPredictionEngine
from app.agents.predictive_intelligence.promotion_prediction_engine import PromotionPredictionEngine
from app.agents.predictive_intelligence.expiry_prediction_engine import ExpiryPredictionEngine
from app.agents.predictive_intelligence.financial_prediction_engine import FinancialPredictionEngine
from app.agents.predictive_intelligence.warehouse_prediction_engine import WarehousePredictionEngine
from app.agents.predictive_intelligence.statistics_engine import StatisticsEngine

logger = logging.getLogger("predictive_intelligence_service")

class PredictiveIntelligenceService:
    """Orchestrates runs across all prediction engines and records performance metrics."""

    @classmethod
    def run_full_predictive_sweep(cls, db: Session) -> dict:
        start_time = time.time()
        run_id = f"RUN_{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}_{str(uuid.uuid4())[:8]}"
        
        predictions_count = 0
        engines_run = []

        try:
            logger.info(f"Starting full predictive sweep with Run ID: {run_id}")

            # 1. Demand Forecasts
            try:
                demand_count = DemandForecastEngine.run_forecasts(db)
                predictions_count += demand_count
                engines_run.append("demand")
                logger.info(f"Demand forecast generated: {demand_count} predictions.")
            except Exception as e:
                logger.error(f"Error in Demand Forecast Engine: {e}", exc_info=True)

            # 2. Inventory Predictions
            try:
                inventory_count = InventoryPredictionEngine.run_predictions(db)
                predictions_count += inventory_count
                engines_run.append("inventory")
                logger.info(f"Inventory predictions generated: {inventory_count} predictions.")
            except Exception as e:
                logger.error(f"Error in Inventory Prediction Engine: {e}", exc_info=True)

            # 3. Supplier Performance Predictions
            try:
                supplier_count = SupplierPredictionEngine.run_predictions(db)
                predictions_count += supplier_count
                engines_run.append("supplier")
                logger.info(f"Supplier predictions generated: {supplier_count} predictions.")
            except Exception as e:
                logger.error(f"Error in Supplier Prediction Engine: {e}", exc_info=True)

            # 4. Promotion ROI Forecasts
            try:
                promotion_count = PromotionPredictionEngine.run_predictions(db)
                predictions_count += promotion_count
                engines_run.append("promotion")
                logger.info(f"Promotion predictions generated: {promotion_count} predictions.")
            except Exception as e:
                logger.error(f"Error in Promotion Prediction Engine: {e}", exc_info=True)

            # 5. Expiry & Disposal Predictions
            try:
                expiry_count = ExpiryPredictionEngine.run_predictions(db)
                predictions_count += expiry_count
                engines_run.append("expiry")
                logger.info(f"Expiry predictions generated: {expiry_count} predictions.")
            except Exception as e:
                logger.error(f"Error in Expiry Prediction Engine: {e}", exc_info=True)

            # 6. Financial Forecasts
            try:
                financial_count = FinancialPredictionEngine.run_predictions(db)
                predictions_count += financial_count
                engines_run.append("financial")
                logger.info(f"Financial predictions generated: {financial_count} predictions.")
            except Exception as e:
                logger.error(f"Error in Financial Prediction Engine: {e}", exc_info=True)

            # 7. Warehouse Utilization Predictions
            try:
                warehouse_count = WarehousePredictionEngine.run_predictions(db)
                predictions_count += warehouse_count
                engines_run.append("warehouse")
                logger.info(f"Warehouse predictions generated: {warehouse_count} predictions.")
            except Exception as e:
                logger.error(f"Error in Warehouse Prediction Engine: {e}", exc_info=True)

            # 8. Calculate Statistics & Map Accuracy Scores
            try:
                StatisticsEngine.calculate_statistics(db)
                logger.info("Prediction accuracy statistics calculated and updated.")
            except Exception as e:
                logger.error(f"Error in Statistics calculation: {e}", exc_info=True)

            # Record run history
            end_time = time.time()
            execution_time_ms = int((end_time - start_time) * 1000)

            history = PredictionHistory(
                run_id=run_id,
                engine_name="unified_predictive_intelligence",
                predictions_generated=predictions_count,
                execution_time_ms=execution_time_ms
            )
            db.add(history)
            db.commit()

            return {
                "status": "success",
                "run_id": run_id,
                "predictions_generated": predictions_count,
                "execution_time_ms": execution_time_ms,
                "engines_run": engines_run
            }

        except Exception as e:
            db.rollback()
            logger.error(f"Predictive intelligence sweep failed: {e}", exc_info=True)
            return {
                "status": "error",
                "message": str(e)
            }
