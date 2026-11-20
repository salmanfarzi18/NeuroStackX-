import os
import json
import numpy as np
from datetime import datetime, timedelta
from sqlalchemy.orm import Session
from app.models import models
from app.agents.demand_agent.feature_engineering import build_features_for_product, get_product_sales_series
from app.agents.demand_agent.forecasting import ForecastingEngine
from app.agents.demand_agent.utils import logger, calculate_mae, calculate_rmse, calculate_mape

MODELS_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "models")

class ModelTrainer:
    def __init__(self, db: Session):
        self.db = db

    def prepare_training_data(self, horizon_days: int):
        """
        Rolls back history day-by-day for each product to create training samples.
        Target is the sum of sales in the future horizon window.
        """
        X = []
        y = []
        
        products = self.db.query(models.Product).all()
        today = datetime.utcnow()
        
        logger.info(f"Preparing training data for {horizon_days}-day horizon...")
        
        for prod in products:
            # Get historical daily sales series for 180 days
            series = get_product_sales_series(self.db, prod.id, today, lookback_days=180)
            if len(series) < 60:
                continue # Insufficient data
                
            # Loop historical cutoff dates
            # We start after 45 days (to have enough history for 30-day averages)
            # We end before horizon_days (so we have actual future sales to compare)
            for days_ago in range(horizon_days + 2, 120):
                cutoff_date = today - timedelta(days=days_ago)
                
                # Build features up to cutoff_date
                try:
                    features = build_features_for_product(self.db, prod.id, cutoff_date)
                except Exception as e:
                    continue
                
                # Target: sum of sales from cutoff_date + 1 to cutoff_date + horizon_days
                future_start = cutoff_date + timedelta(days=1)
                future_end = cutoff_date + timedelta(days=horizon_days)
                
                # Sum the quantities in that window
                # Get the sales series for that future window
                future_sales = self.db.query(models.Sale.quantity).filter(
                    models.Sale.product_id == prod.id,
                    models.Sale.sale_date >= future_start,
                    models.Sale.sale_date <= future_end
                ).all()
                
                target_quantity = sum(float(s[0]) for s in future_sales)
                
                # Convert features dict to flat list of values in consistent order
                feature_keys = [
                    "price", "current_stock", "reorder_point",
                    "sales_last_7d", "sales_last_14d", "sales_last_30d",
                    "rolling_mean_7d", "rolling_mean_30d", "growth_rate",
                    "velocity_class", "sales_frequency", "day_of_week",
                    "day_of_month", "month"
                ]
                
                X.append([features[k] for k in feature_keys])
                y.append(target_quantity)
                
        return np.array(X), np.array(y)

    def train_all_models(self):
        """Trains and saves models for 7d, 14d, and 30d horizons."""
        os.makedirs(MODELS_DIR, exist_ok=True)
        horizons = [7, 14, 30]
        metadata = {
            "training_date": datetime.utcnow().isoformat(),
            "model_version": "3.0.0",
            "feature_set": [
                "price", "current_stock", "reorder_point",
                "sales_last_7d", "sales_last_14d", "sales_last_30d",
                "rolling_mean_7d", "rolling_mean_30d", "growth_rate",
                "velocity_class", "sales_frequency", "day_of_week",
                "day_of_month", "month"
            ],
            "horizons": {}
        }
        
        for h in horizons:
            X, y = self.prepare_training_data(h)
            if len(X) < 10:
                logger.warning(f"Insufficient training samples for {h}-day horizon: {len(X)}. Skipping model training for this horizon.")
                metadata["horizons"][f"{h}d"] = {
                    "model_type": "skipped",
                    "dataset_size": len(X),
                    "error": "Insufficient historical data for training"
                }
                continue
            
            # Train / Validation Split (80/20)
            split_idx = int(len(X) * 0.8)
            X_train, X_val = X[:split_idx], X[split_idx:]
            y_train, y_val = y[:split_idx], y[split_idx:]
            
            # Train model
            engine = ForecastingEngine(h)
            engine.train(X_train, y_train)
            
            # Evaluate on validation
            y_pred = engine.predict(X_val)
            mae = calculate_mae(y_val, y_pred)
            rmse = calculate_rmse(y_val, y_pred)
            mape = calculate_mape(y_val, y_pred)
            
            logger.info(f"Evaluation for {h}-day horizon -> MAE: {mae:.2f}, RMSE: {rmse:.2f}, MAPE: {mape * 100:.1f}%")
            
            # Save model
            model_path = os.path.join(MODELS_DIR, f"model_{h}d.pkl")
            engine.save(model_path)
            
            # Metadata log
            metadata["horizons"][f"{h}d"] = {
                "model_type": engine.model_type,
                "dataset_size": len(X),
                "mae": mae,
                "rmse": rmse,
                "mape": mape,
                "confidence_score": max(0.5, min(0.99, 1.0 - mape)) # 1 - MAPE bounded
            }
            
        # Write metadata JSON
        meta_path = os.path.join(MODELS_DIR, "model_metadata.json")
        with open(meta_path, "w") as f:
            json.dump(metadata, f, indent=4)
        logger.info("Retraining sequence complete. Metadata catalog updated.")
        return metadata
