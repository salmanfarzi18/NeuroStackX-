import logging
import pandas as pd
from datetime import datetime, timedelta
from sqlalchemy.orm import Session
from app.models.models import Product, Sale, PredictionResult
from app.agents.predictive_intelligence.utils import calculate_linear_regression, exponential_smoothing
from app.agents.predictive_intelligence.confidence_engine import ConfidenceEngine
from app.agents.predictive_intelligence.explainability_engine import ExplainabilityEngine

logger = logging.getLogger("forecast_engine")

class DemandForecastEngine:
    """Predicts future consumer product demand for various time horizons."""

    @classmethod
    def run_forecasts(cls, db: Session) -> int:
        """Runs demand forecasting for all products in the database and saves results."""
        products = db.query(Product).all()
        predictions_created = 0
        now = datetime.utcnow()

        for p in products:
            try:
                # 1. Fetch sales history
                sales = db.query(Sale).filter(Sale.product_id == p.id).order_by(Sale.sale_date.asc()).all()
                
                # Default baseline values if no history exists
                daily_baseline = 5.0
                growth_trend = 0.0
                history_depth = len(sales)
                
                # Convert sales to daily timeseries
                if history_depth > 0:
                    df_sales = pd.DataFrame([{
                        "date": s.sale_date.date(),
                        "qty": s.quantity
                    } for s in sales])
                    
                    df_daily = df_sales.groupby("date").sum().reset_index()
                    
                    # Ensure daily sequence
                    df_daily = df_daily.sort_values("date")
                    y = df_daily["qty"].tolist()
                    x = list(range(len(y)))

                    if len(y) >= 3:
                        # Linear regression on sales over time
                        slope, intercept = calculate_linear_regression(x, y)
                        daily_baseline = max(0.1, intercept + slope * len(x))
                        growth_trend = slope
                        
                        # Apply exponential smoothing as a weight
                        smoothed = exponential_smoothing(y, alpha=0.3)
                        daily_baseline = (daily_baseline + smoothed[-1]) / 2.0
                    else:
                        daily_baseline = sum(y) / len(y)

                # 2. Predict horizons: Tomorrow, 7 Days, 30 Days, 90 Days (Quarter), 120 Days (Season)
                # Tomorrow
                tomorrow_val = max(1.0, daily_baseline + growth_trend)
                # 7 Days
                d7_val = sum(max(1.0, daily_baseline + growth_trend * t) for t in range(1, 8))
                # 30 Days
                d30_val = sum(max(1.0, daily_baseline + growth_trend * t) for t in range(1, 31))
                # 90 Days (Quarter)
                d90_val = sum(max(1.0, daily_baseline + growth_trend * t) for t in range(1, 91))
                # 120 Days (Season)
                d120_val = sum(max(1.0, daily_baseline + growth_trend * t) for t in range(1, 121))

                horizons = {
                    "TOMORROW": (now + timedelta(days=1), tomorrow_val),
                    "7_DAYS": (now + timedelta(days=7), d7_val),
                    "30_DAYS": (now + timedelta(days=30), d30_val),
                    "QUARTER": (now + timedelta(days=90), d90_val),
                    "SEASON": (now + timedelta(days=120), d120_val)
                }

                # Calculate confidence and explainability
                # Variance penalty based on growth slope
                variance = abs(growth_trend)
                confidence, risk, reliability = ConfidenceEngine.calculate_confidence(history_depth, variance)

                for horizon_name, (target_date, val) in horizons.items():
                    # Format prediction description
                    factors = {
                        "sample_count": history_depth,
                        "baseline": daily_baseline,
                        "slope": growth_trend,
                        "horizon": horizon_name,
                        "reliability_notes": reliability
                    }
                    
                    explanation = ExplainabilityEngine.generate_explanation(
                        prediction_type="DEMAND",
                        target_entity=p.sku,
                        predicted_value=val,
                        confidence=confidence,
                        influencing_factors=factors,
                        related_agents=["Demand Agent", "Inventory Agent"]
                    )

                    # Check if previous prediction exists for same type/entity/date
                    # Note: We delete older predictions of the same type/entity/date to prevent bloat
                    db.query(PredictionResult).filter(
                        PredictionResult.prediction_type == f"DEMAND_{horizon_name}",
                        PredictionResult.target_entity_id == p.sku
                    ).delete()

                    pred = PredictionResult(
                        prediction_type=f"DEMAND_{horizon_name}",
                        target_entity_id=p.sku,
                        prediction_date=target_date,
                        predicted_value=round(val, 2),
                        confidence_score=confidence,
                        risk_level=risk,
                        explainability=explanation
                    )
                    db.add(pred)
                    predictions_created += 1

                db.commit()
            except Exception as e:
                db.rollback()
                logger.error(f"Error forecasting demand for product {p.sku}: {e}", exc_info=True)

        return predictions_created
