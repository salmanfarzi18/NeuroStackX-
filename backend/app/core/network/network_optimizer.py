import logging
from datetime import datetime
from sqlalchemy import func
from sqlalchemy.orm import Session
from app.models.models import (
    Warehouse, WarehouseRack, WarehouseOptimizationResult, ProductBatch, ExpiryAssessment,
    PromotionCampaign, Inventory, Product
)

logger = logging.getLogger("network_optimizer")

class NetworkOptimizer:
    """Calculates Spatial occupancy, transit cost, and allocation optimizations across the network."""

    @classmethod
    def optimize_network(cls, db: Session) -> list[dict]:
        """Runs the multi-warehouse optimization sweep and saves results."""
        try:
            # Clear old optimization results
            db.query(WarehouseOptimizationResult).delete()
            
            warehouses = db.query(Warehouse).filter(Warehouse.status == "Active").all()
            recommendations = []

            # 1. Spatial Occupancy Optimization
            for w in warehouses:
                # Calculate overall rack occupancy
                total_capacity = db.query(func.sum(WarehouseRack.capacity)).filter(
                    WarehouseRack.warehouse_id == w.id
                ).scalar() or 1000
                
                total_utilization = db.query(func.sum(WarehouseRack.current_utilization)).filter(
                    WarehouseRack.warehouse_id == w.id
                ).scalar() or 0
                
                util_pct = (total_utilization / total_capacity) * 100.0 if total_capacity > 0 else 0.0

                if util_pct > 80.0:
                    rec_text = f"Warehouse {w.name} is congested at {util_pct:.1f}% rack capacity. Relocate slow-moving items to underutilized warehouses."
                    savings = 450.0 # Heuristic cost savings
                elif util_pct < 30.0:
                    rec_text = f"Warehouse {w.name} is underutilized at {util_pct:.1f}%. Consolidate incoming shipments here to lower network holding costs."
                    savings = 300.0
                else:
                    rec_text = f"Warehouse {w.name} spatial distribution is optimal ({util_pct:.1f}% rack utilization)."
                    savings = 0.0

                opt_res = WarehouseOptimizationResult(
                    timestamp=datetime.utcnow(),
                    warehouse_id=w.id,
                    optimization_type="Capacity Utilization",
                    recommendation=rec_text,
                    savings_impact=savings
                )
                db.add(opt_res)
                recommendations.append({
                    "warehouse_id": w.id,
                    "warehouse_name": w.name,
                    "type": "Capacity Utilization",
                    "recommendation": rec_text,
                    "savings_impact": savings
                })

            # 2. Expiry Risk Optimization
            # Find high-risk expiring batches and suggest moving them to a warehouse with high velocity
            high_risk_expiries = db.query(ExpiryAssessment).filter(
                ExpiryAssessment.risk_level == "HIGH",
                ExpiryAssessment.status == "ACTIVE"
            ).limit(10).all()

            for exp in high_risk_expiries:
                # Find a warehouse with high sales velocity (for now, default to Chennai ID 1 if not already there)
                # Suggest transfer to prevent expiration loss
                source_rack = db.query(WarehouseRack).join(
                    WarehouseRack.products
                ).filter(
                    WarehouseRack.products.any(batch_id=exp.batch_id)
                ).first()
                
                source_wh_id = source_rack.warehouse_id if source_rack else 1
                if source_wh_id != 1: # Suggest transfer to Chennai (ID 1) as it has higher sales velocity
                    rec_text = f"Transfer expiring Batch {exp.batch_number} of product {exp.product.name} from warehouse #{source_wh_id} to Chennai Warehouse (ID 1) to accelerate clearance sales velocity."
                    opt_res = WarehouseOptimizationResult(
                        timestamp=datetime.utcnow(),
                        warehouse_id=source_wh_id,
                        optimization_type="Expiry Reduction",
                        recommendation=rec_text,
                        savings_impact=float(exp.estimated_loss or 150.0) * 0.4
                    )
                    db.add(opt_res)
                    recommendations.append({
                        "warehouse_id": source_wh_id,
                        "type": "Expiry Reduction",
                        "recommendation": rec_text,
                        "savings_impact": float(exp.estimated_loss or 150.0) * 0.4
                    })

            # 3. Promotion Stock Allocation Optimization
            active_promos = db.query(PromotionCampaign).filter(
                PromotionCampaign.status == "Active"
            ).all()

            for promo in active_promos:
                # Check if warehouses running promotions have enough inventory of the promo product
                # For this demo, let's suggest scaling inventory at Coimbatore (ID 5) or Salem (ID 6)
                rec_text = f"Pre-allocate 150 additional units of Product ID {promo.product_id} to Coimbatore Warehouse (ID 5) to support the active promotion: {promo.campaign_name}."
                opt_res = WarehouseOptimizationResult(
                    timestamp=datetime.utcnow(),
                    warehouse_id=5,
                    optimization_type="Promotion Allocation",
                    recommendation=rec_text,
                    savings_impact=250.0
                )
                db.add(opt_res)
                recommendations.append({
                    "warehouse_id": 5,
                    "type": "Promotion Allocation",
                    "recommendation": rec_text,
                    "savings_impact": 250.0
                })

            db.commit()
            return recommendations
        except Exception as e:
            db.rollback()
            logger.error(f"Error optimizing network: {e}", exc_info=True)
            return []
