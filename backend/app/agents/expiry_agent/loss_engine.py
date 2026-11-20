def calculate_estimated_loss(remaining_quantity: int, unit_cost: float) -> float:
    """
    Calculate the estimated loss if the product expires.
    """
    return float(remaining_quantity * unit_cost)
