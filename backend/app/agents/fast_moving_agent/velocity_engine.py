class VelocityEngine:
    """
    Measures sales speed.
    Velocity = Units Sold / Days
    """

    @staticmethod
    def calculate_velocity(units_sold: int, days: int) -> float:
        if days <= 0:
            return float(units_sold)
        return round(units_sold / days, 2)
