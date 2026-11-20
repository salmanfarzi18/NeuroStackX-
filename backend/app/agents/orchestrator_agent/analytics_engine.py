from sqlalchemy.orm import Session
from app.models.models import (
    WarehouseDecision, WarehouseIncident, WarehouseAgentRun,
    WarehouseHealthHistory, VisionAudit, ProductBatch, Recommendation
)
from datetime import datetime, timedelta
from sqlalchemy import func

class AnalyticsEngine:
    def __init__(self, db: Session):
        self.db = db

    def get_timeline(self, limit: int = 50) -> list:
        """
        Gathers and normalizes warehouse activity from different sources in chronological order.
        """
        timeline = []

        # 1. Incidents
        incidents = self.db.query(WarehouseIncident).order_by(WarehouseIncident.created_at.desc()).limit(limit).all()
        for i in incidents:
            timeline.append({
                "id": f"inc-{i.id}",
                "event_type": "incident",
                "title": f"New Incident: {i.incident_type}",
                "description": i.description,
                "timestamp": i.created_at.isoformat() if i.created_at else None,
                "severity": i.severity,
                "status": i.status
            })

        # 2. Decisions
        decisions = self.db.query(WarehouseDecision).order_by(WarehouseDecision.created_at.desc()).limit(limit).all()
        for d in decisions:
            timeline.append({
                "id": f"dec-{d.id}",
                "event_type": "decision",
                "title": f"Decision: {d.title}",
                "description": d.description,
                "timestamp": d.created_at.isoformat() if d.created_at else None,
                "priority": d.priority,
                "status": d.status
            })

        # 3. Audits
        audits = self.db.query(VisionAudit).order_by(VisionAudit.created_at.desc()).limit(limit).all()
        for a in audits:
            timeline.append({
                "id": f"aud-{a.id}",
                "event_type": "audit",
                "title": f"Vision Audit: {a.product_name}",
                "description": f"Audited {a.product_name}. Detected: {a.detected_quantity} vs System: {a.database_quantity}.",
                "timestamp": a.created_at.isoformat() if a.created_at else None,
                "status": a.status
            })

        # 4. Near Expiry events
        batches = self.db.query(ProductBatch).order_by(ProductBatch.expiry_date.asc()).limit(limit).all()
        now = datetime.utcnow()
        for b in batches:
            if b.expiry_date <= now + timedelta(days=30):
                status_text = "EXPIRED" if b.expiry_date <= now else "NEAR EXPIRY"
                timeline.append({
                    "id": f"bat-{b.id}",
                    "event_type": "expiry",
                    "title": f"Expiry warning: {b.product.name if b.product else 'Product'}",
                    "description": f"Batch #{b.batch_number} ({b.quantity} units) is marked as {status_text}.",
                    "timestamp": b.expiry_date.isoformat(),
                    "status": status_text
                })

        # Sort timeline by timestamp desc
        timeline.sort(key=lambda x: x["timestamp"] or "", reverse=True)
        return timeline[:limit]

    def get_analytics_summary(self) -> dict:
        """
        Compiles stats for the analytics views.
        """
        # Incidents by severity
        severity_counts = self.db.query(
            WarehouseIncident.severity, func.count(WarehouseIncident.id)
        ).group_by(WarehouseIncident.severity).all()
        incidents_by_severity = {severity: count for severity, count in severity_counts}

        # Decisions by type
        type_counts = self.db.query(
            WarehouseDecision.decision_type, func.count(WarehouseDecision.id)
        ).group_by(WarehouseDecision.decision_type).all()
        decisions_by_type = {dec_type: count for dec_type, count in type_counts}

        # Agent runtimes
        agent_runs = self.db.query(
            WarehouseAgentRun.agent_name,
            func.avg(WarehouseAgentRun.execution_time).label("avg_time"),
            func.count(WarehouseAgentRun.id).label("run_count")
        ).group_by(WarehouseAgentRun.agent_name).all()
        agent_performance = [
            {"agent_name": r.agent_name, "avg_execution_time": round(float(r.avg_time), 2), "total_runs": r.run_count}
            for r in agent_runs
        ]

        # Health trends
        health_history = self.db.query(WarehouseHealthHistory).order_by(
            WarehouseHealthHistory.created_at.asc()
        ).limit(30).all()
        
        health_trends = [
            {
                "date": h.created_at.strftime("%Y-%m-%d"),
                "overall": h.overall_score,
                "inventory": h.inventory_score,
                "expiry": h.expiry_score,
                "promotion": h.promotion_score,
                "vision": h.vision_score,
                "demand": h.demand_score
            }
            for h in health_history
        ]

        # Default fallback values for empty db state
        if not health_trends:
            health_trends = [
                {
                    "date": datetime.utcnow().strftime("%Y-%m-%d"),
                    "overall": 90.0,
                    "inventory": 92.0,
                    "expiry": 85.0,
                    "promotion": 95.0,
                    "vision": 97.0,
                    "demand": 88.0
                }
            ]

        return {
            "incidents_by_severity": incidents_by_severity,
            "decisions_by_type": decisions_by_type,
            "agent_performance": agent_performance,
            "health_trends": health_trends
        }
