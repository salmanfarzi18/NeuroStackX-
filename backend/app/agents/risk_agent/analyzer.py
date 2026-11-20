from app.agents.risk_agent.rules import RiskRules

class RiskAnalyzer:
    @staticmethod
    def analyze(current_stock: int, forecast_7d: int, forecast_30d: int, product_name: str, supplier_reliability: float = 0.85) -> list:
        """Runs all risk assessments for a product. Returns a list of risk findings."""
        risks = []

        # 1. Stockout Risk
        stockout = RiskRules.assess_stockout_risk(current_stock, forecast_7d)
        stockout["risk_type"] = "stockout"
        stockout["mitigation_plan"] = RiskRules.generate_mitigation("stockout", stockout["risk_level"], product_name)
        risks.append(stockout)

        # 2. Overstock Risk
        overstock = RiskRules.assess_overstock_risk(current_stock, forecast_30d)
        overstock["risk_type"] = "overstock"
        overstock["mitigation_plan"] = RiskRules.generate_mitigation("overstock", overstock["risk_level"], product_name)
        risks.append(overstock)

        # 3. Supplier Delay Risk
        supplier_delay = RiskRules.assess_supplier_delay_risk(supplier_reliability)
        supplier_delay["risk_type"] = "supplier_delay"
        supplier_delay["mitigation_plan"] = RiskRules.generate_mitigation("supplier_delay", supplier_delay["risk_level"], product_name)
        risks.append(supplier_delay)

        return risks
