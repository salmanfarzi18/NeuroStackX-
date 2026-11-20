import numpy as np
import pickle
import os
from app.agents.demand_agent.utils import logger

try:
    import xgboost as xgb
    XGBOOST_AVAILABLE = True
except ImportError:
    XGBOOST_AVAILABLE = False

from sklearn.ensemble import RandomForestRegressor

class ForecastingEngine:
    def __init__(self, horizon_days: int):
        self.horizon_days = horizon_days
        self.model = None
        self.model_type = None

    def train(self, X, y):
        """
        Trains a regressor to forecast sales demand. Uses XGBoost if available,
        otherwise falls back to RandomForestRegressor.
        """
        X = np.array(X)
        y = np.array(y)
        
        if XGBOOST_AVAILABLE:
            try:
                logger.info(f"Initiating XGBoost training for horizon: {self.horizon_days} days...")
                self.model = xgb.XGBRegressor(
                    n_estimators=80,
                    learning_rate=0.08,
                    max_depth=4,
                    random_state=42,
                    n_jobs=-1
                )
                self.model.fit(X, y)
                self.model_type = "xgboost"
                logger.info(f"XGBoost model trained successfully for {self.horizon_days}-day horizon.")
                return
            except Exception as e:
                logger.warning(f"XGBoost training failed, falling back to RandomForest. Error: {e}")
                
        # Fallback
        logger.info(f"Initiating RandomForest training for horizon: {self.horizon_days} days...")
        self.model = RandomForestRegressor(
            n_estimators=100,
            max_depth=5,
            random_state=42,
            n_jobs=-1
        )
        self.model.fit(X, y)
        self.model_type = "random_forest"
        logger.info(f"RandomForest model trained successfully for {self.horizon_days}-day horizon.")

    def predict(self, X):
        """Generates predictions and clips negative values to 0."""
        if self.model is None:
            raise ValueError("Model is not trained or loaded yet.")
        
        X = np.array(X)
        # Ensure 2D shape for single prediction
        if X.ndim == 1:
            X = X.reshape(1, -1)
            
        preds = self.model.predict(X)
        return np.clip(preds, 0, None)

    def save(self, filepath: str):
        """Serializes the model engine to a pickle file."""
        os.makedirs(os.path.dirname(filepath), exist_ok=True)
        with open(filepath, "wb") as f:
            pickle.dump({
                "model": self.model,
                "model_type": self.model_type,
                "horizon_days": self.horizon_days
            }, f)
        logger.info(f"Model saved successfully to {filepath}")

    def load(self, filepath: str):
        """Loads a serialized model engine from a pickle file."""
        if not os.path.exists(filepath):
            raise FileNotFoundError(f"Model file not found at {filepath}")
            
        with open(filepath, "rb") as f:
            data = pickle.load(f)
            self.model = data["model"]
            self.model_type = data["model_type"]
            self.horizon_days = data["horizon_days"]
        logger.info(f"Model loaded successfully from {filepath} (Type: {self.model_type})")
