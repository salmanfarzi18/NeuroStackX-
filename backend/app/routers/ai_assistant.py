from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session
from typing import List, Literal
from pydantic import BaseModel, Field
from pathlib import Path
from datetime import date, datetime, timezone

from app.core.database import get_db
from app.models import models
from app.routers.auth import get_current_user, check_role
from app.services.warehouse_assistant import answer_question
from app.services.gemini_chat import answer_general
from app.services.explanation_engine import ExplanationEngine
from app.services.reporting_engine import ReportingEngine
from app.services.llm_service import LLMService
from app.models.models import PlatformSetting, GeneratedReport, InsightOfTheDay

router = APIRouter(prefix="/ai", tags=["AI Assistant"])

# Role access helpers
write_access = check_role(["admin", "manager"])

# Schemas
class ChatTurn(BaseModel):
    role: Literal["user", "assistant"]
    content: str = Field(min_length=1, max_length=2000)


class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=1000)
    history: list[ChatTurn] = Field(default_factory=list, max_length=8)
    mode: Literal["warehouse", "general"] | None = None

class ChatResponse(BaseModel):
    text: str
    confidence_score: float | None
    sources: List[str]
    provider: str
    route: Literal["warehouse"] | None = None
    actions: list[Literal["inventory", "recommendations", "expiry", "forecasts", "incidents"]] = Field(default_factory=list)

class ExplanationResponse(BaseModel):
    text: str
    confidence_score: float | None
    sources: List[str]
    provider: str

class ReportRequest(BaseModel):
    report_type: Literal["Inventory", "Financial"]
    file_format: Literal["PDF", "EXCEL", "CSV"]
    start_date: date | None = None
    end_date: date | None = None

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
    if not req.message.strip():
        raise HTTPException(status_code=422, detail="Enter a question.")
    history = [turn.model_dump() for turn in req.history]
    if req.mode == "general":
        return answer_general(req.message.strip(), history)
    return answer_question(db, req.message.strip(), history, warehouse_only=req.mode == "warehouse")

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
    return db.query(InsightOfTheDay).order_by(InsightOfTheDay.created_at.desc()).limit(10).all()

@router.post("/generate-report")
def generate_report(
    req: ReportRequest,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(write_access)
):
    if req.report_type == "Financial" and (
        req.start_date is None or req.end_date is None
        or not req.start_date <= req.end_date <= datetime.now(timezone.utc).date()
        or (req.end_date - req.start_date).days >= 366
    ):
        raise HTTPException(status_code=422, detail="Choose an ordered date range of up to 366 days ending today or earlier.")
    engine = ReportingEngine(db)
    try:
        report = engine.generate_report_file(
            req.report_type, req.file_format, current_user.username, start_date=req.start_date, end_date=req.end_date,
        )
        return {"id": report.id, "status": report.status}
    except (OSError, ValueError) as error:
        raise HTTPException(status_code=503, detail="The report could not be generated.") from error

@router.get("/reports")
def get_reports(
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    reports = db.query(GeneratedReport)
    if current_user.role != "admin":
        reports = reports.filter(GeneratedReport.generated_by == current_user.username)
    return [{
        "id": report.id, "report_name": report.report_name, "report_type": report.report_type,
        "generated_by": report.generated_by, "generated_at": report.generated_at,
        "status": report.status, "file_path": Path(report.file_path).name,
    } for report in reports.order_by(GeneratedReport.generated_at.desc()).limit(100)]

@router.get("/reports/download/{id}")
def download_report(
    id: int,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    report = db.query(GeneratedReport).filter(GeneratedReport.id == id).first()
    if not report or (current_user.role != "admin" and report.generated_by != current_user.username):
        raise HTTPException(status_code=404, detail="Report not found")
    reports_dir = Path(ReportingEngine(db).reports_dir).resolve()
    file_path = reports_dir / Path(report.file_path).name
    if not file_path.is_file() or file_path.is_symlink():
        raise HTTPException(status_code=404, detail="Report file not found")
    return FileResponse(
        file_path,
        media_type="application/octet-stream",
        filename=file_path.name,
        headers={"Cache-Control": "private, no-store"},
    )

@router.get("/settings")
def get_settings(
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    settings = db.query(PlatformSetting).all()
    defaults = {"autonomous_mode": "MANUAL", "ai_provider": LLMService(db).provider.upper(), "report_generation_enabled": "TRUE"}
    return {**defaults, **{s.setting_key: s.setting_value for s in settings if s.setting_key in defaults}}

@router.post("/settings")
def update_setting(
    req: SettingUpdateRequest,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(check_role(["admin"]))
):
    supported = {
        "autonomous_mode": {"MANUAL", "SEMI_AUTONOMOUS"},
        "ai_provider": {"LOCAL", "OPENAI", "UNAVAILABLE"},
        "report_generation_enabled": {"TRUE", "FALSE"},
    }
    if req.setting_value not in supported.get(req.setting_key, set()):
        raise HTTPException(status_code=422, detail="This setting or value is unavailable.")
    setting = db.query(PlatformSetting).filter(PlatformSetting.setting_key == req.setting_key).first()
    if not setting:
        setting = PlatformSetting(setting_key=req.setting_key, setting_value=req.setting_value)
        db.add(setting)
    else:
        setting.setting_value = req.setting_value
    db.commit()
    db.refresh(setting)
    return {"setting_key": setting.setting_key, "setting_value": setting.setting_value}
