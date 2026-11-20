"""
Phase 18 – Business Intelligence API Router
All /api/business/* endpoints.
"""

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.agents.business_intelligence.service import BusinessIntelligenceService
from app.agents.business_intelligence.financial_analytics_engine import FinancialAnalyticsEngine
from app.agents.business_intelligence.kpi_engine import KPIEngine
from app.agents.business_intelligence.ai_insights_engine import AIInsightsEngine
from app.agents.business_intelligence.report_generator import ReportGenerator
from app.agents.business_intelligence.benchmark_engine import BenchmarkEngine
from app.agents.business_intelligence.cost_optimizer import CostOptimizer
from app.agents.business_intelligence.revenue_optimizer import RevenueOptimizer
from app.agents.business_intelligence.sustainability_service import SustainabilityService
from app.agents.business_intelligence.board_meeting_service import BoardMeetingService
from app.agents.business_intelligence.alert_engine import AlertEngine
from typing import Optional
from datetime import datetime
import logging

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/business", tags=["Phase 18 – Business Intelligence"])


def get_bi_service(db: Session = Depends(get_db)) -> BusinessIntelligenceService:
    return BusinessIntelligenceService(db)


# ─────────────────────────────────────────────────────────────────
# MODULE 1 – Master Dashboard
# ─────────────────────────────────────────────────────────────────
@router.get("/dashboard")
async def get_bi_dashboard(db: Session = Depends(get_db)):
    """Enterprise Business Intelligence master dashboard."""
    try:
        svc = BusinessIntelligenceService(db)
        return svc.get_master_dashboard()
    except Exception as e:
        logger.error(f"GET /business/dashboard error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# ─────────────────────────────────────────────────────────────────
# CEO Dashboard
# ─────────────────────────────────────────────────────────────────
@router.get("/dashboard/ceo")
async def get_ceo_dashboard(db: Session = Depends(get_db)):
    """CEO executive dashboard."""
    try:
        svc = BusinessIntelligenceService(db)
        return svc.get_ceo_dashboard()
    except Exception as e:
        logger.error(f"GET /business/dashboard/ceo error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# ─────────────────────────────────────────────────────────────────
# CFO Dashboard
# ─────────────────────────────────────────────────────────────────
@router.get("/dashboard/cfo")
async def get_cfo_dashboard(db: Session = Depends(get_db)):
    """CFO financial dashboard."""
    try:
        svc = BusinessIntelligenceService(db)
        return svc.get_cfo_dashboard()
    except Exception as e:
        logger.error(f"GET /business/dashboard/cfo error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# ─────────────────────────────────────────────────────────────────
# COO Dashboard
# ─────────────────────────────────────────────────────────────────
@router.get("/dashboard/coo")
async def get_coo_dashboard(db: Session = Depends(get_db)):
    """COO operational dashboard."""
    try:
        svc = BusinessIntelligenceService(db)
        return svc.get_coo_dashboard()
    except Exception as e:
        logger.error(f"GET /business/dashboard/coo error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# ─────────────────────────────────────────────────────────────────
# Supply Chain Dashboard
# ─────────────────────────────────────────────────────────────────
@router.get("/dashboard/supply-chain")
async def get_supply_chain_dashboard(db: Session = Depends(get_db)):
    """Supply Chain director dashboard."""
    try:
        svc = BusinessIntelligenceService(db)
        return svc.get_supply_chain_dashboard()
    except Exception as e:
        logger.error(f"GET /business/dashboard/supply-chain error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# ─────────────────────────────────────────────────────────────────
# MODULE 6 – KPI Engine
# ─────────────────────────────────────────────────────────────────
@router.get("/kpis")
async def get_kpis(db: Session = Depends(get_db)):
    """All enterprise KPIs."""
    try:
        engine = KPIEngine(db)
        return {
            "kpis": engine.get_all_kpis(),
            "financial_health_score": engine.financial_health_score(),
            "enterprise_readiness_score": engine.enterprise_readiness_score(),
            "generated_at": datetime.utcnow().isoformat(),
        }
    except Exception as e:
        logger.error(f"GET /business/kpis error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# ─────────────────────────────────────────────────────────────────
# MODULE 8 – Financial Analytics
# ─────────────────────────────────────────────────────────────────
@router.get("/financial")
async def get_financial_analytics(
    period: Optional[str] = Query("monthly", description="daily, weekly, monthly, quarterly, annual"),
    db: Session = Depends(get_db)
):
    """Full financial analytics summary."""
    try:
        engine = FinancialAnalyticsEngine(db)
        from app.agents.business_intelligence.report_generator import PERIOD_MAP
        days = PERIOD_MAP.get(period, 30)
        from datetime import timedelta
        period_end = datetime.utcnow()
        period_start = period_end - timedelta(days=days)
        return engine.get_full_financial_summary(period_start, period_end)
    except Exception as e:
        logger.error(f"GET /business/financial error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# ─────────────────────────────────────────────────────────────────
# MODULE 9 – Reports
# ─────────────────────────────────────────────────────────────────
@router.get("/reports")
async def get_report(
    report_type: Optional[str] = Query("monthly", description="daily, weekly, monthly, quarterly, annual"),
    db: Session = Depends(get_db)
):
    """Generate an executive report."""
    try:
        gen = ReportGenerator(db)
        return gen.generate_report(report_type)
    except Exception as e:
        logger.error(f"GET /business/reports error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/generate-report")
async def generate_report(
    report_type: str = Query("monthly"),
    db: Session = Depends(get_db)
):
    """Generate and return an executive report."""
    try:
        gen = ReportGenerator(db)
        return gen.generate_report(report_type)
    except Exception as e:
        logger.error(f"POST /business/generate-report error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# ─────────────────────────────────────────────────────────────────
# MODULE 16 – Scorecards
# ─────────────────────────────────────────────────────────────────
@router.get("/scorecards")
async def get_scorecards(db: Session = Depends(get_db)):
    """Enterprise scorecard with all category scores."""
    try:
        svc = BusinessIntelligenceService(db)
        return svc.get_enterprise_scorecard()
    except Exception as e:
        logger.error(f"GET /business/scorecards error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# ─────────────────────────────────────────────────────────────────
# MODULE 7 – AI Insights
# ─────────────────────────────────────────────────────────────────
@router.get("/insights")
async def get_insights(db: Session = Depends(get_db)):
    """AI-generated business insights with explanations."""
    try:
        engine = AIInsightsEngine(db)
        insights = engine.generate_all_insights()
        return {
            "insights": insights,
            "total": len(insights),
            "generated_at": datetime.utcnow().isoformat(),
        }
    except Exception as e:
        logger.error(f"GET /business/insights error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# ─────────────────────────────────────────────────────────────────
# MODULE 11 – Benchmark
# ─────────────────────────────────────────────────────────────────
@router.get("/benchmark")
async def get_benchmark(db: Session = Depends(get_db)):
    """Full benchmark report (warehouses, suppliers, periods)."""
    try:
        engine = BenchmarkEngine(db)
        return engine.get_full_benchmark_report()
    except Exception as e:
        logger.error(f"GET /business/benchmark error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# ─────────────────────────────────────────────────────────────────
# MODULE 14 – Sustainability
# ─────────────────────────────────────────────────────────────────
@router.get("/sustainability")
async def get_sustainability(db: Session = Depends(get_db)):
    """Sustainability center data."""
    try:
        svc = SustainabilityService(db)
        return svc.get_full_sustainability_report()
    except Exception as e:
        logger.error(f"GET /business/sustainability error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# ─────────────────────────────────────────────────────────────────
# MODULE 17 – Alerts
# ─────────────────────────────────────────────────────────────────
@router.get("/alerts")
async def get_alerts(
    severity: Optional[str] = Query(None, description="Filter by severity: Info, Warning, Critical, Emergency"),
    db: Session = Depends(get_db)
):
    """Business alerts with severity filtering."""
    try:
        engine = AlertEngine(db)
        summary = engine.get_alert_summary()
        if severity:
            summary["alerts"] = [a for a in summary["alerts"] if a["severity"] == severity]
            summary["total"] = len(summary["alerts"])
        return summary
    except Exception as e:
        logger.error(f"GET /business/alerts error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# ─────────────────────────────────────────────────────────────────
# MODULE 12 – Cost Optimization
# ─────────────────────────────────────────────────────────────────
@router.get("/cost-optimization")
async def get_cost_optimization(db: Session = Depends(get_db)):
    """Cost optimization opportunities and recommendations."""
    try:
        engine = CostOptimizer(db)
        return engine.get_full_cost_analysis()
    except Exception as e:
        logger.error(f"GET /business/cost-optimization error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# ─────────────────────────────────────────────────────────────────
# MODULE 13 – Revenue Optimization
# ─────────────────────────────────────────────────────────────────
@router.get("/revenue-optimization")
async def get_revenue_optimization(db: Session = Depends(get_db)):
    """Revenue optimization opportunities."""
    try:
        engine = RevenueOptimizer(db)
        return engine.get_full_revenue_optimization()
    except Exception as e:
        logger.error(f"GET /business/revenue-optimization error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# ─────────────────────────────────────────────────────────────────
# MODULE 15 – Board Meeting
# ─────────────────────────────────────────────────────────────────
@router.get("/board-meeting")
async def get_board_meeting(
    meeting_type: Optional[str] = Query("weekly", description="daily, weekly, monthly"),
    db: Session = Depends(get_db)
):
    """Executive board meeting briefing."""
    try:
        svc = BoardMeetingService(db)
        return svc.prepare_board_meeting(meeting_type)
    except Exception as e:
        logger.error(f"GET /business/board-meeting error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# ─────────────────────────────────────────────────────────────────
# MODULE 18 – Executive AI Query
# ─────────────────────────────────────────────────────────────────
@router.get("/query")
async def executive_ai_query(
    q: str = Query(..., description="Executive natural language query"),
    db: Session = Depends(get_db)
):
    """Answer executive AI queries in natural language."""
    try:
        engine = AIInsightsEngine(db)
        return engine.answer_executive_query(q)
    except Exception as e:
        logger.error(f"GET /business/query error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# ─────────────────────────────────────────────────────────────────
# Health Check
# ─────────────────────────────────────────────────────────────────
@router.get("/health")
async def bi_health():
    """Business Intelligence platform health check."""
    return {
        "status": "online",
        "platform": "NeuroStackX Enterprise Business Intelligence",
        "phase": "Phase 18",
        "modules": 22,
        "timestamp": datetime.utcnow().isoformat(),
    }
