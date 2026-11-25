from typing import Annotated, Literal
from uuid import UUID, uuid4

from fastapi import APIRouter, Depends, Query, Request, Response, status
from pydantic import BaseModel, ConfigDict, EmailStr, Field
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.rate_limit import limit_requests
from app.models.models import PublicInquiry
from app.routers.auth import check_role

router = APIRouter(prefix="/public", tags=["Public website"])


class InquiryRequest(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")

    purpose: Literal["contact", "demo"]
    name: Annotated[str, Field(min_length=2, max_length=100)]
    email: EmailStr
    organization: Annotated[str, Field(max_length=160)] = ""
    message: Annotated[str, Field(min_length=10, max_length=2000)]
    consent: Literal[True]


class InquiryReceipt(BaseModel):
    reference: UUID


@router.post("/inquiries", status_code=status.HTTP_201_CREATED, response_model=InquiryReceipt)
def submit_inquiry(request: Request, inquiry: InquiryRequest, db: Session = Depends(get_db)):
    limit_requests(request, "public-inquiries", count=6, seconds=600)
    reference = uuid4()
    db.add(PublicInquiry(
        reference=str(reference), purpose=inquiry.purpose, name=inquiry.name,
        email=inquiry.email, organization=inquiry.organization or None, message=inquiry.message,
    ))
    db.commit()
    return InquiryReceipt(reference=reference)


@router.get("/inquiries", dependencies=[Depends(check_role(["admin"]))])
def list_inquiries(response: Response, db: Session = Depends(get_db), limit: int = Query(50, ge=1, le=100),
                   offset: int = Query(0, ge=0), purpose: Literal["contact", "demo"] | None = None):
    response.headers["Cache-Control"] = "private, no-store"
    entries = db.query(PublicInquiry)
    if purpose:
        entries = entries.filter(PublicInquiry.purpose == purpose)
    rows = entries.order_by(PublicInquiry.created_at.desc(), PublicInquiry.reference).offset(offset).limit(limit + 1).all()
    return {"items": [{
        "reference": row.reference, "purpose": row.purpose, "name": row.name,
        "email": row.email, "organization": row.organization, "message": row.message,
        "created_at": row.created_at,
    } for row in rows[:limit]], "has_more": len(rows) > limit}
