import re

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.routers.auth import check_role, get_current_user
from app.vision.schemas import (
    TrainStatusResponse, 
    ScanResponse, 
    VisionStatusResponse, 
    VisionStatisticsResponse,
    VisionDetectionSchema,
    VisionAuditSchema,
    VisionCaptureRequest
)
from app.vision.service import vision_agent_service
from app.vision.database_service import database_service
from app.vision.audit_service import audit_service
from typing import List

router = APIRouter(prefix="/api/vision", tags=["Vision Intelligence"], dependencies=[Depends(get_current_user)])
vision_operator = check_role(["admin", "manager"])

@router.post("/train", dependencies=[Depends(check_role(["admin"]))])
def train_model():
    return vision_agent_service.train_model()

@router.get("/train/status", response_model=TrainStatusResponse)
def training_status():
    status = vision_agent_service.get_training_status()
    return status

@router.post("/start", dependencies=[Depends(vision_operator)])
def start_webcam():
    res = vision_agent_service.start_webcam()
    if res["status"] == "error":
        raise HTTPException(status_code=500, detail=res["message"])
    return res

@router.post("/stop", dependencies=[Depends(vision_operator)])
def stop_webcam():
    return vision_agent_service.stop_webcam()

@router.post("/scan", response_model=ScanResponse, dependencies=[Depends(vision_operator)])
def single_frame_scan(db: Session = Depends(get_db)):
    res = vision_agent_service.single_frame_scan(db)
    if isinstance(res, dict) and "error" in res:
        raise HTTPException(status_code=res["status_code"], detail=res["error"])
    return res

@router.post("/capture", response_model=ScanResponse, dependencies=[Depends(vision_operator)])
def capture_scan(req: VisionCaptureRequest, db: Session = Depends(get_db)):
    res = vision_agent_service.capture_scan(db, req)
    if isinstance(res, dict) and "error" in res:
        raise HTTPException(status_code=res["status_code"], detail=res["error"])
    return res

@router.get("/captures/{filename}", include_in_schema=False)
def get_capture(filename: str):
    if not re.fullmatch(r"capture_\d{8}_\d{6}_[a-f0-9]{6}\.jpg", filename):
        raise HTTPException(status_code=404, detail="Capture not found.")
    capture = database_service.images_dir / filename
    if not capture.is_file() or capture.is_symlink():
        raise HTTPException(status_code=404, detail="Capture not found.")
    return FileResponse(capture, media_type="image/jpeg", headers={"Cache-Control": "private, no-store"})


@router.get("/detections", response_model=List[VisionDetectionSchema])
def get_detections(limit: int = Query(default=50, ge=1, le=200), db: Session = Depends(get_db)):
    return audit_service.get_recent_detections(db, limit)

@router.get("/audits", response_model=List[VisionAuditSchema])
def get_audits(limit: int = Query(default=50, ge=1, le=200), db: Session = Depends(get_db)):
    return audit_service.get_recent_audits(db, limit)

@router.get("/status", response_model=VisionStatusResponse)
def system_status():
    return vision_agent_service.get_system_status()

@router.get("/statistics", response_model=VisionStatisticsResponse)
def get_statistics(db: Session = Depends(get_db)):
    return audit_service.get_statistics(db)
