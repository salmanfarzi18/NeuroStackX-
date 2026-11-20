from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.core.database import get_db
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
from app.vision.audit_service import audit_service
from typing import List

router = APIRouter(prefix="/api/vision", tags=["Vision Intelligence"])

@router.post("/train")
def train_model():
    return vision_agent_service.train_model()

@router.get("/train/status", response_model=TrainStatusResponse)
def training_status():
    status = vision_agent_service.get_training_status()
    return status

@router.post("/start")
def start_webcam():
    res = vision_agent_service.start_webcam()
    if res["status"] == "error":
        raise HTTPException(status_code=500, detail=res["message"])
    return res

@router.post("/stop")
def stop_webcam():
    return vision_agent_service.stop_webcam()

@router.post("/scan", response_model=ScanResponse)
def single_frame_scan(db: Session = Depends(get_db)):
    res = vision_agent_service.single_frame_scan(db)
    if isinstance(res, dict) and "error" in res:
        raise HTTPException(status_code=500, detail=res["error"])
    return res

@router.post("/capture", response_model=ScanResponse)
def capture_scan(req: VisionCaptureRequest, db: Session = Depends(get_db)):
    res = vision_agent_service.capture_scan(db, req)
    if isinstance(res, dict) and "error" in res:
        raise HTTPException(status_code=500, detail=res["error"])
    return res

@router.get("/detections", response_model=List[VisionDetectionSchema])
def get_detections(limit: int = 50, db: Session = Depends(get_db)):
    return audit_service.get_recent_detections(db, limit)

@router.get("/audits", response_model=List[VisionAuditSchema])
def get_audits(limit: int = 50, db: Session = Depends(get_db)):
    return audit_service.get_recent_audits(db, limit)

@router.get("/status", response_model=VisionStatusResponse)
def system_status():
    return vision_agent_service.get_system_status()

@router.get("/statistics", response_model=VisionStatisticsResponse)
def get_statistics(db: Session = Depends(get_db)):
    return audit_service.get_statistics(db)
