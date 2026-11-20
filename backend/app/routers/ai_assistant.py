from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session
from typing import List, Dict, Any
from pydantic import BaseModel
from datetime import datetime
import os

from app.core.database import get_db
from app.models import models
from app.routers.auth import get_current_user, check_role
from app.services.llm_service import LLMService
from app.services.rag_retriever import RAGRetriever
from app.services.explanation_engine import ExplanationEngine
from app.services.reporting_engine import ReportingEngine
from app.models.models import PlatformSetting, GeneratedReport, InsightOfTheDay

router = APIRouter(prefix="/ai", tags=["AI Assistant"])

# Role access helpers
write_access = check_role(["admin", "manager"])

# Schemas
class ChatRequest(BaseModel):
    message: str

class ChatResponse(BaseModel):
    text: str
    confidence_score: float
    sources: List[str]
    provider: str

class ExplanationResponse(BaseModel):
    text: str
    confidence_score: float
    sources: List[str]
    provider: str

class ReportRequest(BaseModel):
    report_type: str # e.g. Inventory, Cost, Risk, Procurement, Forecast
    file_format: str # PDF, EXCEL, CSV

class SettingUpdateRequest(BaseModel):
    setting_key: str
    setting_value: str

# Endpoints
@router.post("/chat", response_model=ChatResponse)
def ai_chat(
    req: ChatRequest,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    retriever = RAGRetriever(db)
    llm = LLMService(db)
    
    # Retrieve grounded context from DB
    context, sources = retriever.retrieve_context(req.message)
    
    system_prompt = (
        "You are the NeuroStackX (NSX) Generative AI Executive Assistant.\n"
        "Your task is to answer warehouse management questions.\n"
        "You MUST base your responses on the retrieved database context provided below.\n"
        "Be factual, precise, cite your sources, and output in clean markdown format."
    )
    
    prompt = (
        f"User Question: {req.message}\n\n"
        f"Retrieved Context:\n{context}\n\n"
        f"Response:"
    )
    
    res = llm.generate_response(prompt, system_prompt)
    res["sources"] = list(set(res["sources"] + sources))
    return res

@router.get("/explain-decision/{id}", response_model=ExplanationResponse)
def explain_decision(
    id: int,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    engine = ExplanationEngine(db)
    res = engine.explain_decision(id)
    if "error" in res:
        raise HTTPException(status_code=404, detail=res["error"])
    return res

@router.get("/explain-procurement/{id}", response_model=ExplanationResponse)
def explain_procurement(
    id: int,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    engine = ExplanationEngine(db)
    res = engine.explain_procurement(id)
    if "error" in res:
        raise HTTPException(status_code=404, detail=res["error"])
    return res

@router.get("/explain-agent/{agent}", response_model=ExplanationResponse)
def explain_agent(
    agent: str,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    engine = ExplanationEngine(db)
    res = engine.explain_agent(agent)
    if "error" in res:
        raise HTTPException(status_code=404, detail=res["error"])
    return res

@router.get("/executive-summary")
def get_executive_summary(
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    engine = ReportingEngine(db)
    return engine.generate_executive_summary_json()

@router.get("/insights")
def get_daily_insights(
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    # Retrieve insights from db
    insights = db.query(InsightOfTheDay).order_by(InsightOfTheDay.created_at.desc()).limit(10).all()
    if not insights:
        # Create a default seed insight if none exists
        default_insight = InsightOfTheDay(
            insight_text="Strategic Insight: XGBoost demand forecast expects grain product consumption to increase by 14% over the next two weeks. Reorder buffer safety stocks are being adjusted dynamically."
        )
        db.add(default_insight)
        db.commit()
        db.refresh(default_insight)
        insights = [default_insight]
    return insights

@router.post("/generate-report")
def generate_report(
    req: ReportRequest,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(write_access)
):
    engine = ReportingEngine(db)
    try:
        report = engine.generate_report_file(req.report_type, req.file_format, current_user.username)
        return report
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/reports")
def get_reports(
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    return db.query(GeneratedReport).order_by(GeneratedReport.generated_at.desc()).all()

@router.get("/reports/download/{id}")
def download_report(
    id: int,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    report = db.query(GeneratedReport).filter(GeneratedReport.id == id).first()
    if not report:
        raise HTTPException(status_code=404, detail="Report not found")
        
    if not os.path.exists(report.file_path):
        raise HTTPException(status_code=404, detail=f"File not found on server disk: {report.file_path}")
        
    filename = os.path.basename(report.file_path)
    return FileResponse(
        report.file_path,
        media_type="application/octet-stream",
        filename=filename
    )

@router.get("/settings")
def get_settings(
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    settings = db.query(PlatformSetting).all()
    # Check if empty, seed defaults
    if not settings:
        seed_mode = PlatformSetting(setting_key="autonomous_mode", setting_value="MANUAL")
        seed_provider = PlatformSetting(setting_key="ai_provider", setting_value="MOCK")
        seed_reports = PlatformSetting(setting_key="report_generation_enabled", setting_value="TRUE")
        db.add_all([seed_mode, seed_provider, seed_reports])
        db.commit()
        settings = db.query(PlatformSetting).all()
    return {s.setting_key: s.setting_value for s in settings}

@router.post("/settings")
def update_setting(
    req: SettingUpdateRequest,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(write_access)
):
    setting = db.query(PlatformSetting).filter(PlatformSetting.setting_key == req.setting_key).first()
    if not setting:
        setting = PlatformSetting(setting_key=req.setting_key, setting_value=req.setting_value)
        db.add(setting)
    else:
        setting.setting_value = req.setting_value
    db.commit()
    db.refresh(setting)
    return {"setting_key": setting.setting_key, "setting_value": setting.setting_value}
