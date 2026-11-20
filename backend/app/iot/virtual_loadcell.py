import random
from sqlalchemy.orm import Session
from app.models.models import Product, Inventory

class VirtualLoadCellHX711:
    """Simulates an HX711 Load Cell sensor, calculating rack weight based on database inventory."""

    def __init__(self, device_id: str, rack_code: str):
        self.device_id = device_id
        self.rack_code = rack_code
        self.tare_weight = 150.0  # Base empty weight of the rack structure itself (kg)
        self.failure_rate = 0.01  # 1% chance of misread

    def read_weight(self, db: Session) -> float:
        """Reads shelf weight. Calculates sum of products weight + tare weight."""
        if random.random() < self.failure_rate:
            raise IOError(f"Load Cell {self.device_id} calibration or read failure.")

        # Query products in the database mapped to this rack
        # Product.rack_location might look like "Rack A" or "RACK-A1".
        # We perform a flexible query.
        try:
            products = db.query(Product).filter(
                (Product.rack_location.ilike(f"%{self.rack_code}%")) |
                (Product.rack_location.ilike(f"%{self.rack_code.replace('-', ' ')}%"))
            ).all()

            product_weight = 0.0
            if products:
                for p in products:
                    inv = db.query(Inventory).filter(Inventory.product_id == p.id).first()
                    qty = inv.quantity_on_hand if inv else 0
                    # Estimate item unit weight based on product category or ID to keep it deterministic
                    # Let's say weight is between 0.5kg and 5kg based on product id
                    unit_weight = 0.5 + (p.id % 10) * 0.5 
                    product_weight += qty * unit_weight
            else:
                # Fallback to simulated dummy weight if no products exist in database for this rack
                # Standard active weight simulation
                product_weight = 120.0 + random.uniform(-5.0, 5.0)

            total_weight = self.tare_weight + product_weight
            return round(total_weight, 2)
        except Exception as e:
            # Database failure or other issue, return simulated weight
            return round(self.tare_weight + 200.0 + random.uniform(-10.0, 10.0), 2)
