import logging
from sqlalchemy import or_
from sqlalchemy.orm import Session
from app.models.models import (
    Product, Supplier, InventoryRecommendation, CostRecommendation, 
    RiskAssessment, PromotionRecommendation, PromotionCampaign, ExecutiveDecision, ExecutiveConflict,
    ProcurementPlan, ProductBatch, InventoryRegistrationLog,
    ExpiryAssessment, ExpiryStatistic, ExpiryAlert, PromotionPerformance,
    FastMovingAssessment, StockoutPrediction, FastMovingStatistic,
    VisionDetection, VisionAudit,
    WarehouseDecision, WarehouseIncident, WarehouseAgentRun, WarehouseHealthHistory,
    WarehouseRack, WarehouseZone, DigitalTwinEvent, WarehouseHealthStatistics,
    PredictionResult, PredictionStatistic, WhatIfScenario,
    SharedMemory, EnterpriseTimeline, EnterpriseNotification, AgentHealth,
    SystemHealth, PlatformReadiness, DataQualityReport, AuditLog,
    Warehouse, WarehouseTransferRequest, WarehouseTransferItem, WarehouseHealth, WarehouseNetworkAlert
)

logger = logging.getLogger("rag_retriever")

class RAGRetriever:
    def __init__(self, db: Session):
        self.db = db

    def retrieve_context(self, query: str) -> tuple[str, list[str]]:
        """
        Analyzes the query for key warehouse entities, pulls relevant DB records,
        and constructs a factual context block.
        Returns a tuple of (context_string, list_of_sources).
        """
        query_lower = query.lower()
        context_parts = []
        sources = ["NeuroStackX System Metadata"]

        # 1. Product Matches
        products = self.db.query(Product).all()
        matched_products = []
        for p in products:
            if p.name.lower() in query_lower or p.sku.lower() in query_lower:
                matched_products.append(p)

        if matched_products:
            sources.append("Products Database Table")
            for p in matched_products:
                prod_ctx = f"Product: {p.name} (SKU: {p.sku}, Category: {p.category}, Price: ${p.price:.2f}, Stock: {p.inventory.quantity_on_hand if p.inventory else 0})"
                
                # Fetch latest inventory recommendation
                inv_rec = self.db.query(InventoryRecommendation).filter(
                    InventoryRecommendation.product_id == p.id
                ).order_by(InventoryRecommendation.created_at.desc()).first()
                if inv_rec:
                    prod_ctx += (
                        f"\n  - Inventory Agent: Forecasted Demand={inv_rec.forecast_demand}, "
                        f"Safety Stock={inv_rec.safety_stock}, Recommended Order Qty={inv_rec.recommended_order_quantity}, "
                        f"Health Score={inv_rec.inventory_health_score:.1f}%"
                    )
                    sources.append("Inventory Agent Recommendations")

                # Fetch latest cost recommendation
                cost_rec = self.db.query(CostRecommendation).filter(
                    CostRecommendation.product_id == p.id
                ).order_by(CostRecommendation.created_at.desc()).first()
                if cost_rec:
                    prod_ctx += (
                        f"\n  - Cost Agent: Selected Supplier={cost_rec.selected_supplier}, "
                        f"Procurement Cost=${cost_rec.procurement_cost:.2f}, Expected Savings=${cost_rec.estimated_savings:.2f}, "
                        f"Budget Status={cost_rec.budget_status}"
                    )
                    sources.append("Cost Agent Recommendations")

                # Fetch active risks
                risks = self.db.query(RiskAssessment).filter(
                    RiskAssessment.product_id == p.id
                ).all()
                if risks:
                    risk_desc = ", ".join([f"{r.risk_type} ({r.risk_level}, score={r.risk_score})" for r in risks])
                    prod_ctx += f"\n  - Risk Agent Assessments: {risk_desc}"
                    sources.append("Risk Agent Assessments")

                # Fetch promotions
                promos = self.db.query(PromotionRecommendation).filter(
                    PromotionRecommendation.product_id == p.id
                ).all()
                if promos:
                    promo_desc = "; ".join([f"{pr.recommended_campaign} (Risk: {pr.risk_level}, Source: {pr.risk_source})" for pr in promos])
                    prod_ctx += f"\n  - Promotion Agent Recommendations: {promo_desc}"
                    sources.append("Promotion Agent Recommendations")

                # Fetch campaigns
                campaigns = self.db.query(PromotionCampaign).filter(
                    PromotionCampaign.product_id == p.id,
                    PromotionCampaign.status == "ACTIVE"
                ).all()
                if campaigns:
                    campaign_desc = "; ".join([f"{c.campaign_name} ({c.campaign_type}, Recovery: ${c.estimated_revenue_recovery:.2f}, Score: {c.promotion_score})" for c in campaigns])
                    prod_ctx += f"\n  - Active Promotion Campaigns: {campaign_desc}"
                    sources.append("Promotion Campaigns Database")

                # Fetch executive decisions
                decisions = self.db.query(ExecutiveDecision).filter(
                    ExecutiveDecision.product_id == p.id
                ).order_by(ExecutiveDecision.created_at.desc()).all()
                if decisions:
                    dec_desc = "; ".join([
                        f"Decision: {d.decision_type} (Status: {d.status}, Score: {d.executive_score}, "
                        f"Decision: {d.final_decision}, Reason: {d.decision_reason})" 
                        for d in decisions
                    ])
                    prod_ctx += f"\n  - Executive Agent Decisions: {dec_desc}"
                    sources.append("Executive Decisions Database")

                # Fetch procurement plans
                plans = self.db.query(ProcurementPlan).filter(
                    ProcurementPlan.product_id == p.id
                ).order_by(ProcurementPlan.created_at.desc()).all()
                if plans:
                    plans_desc = "; ".join([
                        f"Procurement Plan ID={pl.id} (Qty={pl.quantity}, Cost=${pl.expected_cost:.2f}, "
                        f"Delivery={pl.expected_delivery_date.strftime('%Y-%m-%d') if pl.expected_delivery_date else 'N/A'}, "
                        f"Status={pl.status}, Explanation={pl.explanation})" 
                        for pl in plans
                    ])
                    prod_ctx += f"\n  - Procurement Agent Plans: {plans_desc}"
                    sources.append("Procurement Plans Database")

                # Fetch active batches
                batches = self.db.query(ProductBatch).filter(
                    ProductBatch.product_id == p.id
                ).order_by(ProductBatch.expiry_date.asc()).all()
                if batches:
                    batches_desc = "; ".join([
                        f"Batch: {b.batch_number} (Remaining Qty={b.remaining_quantity}, Status={b.status}, "
                        f"Expiry={b.expiry_date.strftime('%Y-%m-%d')})" 
                        for b in batches if b.remaining_quantity > 0
                    ])
                    prod_ctx += f"\n  - Active Batches: {batches_desc}"
                    sources.append("Product Batches Database")

                # Fetch expiry assessments
                expiry_assessments = self.db.query(ExpiryAssessment).filter(
                    ExpiryAssessment.product_id == p.id
                ).order_by(ExpiryAssessment.days_remaining.asc()).all()
                if expiry_assessments:
                    expiry_desc = "; ".join([
                        f"Batch: {e.batch_number} (Days Remaining={e.days_remaining}, Risk Level={e.risk_level}, "
                        f"Est Loss=${e.estimated_loss:.2f}, Est Recovery=${e.estimated_recovery_value:.2f}, "
                        f"Recommendation: {e.recommendation}, Action Required: {e.action_required})"
                        for e in expiry_assessments
                    ])
                    prod_ctx += f"\n  - Expiry Agent Assessments: {expiry_desc}"
                    sources.append("Expiry Agent Assessments")

                # Fetch Fast Moving assessments
                fast_moving = self.db.query(FastMovingAssessment).filter(
                    FastMovingAssessment.product_id == p.id,
                    FastMovingAssessment.status == "ACTIVE"
                ).first()
                if fast_moving:
                    prod_ctx += (
                        f"\n  - Fast Moving Intelligence: Growth={fast_moving.growth_percentage}%, Velocity={fast_moving.sales_velocity}/day, "
                        f"Priority={fast_moving.priority_level}, Score={fast_moving.fast_moving_score}, Days to Stockout={fast_moving.days_until_stockout}, "
                        f"Safety Stock Rec={fast_moving.recommended_safety_stock}, Revenue Protected=${fast_moving.estimated_lost_revenue:.2f}"
                    )
                    sources.append("Fast Moving Intelligence")

                context_parts.append(prod_ctx)

        # 2. Supplier Matches
        suppliers = self.db.query(Supplier).all()
        matched_suppliers = []
        for s in suppliers:
            if s.name.lower() in query_lower:
                matched_suppliers.append(s)

        if matched_suppliers:
            sources.append("Suppliers Database Table")
            for s in matched_suppliers:
                supp_ctx = f"Supplier: {s.name} (Contact: {s.contact_name}, Email: {s.email}, Phone: {s.phone})"
                context_parts.append(supp_ctx)

        # 3. Conflict Matches
        if "conflict" in query_lower:
            sources.append("Executive Conflict Log")
            conflicts = self.db.query(ExecutiveConflict).all()
            for c in conflicts:
                prod_name = c.product.name if c.product else f"Product ID {c.product_id}"
                conflict_ctx = (
                    f"Conflict for {prod_name}: Type={c.conflict_type}, "
                    f"Agents Involved={c.agents_involved}, Description={c.conflict_description}, "
                    f"Resolution={c.resolution}, Confidence={c.resolution_confidence}"
                )
                context_parts.append(conflict_ctx)

        # 4. Overview Metrics if no specific matches or overview requested
        if "summary" in query_lower or "score" in query_lower or "overall" in query_lower or "expir" in query_lower or not context_parts:
            sources.append("Executive Orchestration Stats")
            total_products = self.db.query(Product).count()
            total_suppliers = self.db.query(Supplier).count()
            pending_decisions = self.db.query(ExecutiveDecision).filter(ExecutiveDecision.status == "Pending").count()
            approved_decisions = self.db.query(ExecutiveDecision).filter(ExecutiveDecision.status == "Approved").count()
            active_conflicts = self.db.query(ExecutiveConflict).count()
            procurement_plans = self.db.query(ProcurementPlan).count()
            total_batches = self.db.query(ProductBatch).count()
            
            # Fetch latest intelligence score
            from app.models.models import WarehouseIntelligenceHistory
            latest_score = self.db.query(WarehouseIntelligenceHistory).order_by(
                WarehouseIntelligenceHistory.created_at.desc()
            ).first()
            score_str = f"{latest_score.score:.1f}/100" if latest_score else "90.2/100 (Default/Initial)"
            
            # Fetch latest expiry statistic
            latest_expiry_stat = self.db.query(ExpiryStatistic).order_by(ExpiryStatistic.date.desc()).first()
            if latest_expiry_stat:
                sources.append("Expiry Statistics")
                expiry_str = (
                    f"\n- Expiry Agent Stats: Expiring Batches: {latest_expiry_stat.expiring_batches}, "
                    f"Critical Batches: {latest_expiry_stat.critical_batches}, "
                    f"Emergency Batches: {latest_expiry_stat.emergency_batches}, "
                    f"Expired Batches: {latest_expiry_stat.expired_batches}, "
                    f"Estimated Loss: ${latest_expiry_stat.estimated_loss:.2f}, "
                    f"Estimated Recovery: ${latest_expiry_stat.estimated_recovery:.2f}"
                )
            else:
                expiry_str = ""
            
            gen_ctx = (
                f"Overall NeuroStackX System Overview:\n"
                f"- Current Warehouse Intelligence Score: {score_str}\n"
                f"- Total Products Tracked: {total_products}\n"
                f"- Total Registered Suppliers: {total_suppliers}\n"
                f"- Total Product Batches: {total_batches}\n"
                f"- Pending Executive Decisions: {pending_decisions}\n"
                f"- Approved Decisions: {approved_decisions}\n"
                f"- Active Agent Conflicts resolved: {active_conflicts}\n"
                f"- Generated Procurement Plans: {procurement_plans}"
                f"{expiry_str}"
            )
            
            # Fetch latest vision detections
            if any(k in query_lower for k in ["vision", "detect", "see", "visible", "camera", "jimjam", "count", "mismatch", "missing"]):
                recent_detections = self.db.query(VisionDetection).order_by(VisionDetection.detected_at.desc()).limit(15).all()
                if recent_detections:
                    sources.append("Vision Detection Logs")
                    det_desc = ";\n ".join([
                        f"Detected {d.detected_count} of {d.product_name} at {d.detected_at} (Confidence: {d.confidence*100:.1f}%, Batch: {d.batch_number}, Expiry: {d.expiry_date}, Risk: {d.risk_level}, MRP: {d.mrp}, Weight: {d.weight})"
                        for d in recent_detections
                    ])
                    gen_ctx += f"\n\nRecent Vision Detections (What the camera sees):\n {det_desc}"
                    
                recent_audits = self.db.query(VisionAudit).order_by(VisionAudit.created_at.desc()).limit(15).all()
                if recent_audits:
                    sources.append("Vision Audits")
                    aud_desc = ";\n ".join([
                        f"Audit: {a.product_name} - DB Qty: {a.database_quantity}, Detected: {a.detected_quantity}, Diff: {a.difference}, Status: {a.status} (Missing if status=MISSING)"
                        for a in recent_audits
                    ])
                    gen_ctx += f"\n\nRecent Vision Audits (Inventory Mismatches and Missing Products):\n {aud_desc}"
            
            # If "expir", "clearance", "promot", "remov" in query, specifically pull ALL critical/emergency/expired 
            if any(k in query_lower for k in ["expir", "clearance", "promot", "remov", "risk", "loss", "campaign"]):
                all_high_risk = self.db.query(ExpiryAssessment).filter(
                    ExpiryAssessment.risk_level.in_(["CRITICAL", "EMERGENCY", "EXPIRED", "HIGH", "MEDIUM"])
                ).order_by(ExpiryAssessment.days_remaining.asc()).all()
                if all_high_risk:
                    sources.append("All Expiry Assessments (High Risk)")
                    high_risk_desc = ";\n ".join([
                        f"Product ID: {e.product_id}, Batch: {e.batch_number} (Days={e.days_remaining}, Risk={e.risk_level}, "
                        f"Action={e.action_required}, Loss=${e.estimated_loss:.2f})"
                        for e in all_high_risk
                    ])
                    gen_ctx += f"\n\nHigh Risk Expiry Items:\n {high_risk_desc}"
                
                # Global active campaigns
                global_campaigns = self.db.query(PromotionCampaign).all()
                if global_campaigns:
                    sources.append("All Campaigns")
                    global_campaigns_desc = ";\n ".join([
                        f"Campaign: {c.campaign_name} (Product ID: {c.product_id}, Type: {c.campaign_type}, Recovery: ${c.estimated_revenue_recovery:.2f}, Status: {c.status}, Approval: {c.approval_status}, Effectiveness: {c.campaign_effectiveness})"
                        for c in global_campaigns
                    ])
                    gen_ctx += f"\n\nPromotion Campaigns:\n {global_campaigns_desc}"
                    
                # Historical performance insights
                from app.agents.promotion_agent.campaign_learning_engine import CampaignLearningEngine
                from app.agents.promotion_agent.roi_engine import PromotionROIEngine
                learning_engine = CampaignLearningEngine(self.db)
                historical_insights = learning_engine.analyze_historical_performance()
                if historical_insights and historical_insights.get("strategies"):
                    sources.append("Campaign Learning Engine")
                    insights_desc = "; ".join([
                        f"{s['campaign_type']}: Avg Effectiveness={s['average_effectiveness']} ({s['total_campaigns']} campaigns)"
                        for s in historical_insights["strategies"]
                    ])
                    gen_ctx += f"\n\nHistorical Promotion Analytics:\n Recommended Strategy: {historical_insights['recommended_strategy']}\n Performance: {insights_desc}"
                    
                # Promotion Performance (ROI calculation context)
                performances = self.db.query(PromotionPerformance).all()
                if performances:
                    sources.append("Promotion Performance Metrics")
                    perf_desc = "; ".join([
                        f"Campaign ID {p.campaign_id} (Product ID {p.product_id}): Sales Lift={p.sales_after - p.sales_before}, "
                        f"Revenue Gain=${p.revenue_after - p.revenue_before:.2f}, Effectiveness Score={p.effectiveness_score}"
                        for p in performances
                    ])
                    gen_ctx += f"\n\nCampaign Impact Tracking:\n {perf_desc}"

            # Global Fast Moving & Stockout predictions
            if any(k in query_lower for k in ["fast", "mov", "growth", "explosive", "stockout", "predict", "protect", "revenue"]):
                explosive_growth = self.db.query(FastMovingAssessment).filter(
                    FastMovingAssessment.priority_level.in_(["P1", "P2"]),
                    FastMovingAssessment.status == "ACTIVE"
                ).order_by(FastMovingAssessment.growth_percentage.desc()).all()
                if explosive_growth:
                    sources.append("High Growth & Explosive Products")
                    growth_desc = ";\n ".join([
                        f"Product ID: {f.product_id} (Growth: {f.growth_percentage}%, Velocity: {f.sales_velocity}, Priority: {f.priority_level}, Revenue Protected: ${f.estimated_lost_revenue:.2f})"
                        for f in explosive_growth
                    ])
                    gen_ctx += f"\n\nExplosive Demand / High Growth Products:\n {growth_desc}"

                stockouts = self.db.query(StockoutPrediction).order_by(StockoutPrediction.days_remaining.asc()).all()
                if stockouts:
                    sources.append("Stockout Predictions")
                    stockouts_desc = ";\n ".join([
                        f"Product ID: {s.product_id} (Days Remaining: {s.days_remaining}, Risk: {s.risk_level}, Revenue Loss Risk: ${s.estimated_revenue_loss:.2f})"
                        for s in stockouts
                    ])
                    gen_ctx += f"\n\nPredicted Stock-Outs:\n {stockouts_desc}"

            # Vision Intelligence Data (Phase 12)
            if any(k in query_lower for k in ["vision", "detect", "webcam", "camera", "lays", "jimjam", "count", "mismatch"]):
                latest_detections = self.db.query(VisionDetection).order_by(VisionDetection.detected_at.desc()).limit(10).all()
                if latest_detections:
                    sources.append("Vision Detection System")
                    det_desc = ";\n ".join([
                        f"Detected {d.detected_count} of '{d.product_name}' (Confidence: {d.confidence*100:.1f}%, Time: {d.detected_at.strftime('%Y-%m-%d %H:%M:%S')})"
                        for d in latest_detections
                    ])
                    gen_ctx += f"\n\nLatest Vision Detections:\n {det_desc}"

                mismatch_audits = self.db.query(VisionAudit).filter(VisionAudit.status != "MATCH").order_by(VisionAudit.created_at.desc()).limit(10).all()
                if mismatch_audits:
                    sources.append("Vision Audits")
                    audit_desc = ";\n ".join([
                        f"Audit for '{a.product_name}': Expected {a.database_quantity}, Detected {a.detected_quantity} (Difference: {a.difference}, Status: {a.status})"
                        for a in mismatch_audits
                    ])
                    gen_ctx += f"\n\nRecent Inventory Vision Mismatches:\n {audit_desc}"

                # Calculate specific counts requested
                if "lays" in query_lower:
                    lays_det = self.db.query(VisionDetection).filter(VisionDetection.product_name == "lays").order_by(VisionDetection.detected_at.desc()).first()
                    if lays_det:
                        gen_ctx += f"\n\nLays Count: Currently detecting {lays_det.detected_count} packets."
                
                if "jimjam" in query_lower:
                    jj_det = self.db.query(VisionDetection).filter(VisionDetection.product_name == "jimjam").order_by(VisionDetection.detected_at.desc()).first()
                    if jj_det:
                        gen_ctx += f"\n\nJimjam Count: Currently detecting {jj_det.detected_count} packets."

            context_parts.append(gen_ctx)

        # 5. Warehouse Orchestration Incidents, Health and Decisions
        if any(k in query_lower for k in ["health", "incident", "orchestrat", "run", "decision", "overall", "summary", "score"]):
            # Pull latest health history
            latest_health = self.db.query(WarehouseHealthHistory).order_by(
                WarehouseHealthHistory.created_at.desc()
            ).first()
            if latest_health:
                sources.append("Warehouse Health History")
                health_ctx = (
                    f"Warehouse Health Overview (Overall Score: {latest_health.overall_score:.1f}/100):\n"
                    f"  - Inventory Health Score: {latest_health.inventory_score:.1f}%\n"
                    f"  - Expiry Health Score: {latest_health.expiry_score:.1f}%\n"
                    f"  - Promotion Health Score: {latest_health.promotion_score:.1f}%\n"
                    f"  - Vision Health Score: {latest_health.vision_score:.1f}%\n"
                    f"  - Demand Health Score: {latest_health.demand_score:.1f}%\n"
                    f"  - Calculated At: {latest_health.created_at.strftime('%Y-%m-%d %H:%M:%S') if latest_health.created_at else 'N/A'}"
                )
                context_parts.append(health_ctx)
                
            # Pull recent incidents
            active_incidents = self.db.query(WarehouseIncident).filter(
                WarehouseIncident.status == "Active"
            ).order_by(WarehouseIncident.created_at.desc()).limit(10).all()
            
            resolved_incidents = self.db.query(WarehouseIncident).filter(
                WarehouseIncident.status == "Resolved"
            ).order_by(WarehouseIncident.created_at.desc()).limit(5).all()
            
            if active_incidents or resolved_incidents:
                sources.append("Warehouse Incidents Table")
                incidents_ctx = "Warehouse Incidents:\n"
                if active_incidents:
                    incidents_ctx += "  Active Incidents:\n"
                    for inc in active_incidents:
                        p_name = inc.product.name if inc.product else "N/A"
                        incidents_ctx += (
                            f"    - [{inc.severity.upper()}] {inc.incident_type} (Product: {p_name}): "
                            f"{inc.description} - Recommended Action: {inc.recommended_action} "
                            f"(Created: {inc.created_at.strftime('%Y-%m-%d %H:%M:%S') if inc.created_at else 'N/A'})\n"
                        )
                if resolved_incidents:
                    incidents_ctx += "  Recently Resolved Incidents:\n"
                    for inc in resolved_incidents:
                        p_name = inc.product.name if inc.product else "N/A"
                        incidents_ctx += (
                            f"    - {inc.incident_type} (Product: {p_name}): {inc.description} (Resolved)\n"
                        )
                context_parts.append(incidents_ctx.strip())

            # Pull recent Orchestrator Decisions
            orchestrator_decisions = self.db.query(WarehouseDecision).order_by(
                WarehouseDecision.created_at.desc()
            ).limit(10).all()
            if orchestrator_decisions:
                sources.append("Warehouse Orchestrator Decisions")
                decisions_ctx = "Warehouse Orchestrator Decisions:\n"
                for dec in orchestrator_decisions:
                    decisions_ctx += (
                        f"  - [{dec.priority.upper()}] {dec.title} by {dec.source_agent} (Status: {dec.status}, Confidence: {dec.confidence*100:.1f}%):\n"
                        f"    Description: {dec.description}\n"
                        f"    Recommended Action: {dec.recommended_action}\n"
                    )
                context_parts.append(decisions_ctx.strip())

            # Pull latest agent runs
            agent_runs = self.db.query(WarehouseAgentRun).order_by(
                WarehouseAgentRun.created_at.desc()
            ).limit(8).all()
            if agent_runs:
                sources.append("Warehouse Agent Runs Log")
                runs_ctx = "Recent Agent Execution Runs:\n"
                for run in agent_runs:
                    runs_ctx += (
                        f"  - Agent: {run.agent_name} | Status: {run.execution_status} | "
                        f"Time: {run.execution_time:.2f}s | Records Processed: {run.records_processed} | "
                        f"Run At: {run.created_at.strftime('%Y-%m-%d %H:%M:%S') if run.created_at else 'N/A'}\n"
                    )
                context_parts.append(runs_ctx.strip())

        # 5b. Phase 14 Autonomous Orchestrator Grounding
        if any(k in query_lower for k in ["workflow", "task", "queue", "approval", "failed", "purchase", "decision", "orchestrator", "autonomous"]):
            sources.append("Autonomous Orchestrator Engine")
            from app.models.models import WorkflowExecution, TaskQueue, OrchestratorApproval, OrchestratorMemory, Recommendation
            from datetime import datetime
            
            # Active workflows
            active_wfs = self.db.query(WorkflowExecution).filter(
                WorkflowExecution.status.in_(["Running", "Paused", "Pending"])
            ).all()
            if active_wfs:
                wf_desc = "; ".join([f"{w.template_name} (ID: {w.id}, Trigger: {w.trigger_event}, Status: {w.status})" for w in active_wfs])
                context_parts.append(f"Currently active/running/paused workflows:\n  {wf_desc}")
            else:
                context_parts.append("Currently, there are no active orchestrator workflows running.")
                
            # Failed tasks / agents
            failed_tasks = self.db.query(TaskQueue).filter(TaskQueue.status == "failed").order_by(TaskQueue.finished_at.desc()).limit(5).all()
            if failed_tasks:
                failed_desc = "; ".join([f"Agent '{t.agent_name}' failed in workflow {t.workflow_id} (Error: {t.error_message}, Retry Count: {t.retry_count}/{t.max_retries})" for t in failed_tasks])
                context_parts.append(f"Recently failed agents/tasks:\n  {failed_desc}")
                
            # Pending approvals
            pending_apps = self.db.query(OrchestratorApproval).filter(OrchestratorApproval.status == "Pending").all()
            if pending_apps:
                app_desc = "; ".join([f"Approval ID {a.id} ({a.action_type}): {a.summary} (Status: Pending, Workflow: {a.workflow_id})" for a in pending_apps])
                context_parts.append(f"Tasks waiting for approval:\n  {app_desc}")
            else:
                context_parts.append("No tasks are currently waiting for approval.")

            # Today's autonomous decisions / memories
            today = datetime.utcnow().replace(hour=0, minute=0, second=0, microsecond=0)
            today_memories = self.db.query(OrchestratorMemory).filter(OrchestratorMemory.created_at >= today).order_by(OrchestratorMemory.created_at.desc()).all()
            if today_memories:
                mem_desc = ";\n  ".join([f"[{m.created_at.strftime('%H:%M:%S')}] Agent {m.agent_name} | Action: {m.action_type} | Outcome: {m.outcome} | {m.summary}" for m in today_memories])
                context_parts.append(f"Today's autonomous decisions and agent actions:\n  {mem_desc}")
            else:
                context_parts.append("No autonomous agent decisions have been recorded today yet.")

            # Why was a purchase created?
            if "purchase" in query_lower:
                purch_recs = self.db.query(Recommendation).filter(
                    Recommendation.agent_id.in_(["procurement_agent", "cost_agent"]),
                    Recommendation.type == "procurement"
                ).order_by(Recommendation.created_at.desc()).limit(5).all()
                if purch_recs:
                    purch_desc = ";\n  ".join([f"Product: {r.product.name if r.product else 'System'} | Agent: {r.agent_id} | Recommendation: {r.description} | Impact Score: {r.impact_score:.2f}" for r in purch_recs])
                    context_parts.append(f"Context on why purchases or procurement plans were created:\n  {purch_desc}")

        # 6. Warehouse Digital Twin Engine
        if any(k in query_lower for k in ["twin", "rack", "zone", "space", "utilization", "congestion", "relocat", "efficiency", "simulat"]):
            # Pull latest health stats
            latest_stats = self.db.query(WarehouseHealthStatistics).order_by(
                WarehouseHealthStatistics.created_at.desc()
            ).first()
            if latest_stats:
                sources.append("Warehouse Health Statistics Table")
                stats_ctx = (
                    f"Warehouse Digital Twin Health Statistics:\n"
                    f"  - Warehouse Health Score: {latest_stats.warehouse_health_score:.1f}/100\n"
                    f"  - Inventory Accuracy: {latest_stats.inventory_accuracy:.1f}%\n"
                    f"  - Rack Storage Utilization: {latest_stats.rack_utilization:.1f}%\n"
                    f"  - Functional Zone Utilization: {latest_stats.zone_utilization:.1f}%\n"
                    f"  - Space Optimization Efficiency: {latest_stats.space_efficiency:.1f}%\n"
                    f"  - Picking Efficiency Score: {latest_stats.picking_efficiency:.1f}%\n"
                    f"  - Operational Cost Impact: ${latest_stats.cost_impact:.2f}\n"
                    f"  - Simulated Optimization Savings: ${latest_stats.optimization_savings:.2f}\n"
                    f"  - Calculated At: {latest_stats.created_at.strftime('%Y-%m-%d %H:%M:%S') if latest_stats.created_at else 'N/A'}"
                )
                context_parts.append(stats_ctx)

            # Pull overloaded or warning racks
            racks = self.db.query(WarehouseRack).filter(
                WarehouseRack.status.in_(["WARNING", "CRITICAL", "OVERLOADED"])
            ).all()
            if racks:
                sources.append("Warehouse Racks Database")
                racks_ctx = "Overloaded / Warning Racks:\n"
                for r in racks:
                    racks_ctx += (
                        f"  - Rack {r.rack_code} ({r.rack_name}) | Zone: {r.zone} | "
                        f"Utilization: {r.utilization_percentage:.1f}% ({r.current_utilization}/{r.capacity} units) | "
                        f"Status: {r.status} | Health Score: {r.health_score:.1f}%\n"
                    )
                context_parts.append(racks_ctx.strip())

            # Pull empty racks if queried
            if "empty" in query_lower:
                empty_racks = self.db.query(WarehouseRack).filter(WarehouseRack.current_utilization == 0).all()
                if empty_racks:
                    sources.append("Warehouse Racks Database")
                    empty_ctx = "Empty Layout Racks:\n"
                    for r in empty_racks:
                        empty_ctx += f"  - Rack {r.rack_code} ({r.rack_name}) | Zone: {r.zone} | Status: Empty\n"
                    context_parts.append(empty_ctx.strip())

            # Pull space optimization suggestions
            if any(k in query_lower for k in ["optim", "relocat", "oppor"]):
                try:
                    from app.agents.digital_twin_agent.space_optimizer import SpaceOptimizer
                    optimizer = SpaceOptimizer(self.db)
                    recs = optimizer.generate_recommendations()
                    if recs:
                        sources.append("Digital Twin Optimization Suggestions")
                        recs_ctx = "Digital Twin Space Optimization Suggestions:\n"
                        for r in recs:
                            recs_ctx += f"  - [{r.get('type', 'BALANCING')}] Move {r.get('product_name')} from {r.get('from_rack', 'N/A')} to {r.get('to_rack', 'N/A')}: {r.get('reason')} (Est Savings: ${r.get('savings', 0.0):.2f})\n"
                        context_parts.append(recs_ctx.strip())
                except Exception as ex:
                    print(f"Error compiling optimization recommendations for RAG: {ex}")

            # Pull zone states
            zones = self.db.query(WarehouseZone).all()
            if zones:
                sources.append("Warehouse Zones Database")
                zones_ctx = "Functional Storage Zones Status:\n"
                for z in zones:
                    zones_ctx += (
                        f"  - Zone: {z.zone_name} ({z.zone_type}) | "
                        f"Utilization: {z.utilization_percentage:.1f}% ({z.utilization}/{z.capacity} units) | "
                        f"Health Score: {z.health_score:.1f}%\n"
                    )
                context_parts.append(zones_ctx.strip())

            # Pull active digital twin events
            events = self.db.query(DigitalTwinEvent).order_by(
                DigitalTwinEvent.created_at.desc()
            ).limit(10).all()
            if events:
                sources.append("Digital Twin Events Table")
                events_ctx = "Active Digital Twin Operational Alerts:\n"
                for e in events:
                    rack_code = e.rack.rack_code if e.rack else "N/A"
                    prod_name = e.product.name if e.product else "N/A"
                    zone_name = e.zone.zone_name if e.zone else "N/A"
                    events_ctx += (
                        f"  - [{e.severity.upper()}] {e.event_type} (Rack: {rack_code}, Product: {prod_name}, Zone: {zone_name}): "
                        f"{e.description} (Logged: {e.created_at.strftime('%Y-%m-%d %H:%M:%S') if e.created_at else 'N/A'})\n"
                    )
                context_parts.append(events_ctx.strip())

        # ==================== PHASE 15A: IoT AND HARDWARE GROUNDING ====================
        iot_keywords = ["iot", "device", "sensor", "temp", "humid", "weight", "rfid", "tag", "alert", "load cell", "cam", "offline", "dht22", "esp32", "hardware"]
        if any(k in query_lower for k in iot_keywords):
            try:
                from app.models.models import IoTDevice, HardwareAlert, SensorReading, RFIDEvent, RFIDTag
                
                # Fetch devices
                devices = self.db.query(IoTDevice).all()
                if devices:
                    sources.append("IoT Device Registry")
                    dev_summary = "IoT Infrastructure Devices Status:\n"
                    for d in devices:
                        dev_summary += (
                            f"  - Device: {d.device_id} ({d.device_name}) | Type: {d.device_type} | "
                            f"Status: {d.status} | Zone: {d.warehouse_zone or 'N/A'} (Rack: {d.rack_code or 'N/A'}) | "
                            f"Battery: {d.battery_level:.1f}% | Signal: {d.signal_strength:.1f} dBm | "
                            f"IP: {d.ip_address} | Uptime: {d.uptime:.2f}h\n"
                        )
                    context_parts.append(dev_summary.strip())

                # Fetch active hardware alerts
                active_alerts = self.db.query(HardwareAlert).filter(HardwareAlert.resolved == False).all()
                if active_alerts:
                    sources.append("Hardware Alerts Log")
                    alert_summary = "Active Hardware Alerts:\n"
                    for a in active_alerts:
                        alert_summary += f"  - [{a.alert_type}] Severity: {a.severity} | Device: {a.device_id} | Description: {a.description} (Logged: {a.created_at.strftime('%Y-%m-%d %H:%M:%S') if a.created_at else 'N/A'})\n"
                    context_parts.append(alert_summary.strip())

                # Fetch latest sensor readings
                readings = self.db.query(SensorReading).order_by(SensorReading.created_at.desc()).limit(10).all()
                if readings:
                    sources.append("IoT Sensor Readings")
                    readings_summary = "Recent Sensor Telemetry Readings:\n"
                    for r in readings:
                        readings_summary += f"  - Device: {r.device_id} | Type: {r.sensor_type} | Value: {r.value} {r.unit} | Time: {r.created_at.strftime('%Y-%m-%d %H:%M:%S') if r.created_at else 'N/A'}\n"
                    context_parts.append(readings_summary.strip())

                # Fetch latest RFID scans
                rfid_scans = self.db.query(RFIDEvent).order_by(RFIDEvent.created_at.desc()).limit(8).all()
                if rfid_scans:
                    sources.append("RFID Scanning System")
                    rfid_summary = "Recent RFID Entry/Exit Scanning Activity:\n"
                    for r in rfid_scans:
                        # Attempt to find product associated with this RFID tag
                        tag = self.db.query(RFIDTag).filter(RFIDTag.rfid_uid == r.rfid_uid).first()
                        prod_name = tag.product.name if tag and tag.product else "Unknown Product"
                        rfid_summary += f"  - Tag UID: {r.rfid_uid} | Product: {prod_name} | Reader: {r.device_id} | Event: {r.event_type} | Rack: {r.rack_code or 'N/A'} | Time: {r.created_at.strftime('%Y-%m-%d %H:%M:%S') if r.created_at else 'N/A'}\n"
                    context_parts.append(rfid_summary.strip())

            except Exception as e:
                logger.error(f"Error compiling IoT RAG grounding context: {e}", exc_info=True)

        # ==================== PHASE 16: PREDICTIVE INTELLIGENCE GROUNDING ====================
        predictive_keywords = ["predict", "forecast", "future", "timeline", "what-if", "what if", "confidence", "accuracy", "mape", "rmse", "projection", "trend"]
        if any(k in query_lower for k in predictive_keywords):
            try:
                # Fetch latest accuracy stats
                stats = self.db.query(PredictionStatistic).order_by(PredictionStatistic.created_at.desc()).first()
                if stats:
                    sources.append("Predictive Performance Registry")
                    stats_ctx = (
                        f"Predictive Intelligence Model Performance:\n"
                        f"  - Overall Forecast Accuracy: {stats.avg_accuracy_pct:.2f}%\n"
                        f"  - MAPE: {stats.mape:.2f}% | RMSE: {stats.rmse:.2f}\n"
                        f"  - Active Predictive Risks: {stats.active_alerts_count} high/critical alerts\n"
                    )
                    context_parts.append(stats_ctx.strip())

                # Fetch latest high risk predictions
                high_risks = self.db.query(PredictionResult).filter(
                    PredictionResult.risk_level.in_(["High", "Critical"])
                ).order_by(PredictionResult.created_at.desc()).limit(5).all()
                
                if high_risks:
                    sources.append("Unified Predictions Database")
                    risks_ctx = "Predicted High/Critical Supply Chain Risks:\n"
                    for hr in high_risks:
                        risks_ctx += (
                            f"  - [{hr.risk_level}] {hr.prediction_type} on entity {hr.target_entity_id} "
                            f"at {hr.prediction_date.strftime('%Y-%m-%d') if hr.prediction_date else 'N/A'}. "
                            f"Predicted value: {hr.predicted_value} (Confidence: {hr.confidence_score}%)\n"
                        )
                    context_parts.append(risks_ctx.strip())

                # Fetch what-if scenarios
                scenarios = self.db.query(WhatIfScenario).order_by(WhatIfScenario.created_at.desc()).limit(3).all()
                if scenarios:
                    sources.append("Simulated What-If Scenarios")
                    scenarios_ctx = "Recent Simulated Supply Chain Shocks & Impacts:\n"
                    for s in scenarios:
                        scenarios_ctx += (
                            f"  - Scenario: '{s.scenario_name}' | Revenue Impact: ${s.predicted_revenue_impact:,.2f} | "
                            f"Cash Flow Impact: ${s.predicted_cash_flow_impact:,.2f}\n"
                            f"    Recommendation: {s.recommendations}\n"
                        )
                    context_parts.append(scenarios_ctx.strip())

            except Exception as e:
                logger.error(f"Error compiling predictive intelligence RAG context: {e}", exc_info=True)

        # ==================== PHASE 16.5: ENTERPRISE PLATFORM STABILIZATION GROUNDING ====================
        enterprise_keywords = ["health", "readiness", "fail", "notification", "jimjam", "oreo", "memory", "activity", "audit", "trace", "explain", "quality", "timeline"]
        if any(k in query_lower for k in enterprise_keywords):
            try:
                # 1. System Health
                health = self.db.query(SystemHealth).order_by(SystemHealth.created_at.desc()).first()
                if health:
                    sources.append("System Health Log")
                    health_ctx = (
                        f"System Health Status:\n"
                        f"  - Platform Health Score: {health.overall_health_score:.1f}/100\n"
                        f"  - CPU: {health.cpu_utilization}% | Memory: {health.memory_utilization}% | Disk: {health.disk_utilization}%\n"
                        f"  - Database: {health.database_status} (Latency: {health.api_response_time_ms}ms) | WebSocket: {health.websocket_status}\n"
                    )
                    context_parts.append(health_ctx.strip())

                # 2. Platform Readiness
                readiness = self.db.query(PlatformReadiness).order_by(PlatformReadiness.created_at.desc()).first()
                if readiness:
                    sources.append("Platform Readiness Log")
                    readiness_ctx = (
                        f"Platform Enterprise Readiness:\n"
                        f"  - Overall Score: {readiness.overall_score:.1f}%\n"
                        f"  - Backend: {readiness.backend_score}% | Frontend: {readiness.frontend_score}% | DB: {readiness.database_score}%\n"
                        f"  - AI Coverage: {readiness.ai_score}% | Security: {readiness.security_score}%\n"
                    )
                    context_parts.append(readiness_ctx.strip())

                # 3. Failed/Unstable Agents
                bad_agents = self.db.query(AgentHealth).filter(
                    or_(AgentHealth.status == "Failed", AgentHealth.health < 90.0)
                ).all()
                if bad_agents:
                    sources.append("Agent Performance Registry")
                    agent_ctx = "Unstable/Degraded AI Agents:\n"
                    for a in bad_agents:
                        agent_ctx += f"  - Agent: {a.agent_name} | Health: {a.health}% | Status: {a.status} | Failed Tasks: {a.tasks_failed}\n"
                    context_parts.append(agent_ctx.strip())

                # 4. Critical Notifications
                critical_notifs = self.db.query(EnterpriseNotification).filter(
                    EnterpriseNotification.severity.in_(["Critical", "Emergency"]),
                    EnterpriseNotification.status == "Unread"
                ).order_by(EnterpriseNotification.created_at.desc()).limit(5).all()
                
                if critical_notifs:
                    sources.append("Enterprise Notifications Log")
                    notif_ctx = "Critical Unresolved Notifications:\n"
                    for n in critical_notifs:
                        notif_ctx += f"  - [{n.severity}] Source: {n.source} | Message: {n.message} (Logged: {n.created_at.strftime('%Y-%m-%d %H:%M')})\n"
                    context_parts.append(notif_ctx.strip())

                # 5. Shared Memory (AI Decisions)
                decisions = self.db.query(SharedMemory).order_by(SharedMemory.created_at.desc()).limit(5).all()
                if decisions:
                    sources.append("Shared Memory Registry")
                    mem_ctx = "Recent Centralized AI Agent Decisions:\n"
                    for d in decisions:
                        mem_ctx += f"  - Agent: {d.agent_name} | Decision: {d.decision} | Reason: {d.reason} (Result: {d.result})\n"
                    context_parts.append(mem_ctx.strip())

                # 6. Oreo keyword filtering
                if "oreo" in query_lower:
                    oreo_prods = self.db.query(Product).filter(
                        or_(Product.name.like("%Oreo%"), Product.sku.like("%Oreo%"))
                    ).all()
                    
                    if oreo_prods:
                        sources.append("Oreo Specific Catalog Searches")
                        oreo_ctx = "Oreo Related Entities in Warehouse:\n"
                        for op in oreo_prods:
                            stock = op.inventory.quantity_on_hand if op.inventory else 0
                            oreo_ctx += f"  - Product: {op.name} (SKU: {op.sku}) | Stock: {stock} units | Price: ${op.price:.2f}\n"
                        context_parts.append(oreo_ctx.strip())


            except Exception as e:
                logger.error(f"Error compiling enterprise stabilization RAG context: {e}", exc_info=True)

        # ==================== PHASE 17: MULTI-WAREHOUSE NETWORK GROUNDING ====================
        network_keywords = ["warehouse", "transfer", "network", "excess", "shortage", "stock", "alert",
                            "rebalance", "balance", "surplus", "deficit", "chennai", "bangalore",
                            "hyderabad", "delhi", "coimbatore", "salem", "route", "logistics"]
        if any(k in query_lower for k in network_keywords):
            try:
                # 1. Warehouse Network Status
                sources.append("Warehouse Network Status")
                whs = self.db.query(Warehouse).all()
                if whs:
                    wh_ctx = "Enterprise Warehouse Network Nodes:\n"
                    for w in whs:
                        h = self.db.query(WarehouseHealth).filter(WarehouseHealth.warehouse_id == w.id).order_by(WarehouseHealth.date.desc()).first()
                        h_score = h.overall_health_score if h else 100.0
                        wh_ctx += f"  - ID: {w.id} | {w.name} ({w.location}) | Status: {w.status} | Health Score: {h_score:.1f}% | Coords: ({w.latitude}, {w.longitude})\n"
                    context_parts.append(wh_ctx.strip())

                # 2. Active transfers
                transfers = self.db.query(WarehouseTransferRequest).filter(
                    WarehouseTransferRequest.status.in_(["Pending_Approval", "Approved", "Transit"])
                ).all()
                if transfers:
                    sources.append("Active Network Stock Transfers")
                    tr_ctx = "Active Warehouse Stock Transfers:\n"
                    for t in transfers:
                        p_info = ", ".join([f"{item.product.name} ({item.quantity} units)" for item in t.items])
                        tr_ctx += f"  - Request #{t.id}: Source: {t.source_warehouse.name} -> Dest: {t.destination_warehouse.name} | Items: {p_info} | Status: {t.status} | Urgency: {t.urgency} | Cost: ${t.shipping_cost:.2f}\n"
                    context_parts.append(tr_ctx.strip())

                # 3. AI Stock Balancing Recommendations
                from app.core.network.stock_balancing_engine import StockBalancingEngine
                balancing_recs = StockBalancingEngine.analyze_imbalances(self.db)
                if balancing_recs:
                    sources.append("AI Network Stock Balancing Recommendations")
                    rec_ctx = "AI Recommended Stock Transfers:\n"
                    for r in balancing_recs[:5]:
                        rec_ctx += f"  - Recommend transferring {r['quantity']} units of {r['product_name']} ({r['product_sku']}) from {r['source_warehouse_name']} to {r['destination_warehouse_name']} (Reason: {r['reason']}). Urgency: {r['urgency']}\n"
                    context_parts.append(rec_ctx.strip())

                # 4. Active Network Alerts
                alerts = self.db.query(WarehouseNetworkAlert).filter(WarehouseNetworkAlert.resolved == False).all()
                if alerts:
                    sources.append("Enterprise Network Alerts")
                    al_ctx = "Active Network Risk Alerts:\n"
                    for al in alerts:
                        al_ctx += f"  - [{al.severity}] {al.message} (Logged: {al.timestamp.strftime('%Y-%m-%d %H:%M') if al.timestamp else 'N/A'})\n"
                    context_parts.append(al_ctx.strip())

            except Exception as e:
                logger.error(f"Error compiling network grounding context: {e}", exc_info=True)

        full_context = "\n\n".join(context_parts)
        return full_context, list(set(sources))
