import os
import json
import numpy as np
from datetime import datetime
from sqlalchemy.orm import Session
from app.agents.demand_agent.feature_engineering import build_features_for_product
from app.agents.demand_agent.forecasting import ForecastingEngine
from app.agents.demand_agent.utils import logger

MODELS_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "models")

class DemandPredictor:
    def __init__(self, db: Session):
        self.db = db
        self.models = {}
        self.metadata = {}

    def ensure_models_loaded(self):
        """Loads models for 7d, 14d, and 30d. Trains them if they don't exist."""
        horizons = [7, 14, 30]
        meta_path = os.path.join(MODELS_DIR, "model_metadata.json")
        
        # If metadata or any model binary is missing, trigger retraining
        needs_training = not os.path.exists(meta_path)
        for h in horizons:
            model_path = os.path.join(MODELS_DIR, f"model_{h}d.pkl")
            if not os.path.exists(model_path):
                needs_training = True
                
        if needs_training:
            logger.info("Model files are missing or stale. Triggering retraining sequence...")
            from app.agents.demand_agent.trainer import ModelTrainer
            trainer = ModelTrainer(self.db)
            self.metadata = trainer.train_all_models()
        else:
            with open(meta_path, "r") as f:
                self.metadata = json.load(f)
                
        # Load the models
        for h in horizons:
            model_path = os.path.join(MODELS_DIR, f"model_{h}d.pkl")
            engine = ForecastingEngine(h)
            engine.load(model_path)
            self.models[h] = engine

    def predict_product_demand(self, product_id: int) -> dict:
        """
        Executes prediction for a product for 7, 14, and 30 day horizons.
        Returns forecasts and confidence scores.
        """
        self.ensure_models_loaded()
        
        # Build features for current timestamp
        features = build_features_for_product(self.db, product_id, datetime.utcnow())
        
        feature_keys = [
            "price", "current_stock", "reorder_point",
            "sales_last_7d", "sales_last_14d", "sales_last_30d",
            "rolling_mean_7d", "rolling_mean_30d", "growth_rate",
            "velocity_class", "sales_frequency", "day_of_week",
            "day_of_month", "month"
        ]
        X = np.array([features[k] for k in feature_keys]).reshape(1, -1)
        
        forecast_7d = int(np.round(self.models[7].predict(X)[0]))
        forecast_14d = int(np.round(self.models[14].predict(X)[0]))
        forecast_30d = int(np.round(self.models[30].predict(X)[0]))
        
        # Confidence score derived from training validation MAPE
        meta_7d = self.metadata.get("horizons", {}).get("7d", {})
        confidence = float(meta_7d.get("confidence_score", 0.92))
        
        return {
            "forecast_7d": forecast_7d,
            "forecast_14d": forecast_14d,
            "forecast_30d": forecast_30d,
            "confidence_score": confidence,
            "growth_rate": features["growth_rate"]
        }
