import math
from typing import List

def calculate_linear_regression(x: List[float], y: List[float]) -> tuple[float, float]:
    """Calculates slope and intercept for a simple linear regression y = ax + b."""
    n = len(x)
    if n == 0 or n != len(y):
        return 0.0, 0.0

    sum_x = sum(x)
    sum_y = sum(y)
    sum_xx = sum(val * val for val in x)
    sum_xy = sum(xv * yv for xv, yv in zip(x, y))

    denominator = (n * sum_xx - sum_x * sum_x)
    if denominator == 0:
        # Avoid division by zero
        return 0.0, sum_y / n

    slope = (n * sum_xy - sum_x * sum_y) / denominator
    intercept = (sum_y - slope * sum_x) / n

    return slope, intercept

def exponential_smoothing(series: List[float], alpha: float = 0.3) -> List[float]:
    """Calculates single exponential smoothing for a time series."""
    if not series:
        return []
    result = [series[0]]
    for n in range(1, len(series)):
        smoothed = alpha * series[n] + (1 - alpha) * result[n-1]
        result.append(smoothed)
    return result

def calculate_mape(actual: List[float], predicted: List[float]) -> float:
    """Calculates Mean Absolute Percentage Error (MAPE)."""
    n = len(actual)
    if n == 0 or n != len(predicted):
        return 0.0

    total_error = 0.0
    valid_points = 0
    for act, pred in zip(actual, predicted):
        if act != 0:
            total_error += abs((act - pred) / act)
            valid_points += 1
            
    if valid_points == 0:
        return 0.0
    return (total_error / valid_points) * 100.0

def calculate_rmse(actual: List[float], predicted: List[float]) -> float:
    """Calculates Root Mean Squared Error (RMSE)."""
    n = len(actual)
    if n == 0 or n != len(predicted):
        return 0.0

    squared_errors = sum((act - pred) ** 2 for act, pred in zip(actual, predicted))
    return math.sqrt(squared_errors / n)
