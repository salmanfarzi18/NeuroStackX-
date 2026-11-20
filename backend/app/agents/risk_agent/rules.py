class RiskRules:
    @staticmethod
    def assess_stockout_risk(current_stock: int, forecast_7d: int) -> dict:
        """Assesses stockout risk based on stock vs 7-day demand."""
        if current_stock <= 0 or current_stock < forecast_7d * 0.5:
            return {"risk_score": 0.95, "risk_level": "Critical"}
        elif current_stock < forecast_7d:
            return {"risk_score": 0.75, "risk_level": "High"}
        elif current_stock < forecast_7d * 1.5:
            return {"risk_score": 0.45, "risk_level": "Medium"}
        else:
            return {"risk_score": 0.15, "risk_level": "Low"}

    @staticmethod
    def assess_overstock_risk(current_stock: int, forecast_30d: int) -> dict:
        """Assesses overstock risk based on stock vs 30-day demand."""
        if forecast_30d <= 0:
            if current_stock > 50:
                return {"risk_score": 0.85, "risk_level": "High"}
            return {"risk_score": 0.30, "risk_level": "Low"}
        ratio = current_stock / forecast_30d
        if ratio > 3.0:
            return {"risk_score": 0.90, "risk_level": "Critical"}
        elif ratio > 2.0:
            return {"risk_score": 0.70, "risk_level": "High"}
        elif ratio > 1.5:
            return {"risk_score": 0.40, "risk_level": "Medium"}
        else:
            return {"risk_score": 0.10, "risk_level": "Low"}

    @staticmethod
    def assess_supplier_delay_risk(supplier_reliability: float = 0.85) -> dict:
        """Assesses supplier delay risk based on reliability percentage."""
        if supplier_reliability < 0.60:
            return {"risk_score": 0.90, "risk_level": "Critical"}
        elif supplier_reliability < 0.75:
            return {"risk_score": 0.65, "risk_level": "High"}
        elif supplier_reliability < 0.90:
            return {"risk_score": 0.35, "risk_level": "Medium"}
        else:
            return {"risk_score": 0.10, "risk_level": "Low"}

    @staticmethod
    def generate_mitigation(risk_type: str, risk_level: str, product_name: str) -> str:
        """Generates a mitigation plan text."""
        plans = {
            ("stockout", "Critical"): f"Immediate emergency procurement for {product_name}. Activate backup supplier.",
            ("stockout", "High"): f"Accelerate pending orders for {product_name}. Review lead times.",
            ("stockout", "Medium"): f"Monitor {product_name} stock daily. Prepare reorder.",
            ("stockout", "Low"): f"No immediate action. {product_name} stock levels healthy.",
            ("overstock", "Critical"): f"Launch clearance sale for {product_name}. Reduce future orders immediately.",
            ("overstock", "High"): f"Implement discount campaign for {product_name}. Pause upcoming orders.",
            ("overstock", "Medium"): f"Consider bundle promotions for {product_name}.",
            ("overstock", "Low"): f"Stock levels normal for {product_name}.",
            ("supplier_delay", "Critical"): f"Switch to backup supplier for {product_name} immediately.",
            ("supplier_delay", "High"): f"Negotiate expedited shipping for {product_name} orders.",
            ("supplier_delay", "Medium"): f"Monitor supplier performance for {product_name}.",
            ("supplier_delay", "Low"): f"Supplier reliability is strong for {product_name}."
        }
        return plans.get((risk_type, risk_level), f"Review operational status for {product_name}.")
