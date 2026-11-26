from sqlalchemy.orm import Session

class SimulationEngine:
    def __init__(self, db: Session):
        self.db = db

    def run_simulation(self, scenario: str) -> dict:
        scenario_upper = scenario.upper().replace(' ', '_')
        
        if scenario_upper == "DEMAND_DOUBLES":
            return {
                "scenario": scenario,
                "business_impact": "Sales revenue increases by 45%, but stock-outs rise by 25% without rapid procurement overrides.",
                "cost_impact": 15000.0,
                "space_impact": -25.0,
                "operational_impact": "High picking congestion near FAST_MOVING dispatch zones."
            }
        elif scenario_upper == "SUPPLIER_DELAY":
            return {
                "scenario": scenario,
                "business_impact": "Production supply gap of 15 days, critical risk level increases on grain categories.",
                "cost_impact": -5500.0,
                "space_impact": -10.0,
                "operational_impact": "Low utilization across receiving bays. Excess empty rack warnings."
            }
        elif scenario_upper == "RACK_FAILURE":
            return {
                "scenario": scenario,
                "business_impact": "Rack structural damage flags safety incidents. 85 units must be relocated immediately.",
                "cost_impact": -2000.0,
                "space_impact": 15.0,
                "operational_impact": "Complete shutdown of Rack zone, picker path re-routed."
            }
        elif scenario_upper == "PROMOTION_SUCCESS":
            return {
                "scenario": scenario,
                "business_impact": "Clearance campaigns sell out expiring batches within 7 days, saving INR 5,200 in waste losses.",
                "cost_impact": 5200.0,
                "space_impact": -15.0,
                "operational_impact": "High retrieval volume from Promotion zone. Expiring inventory cleared."
            }
        elif scenario_upper == "MASS_EXPIRY_EVENT":
            return {
                "scenario": scenario,
                "business_impact": "Loss of entire inventory in critical temperature zone. INR 12,500 write-off expected.",
                "cost_impact": -12500.0,
                "space_impact": -30.0,
                "operational_impact": "Disposal operations active. Quarantine zone utilization at 100%."
            }
        elif scenario_upper == "INVENTORY_SHRINKAGE":
            return {
                "scenario": scenario,
                "business_impact": "Discrepancy of 15% found between DB counts and vision audits, indicating possible shrinkage or theft.",
                "cost_impact": -4500.0,
                "space_impact": 0.0,
                "operational_impact": "Audits frequency doubled. Security logs triggered."
            }
        else:
            return {
                "scenario": scenario,
                "business_impact": "Standard operational load maintains general system bounds.",
                "cost_impact": 0.0,
                "space_impact": 0.0,
                "operational_impact": "Normal operations."
            }
        
