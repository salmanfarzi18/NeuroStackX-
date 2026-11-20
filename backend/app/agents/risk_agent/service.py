from sqlalchemy.orm import Session
from datetime import datetime
from app.models.models import Product, Inventory, Recommendation, RiskAssessment
from app.agents.risk_agent.analyzer import RiskAnalyzer
from app.agents.risk_agent.utils import logger
from app.agents.orchestrator.collaboration import log_collaboration

class RiskAgentService:
    def __init__(self, db: Session):
        self.db = db

    def run_for_product(self, product_id: int, demand_summary: dict = None, inventory_rec: dict = None) -> list:
        """Runs risk detection for a single product. Returns list of risk assessments."""
        product = self.db.query(Product).filter(Product.id == product_id).first()
        if not product:
            return []

        inv = self.db.query(Inventory).filter(Inventory.product_id == product_id).first()
        current_stock = inv.quantity_on_hand if inv else 0

        if demand_summary:
            forecast_7d = demand_summary["forecast_7_day"]
            forecast_30d = demand_summary["forecast_30_day"]
        else:
            forecast_7d = 50
            forecast_30d = 150

        # Log collaboration: demand agent + inventory agent -> risk agent
        log_collaboration(
            db=self.db,
            source_agent="demand_agent",
            target_agent="risk_agent",
            product_id=product_id,
            shared_data={"forecast_7d": forecast_7d, "forecast_30d": forecast_30d, "current_stock": current_stock},
            reason=f"Demand forecast and stock levels shared for risk evaluation."
        )

        if inventory_rec:
            log_collaboration(
                db=self.db,
                source_agent="inventory_agent",
                target_agent="risk_agent",
                product_id=product_id,
                shared_data={"inventory_health_score": inventory_rec.get("inventory_health_score", 100)},
                reason=f"Inventory health score shared for combined risk analysis."
            )

        # Deterministic supplier reliability based on supplier_id (to maintain variance but avoid randomness)
        import hashlib
        supplier_id = product.supplier_id if product.supplier_id else 1
        hash_val = int(hashlib.md5(str(supplier_id).encode()).hexdigest()[:8], 16)
        normalized = hash_val / 0xFFFFFFFF
        supplier_reliability = round(0.60 + (normalized * 0.38), 2)
        
        risks = RiskAnalyzer.analyze(current_stock, forecast_7d, forecast_30d, product.name, supplier_reliability)
        confidence = 0.85

        # Clear old assessments
        self.db.query(RiskAssessment).filter(RiskAssessment.product_id == product_id).delete()
        self.db.query(Recommendation).filter(
            Recommendation.product_id == product_id,
            Recommendation.agent_id == "risk_agent"
        ).delete()

        results = []
        for risk in risks:
            # Save to RiskAssessments table
            ra = RiskAssessment(
                product_id=product_id,
                risk_type=risk["risk_type"],
                risk_level=risk["risk_level"],
                risk_score=risk["risk_score"],
                mitigation_plan=risk["mitigation_plan"],
                confidence_score=confidence,
                created_at=datetime.utcnow()
            )
            self.db.add(ra)

            # Only write unified recommendation for Medium+ risks
            if risk["risk_level"] in ["Critical", "High", "Medium"]:
                priority_map = {"Critical": "Critical", "High": "High", "Medium": "Medium"}
                unified_rec = Recommendation(
                    product_id=product_id,
                    type=f"risk_{risk['risk_type']}",
                    title=f"{risk['risk_type'].replace('_', ' ').title()} Risk: {product.name}",
                    description=risk["mitigation_plan"],
                    action_status="pending",
                    impact_score=risk["risk_score"],
                    confidence_score=confidence,
                    priority=priority_map[risk["risk_level"]],
                    agent_id="risk_agent",
                    created_at=datetime.utcnow()
                )
                self.db.add(unified_rec)

            results.append({
                "agent_name": "risk_agent",
                "product_id": product_id,
                "recommendation": risk["mitigation_plan"],
                "confidence_score": confidence,
                "priority": risk["risk_level"],
                "generated_at": datetime.utcnow().isoformat(),
                **risk
            })

        self.db.commit()
        logger.info(f"Risk Detection complete for product {product_id}: {len(risks)} risks assessed.")
        return results
