import os
import logging
import numpy as np

# Ensure logs directory exists
os.makedirs("logs", exist_ok=True)

# Configure logger
logger = logging.getLogger("demand_agent")
logger.setLevel(logging.INFO)

# File handler for logs
file_handler = logging.FileHandler("logs/demand_agent.log", encoding="utf-8")
formatter = logging.Formatter("[%(asctime)s] %(levelname)s [%(name)s]: %(message)s")
file_handler.setFormatter(formatter)
logger.addHandler(file_handler)

# Console handler for terminal visibility
console_handler = logging.StreamHandler()
console_handler.setFormatter(formatter)
logger.addHandler(console_handler)

def calculate_mae(y_true, y_pred):
    """Calculates Mean Absolute Error"""
    return float(np.mean(np.abs(np.array(y_true) - np.array(y_pred))))

def calculate_rmse(y_true, y_pred):
    """Calculates Root Mean Square Error"""
    return float(np.sqrt(np.mean((np.array(y_true) - np.array(y_pred)) ** 2)))

def calculate_mape(y_true, y_pred):
    """Calculates Mean Absolute Percentage Error (with safe division)"""
    y_true = np.array(y_true)
    y_pred = np.array(y_pred)
    # Avoid division by zero
    mask = y_true != 0
    if not np.any(mask):
        return 0.0
    return float(np.mean(np.abs((y_true[mask] - y_pred[mask]) / y_true[mask])))
