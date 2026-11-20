from typing import Any, Dict, Optional, Generic, TypeVar
from pydantic import BaseModel, Field
from datetime import datetime
import pytz

T = TypeVar("T")

class StandardResponse(BaseModel, Generic[T]):
    success: bool
    message: str
    timestamp: str = Field(default_factory=lambda: datetime.now(pytz.UTC).isoformat())
    data: Optional[T] = None
    metadata: Optional[Dict[str, Any]] = None

def success_response(data: Any = None, message: str = "Operation successful", meta: Dict[str, Any] = None) -> StandardResponse:
    return StandardResponse(
        success=True,
        message=message,
        data=data,
        metadata=meta or {}
    )

def error_response(message: str, data: Any = None, meta: Dict[str, Any] = None) -> StandardResponse:
    return StandardResponse(
        success=False,
        message=message,
        data=data,
        metadata=meta or {}
    )
