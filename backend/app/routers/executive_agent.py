from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List
from app.core.database import get_db
from app.models import models
from app.agents.executive_agent.service import ExecutiveAgentService
from app.agents.executive_agent.schemas import (
    ExecutiveDecisionResponse,
    ExecutiveDecisionStatusUpdate,
    ExecutiveConflictResponse,
    ExecutiveSimulationResponse,
    ExecutiveKnowledgeBaseResponse,
    ExecutiveRunResponse
)
from app.routers.auth import get_current_user, check_role

router = APIRouter()

write_access = check_role(["admin", "manager"])

@router.post("/run")
def run_executive_agent(
    db: Session = Depends(get_db),
    current_user: models.User = Depends(write_access)
):
    """Runs the Executive Decision Agent for all products"""
    service = ExecutiveAgentService(db)
    from app.models.models import Product
    products = db.query(Product).all()
    
    decisions = []
    conflicts = []
    simulations = []
    
    for p in products:
        try:
            res = service.run_for_product(p.id)
            if res:
                decisions.append(res["decision"])
                conflicts.extend(res["conflicts"])
                simulations.extend(res["simulations"])
        except Exception as e:
            # Log but don't fail entire run if one product fails
            import logging
            logging.getLogger("executive_agent").warning(f"Failed for product {p.id}: {e}")
            
    return {
        "summary": {
            "total_decisions": len(decisions),
            "total_conflicts_resolved": len(conflicts),
            "total_simulations": len(simulations)
        },
        "decisions": decisions,
        "conflicts": conflicts,
        "simulations": simulations
    }

@router.get("/decisions", response_model=List[ExecutiveDecisionResponse])
def get_all_decisions(
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    """List all executive decisions enriched with product metadata and spatial locations"""
    service = ExecutiveAgentService(db)
    decisions = service.get_decisions()
    
    enriched = []
    for d in decisions:
        item = ExecutiveDecisionResponse.from_orm(d)
        if d.product_id and d.product:
            item.product_name = d.product.name
            item.product_sku = d.product.sku
            item.rack_location = d.product.rack_location
        elif d.product_id:
            prod = db.query(models.Product).filter(models.Product.id == d.product_id).first()
            if prod:
                item.product_name = prod.name
                item.product_sku = prod.sku
                item.rack_location = prod.rack_location
        enriched.append(item)
    return enriched

@router.get("/decisions/{id}", response_model=ExecutiveDecisionResponse)
def get_decision_by_id(
    id: int,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    """Fetch a single executive decision by ID"""
    decision = db.query(models.ExecutiveDecision).filter(models.ExecutiveDecision.id == id).first()
    if not decision:
        raise HTTPException(status_code=404, detail="Executive Decision not found")
    item = ExecutiveDecisionResponse.from_orm(decision)
    if decision.product_id and decision.product:
        item.product_name = decision.product.name
        item.product_sku = decision.product.sku
        item.rack_location = decision.product.rack_location
    return item

@router.put("/decisions/{id}/status", response_model=ExecutiveDecisionResponse)
def update_decision_status(
    id: int,
    status_update: ExecutiveDecisionStatusUpdate,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(write_access)
):
    """Update status of an Executive Decision (Approved, Rejected, Executed)"""
    decision = db.query(models.ExecutiveDecision).filter(models.ExecutiveDecision.id == id).first()
    if not decision:
        raise HTTPException(status_code=404, detail="Executive Decision not found")
    decision.status = status_update.status
    db.commit()
    db.refresh(decision)
    item = ExecutiveDecisionResponse.from_orm(decision)
    if decision.product_id and decision.product:
        item.product_name = decision.product.name
        item.product_sku = decision.product.sku
        item.rack_location = decision.product.rack_location
    return item

@router.put("/decisions/{id}/approve", response_model=ExecutiveDecisionResponse)
def approve_decision(
    id: int,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(write_access)
):
    """Approve an executive decision"""
    decision = db.query(models.ExecutiveDecision).filter(models.ExecutiveDecision.id == id).first()
    if not decision:
        raise HTTPException(status_code=404, detail="Executive Decision not found")
    decision.status = "Approved"
    db.commit()
    db.refresh(decision)
    item = ExecutiveDecisionResponse.from_orm(decision)
    if decision.product_id and decision.product:
        item.product_name = decision.product.name
        item.product_sku = decision.product.sku
        item.rack_location = decision.product.rack_location
    return item

@router.put("/decisions/{id}/reject", response_model=ExecutiveDecisionResponse)
def reject_decision(
    id: int,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(write_access)
):
    """Reject an executive decision"""
    decision = db.query(models.ExecutiveDecision).filter(models.ExecutiveDecision.id == id).first()
    if not decision:
        raise HTTPException(status_code=404, detail="Executive Decision not found")
    decision.status = "Rejected"
    db.commit()
    db.refresh(decision)
    item = ExecutiveDecisionResponse.from_orm(decision)
    if decision.product_id and decision.product:
        item.product_name = decision.product.name
        item.product_sku = decision.product.sku
        item.rack_location = decision.product.rack_location
    return item

@router.get("/product/{id}", response_model=List[ExecutiveDecisionResponse])
def get_decisions_for_product(
    id: int, 
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    """Decision history for a product"""
    from app.models.models import ExecutiveDecision
    return db.query(ExecutiveDecision).filter(ExecutiveDecision.product_id == id).order_by(ExecutiveDecision.created_at.desc()).all()

@router.get("/high-priority", response_model=List[ExecutiveDecisionResponse])
def get_high_priority_decisions(
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    """List only Critical and High priority decisions"""
    from app.models.models import ExecutiveDecision
    return db.query(ExecutiveDecision).filter(ExecutiveDecision.priority.in_(["Critical", "High"])).order_by(ExecutiveDecision.created_at.desc()).all()

@router.get("/conflicts", response_model=List[ExecutiveConflictResponse])
def get_conflicts(
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    """List conflict history"""
    service = ExecutiveAgentService(db)
    return service.get_conflicts()

@router.get("/simulations", response_model=List[ExecutiveSimulationResponse])
def get_simulations(
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    """List simulation results"""
    service = ExecutiveAgentService(db)
    return service.get_simulations()

@router.get("/knowledge-base", response_model=List[ExecutiveKnowledgeBaseResponse])
def get_knowledge_base(
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    """List knowledge base history"""
    service = ExecutiveAgentService(db)
    return service.get_knowledge_base()
