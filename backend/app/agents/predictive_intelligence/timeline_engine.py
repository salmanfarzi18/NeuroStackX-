import logging
from datetime import datetime
from typing import List, Dict, Any
from sqlalchemy.orm import Session
from app.models.models import InventoryPrediction, ExpiryPrediction, PromotionCampaign, FinancialPrediction, Product

logger = logging.getLogger("timeline_engine")

class TimelineEngine:
    """Generates future event milestones chronologically (stockouts, reorders, expirations, promotions)."""

    @classmethod
    def get_timeline(cls, db: Session, limit: int = 50) -> List[Dict[str, Any]]:
        timeline = []
        now = datetime.utcnow()

        try:
            # 1. Stockouts and Reorders from Inventory Predictions
            inv_preds = db.query(InventoryPrediction).all()
            for ip in inv_preds:
                product = db.query(Product).filter(Product.id == ip.product_id).first()
                p_name = product.name if product else f"Product #{ip.product_id}"
                p_sku = product.sku if product else str(ip.product_id)

                if ip.predicted_stockout_date and ip.predicted_stockout_date > now:
                    timeline.append({
                        "date": ip.predicted_stockout_date,
                        "event_type": "Stockout Risk",
                        "target_entity": p_sku,
                        "title": "Critical Stockout Forecast",
                        "description": f"{p_name} is projected to stock out. Reorder immediately.",
                        "severity": "Critical",
                        "value": ip.future_inventory_qty
                    })

                if ip.predicted_reorder_date and ip.predicted_reorder_date > now:
                    # Severity is medium if reorder point is reached
                    timeline.append({
                        "date": ip.predicted_reorder_date,
                        "event_type": "Reorder Milestone",
                        "target_entity": p_sku,
                        "title": "Procurement Trigger Reached",
                        "description": f"Recommended reorder date for {p_name} (Order quantity: {ip.recommended_order_qty}).",
                        "severity": "Medium",
                        "value": ip.recommended_order_qty
                    })

            # 2. Expiration Clearances
            exp_preds = db.query(ExpiryPrediction).all()
            for ep in exp_preds:
                product = db.query(Product).filter(Product.id == ep.product_id).first()
                p_name = product.name if product else f"Product #{ep.product_id}"
                p_sku = product.sku if product else str(ep.product_id)

                if ep.recommended_clearance_date and ep.recommended_clearance_date > now:
                    timeline.append({
                        "date": ep.recommended_clearance_date,
                        "event_type": "Clearance Discount",
                        "target_entity": p_sku,
                        "title": "Markdown Campaign Clearance",
                        "description": f"Expiring batch of {p_name} requires a discount of {ep.recommended_discount_pct}% to clear waste.",
                        "severity": "High",
                        "value": ep.predicted_expired_qty
                    })

            # 3. Promotion Campaigns
            campaigns = db.query(PromotionCampaign).filter(PromotionCampaign.end_date > now).all()
            for c in campaigns:
                product = db.query(Product).filter(Product.id == c.product_id).first()
                p_name = product.name if product else f"Product #{c.product_id}"

                if c.start_date > now:
                    timeline.append({
                        "date": c.start_date,
                        "event_type": "Promotion Start",
                        "target_entity": c.campaign_name,
                        "title": "New Campaign Launches",
                        "description": f"Launch of campaign '{c.campaign_name}' for {p_name}.",
                        "severity": "Low",
                        "value": c.discount_percentage or 0.0
                    })
                if c.end_date > now:
                    timeline.append({
                        "date": c.end_date,
                        "event_type": "Promotion End",
                        "target_entity": c.campaign_name,
                        "title": "Campaign Concludes",
                        "description": f"Campaign '{c.campaign_name}' wraps up. Evaluation pending.",
                        "severity": "Low",
                        "value": c.discount_percentage or 0.0
                    })

            # 4. Financial Targets
            fin_preds = db.query(FinancialPrediction).filter(FinancialPrediction.target_date > now).all()
            for fp in fin_preds:
                timeline.append({
                    "date": fp.target_date,
                    "event_type": "Financial Forecast",
                    "target_entity": "Company-wide",
                    "title": "Financial Target Milestone",
                    "description": f"Expected revenue: INR {fp.predicted_revenue:,.2f}, gross profit: INR {fp.predicted_gross_profit:,.2f}.",
                    "severity": "Medium",
                    "value": fp.predicted_gross_profit
                })

            # Sort chronological
            timeline.sort(key=lambda x: x["date"])
            
            # Format date to isoformat string and apply limit
            formatted_timeline = []
            for item in timeline[:limit]:
                formatted_item = item.copy()
                formatted_item["date"] = item["date"].isoformat()
                formatted_timeline.append(formatted_item)

            return formatted_timeline
        except Exception as e:
            logger.error(f"Error computing timeline: {e}", exc_info=True)
            return []
