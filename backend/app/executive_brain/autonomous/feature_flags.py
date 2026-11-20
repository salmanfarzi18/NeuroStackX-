from typing import Dict, Any
from app.core.database import SessionLocal
from app.models.eb_models import EBFeatureFlag

class FeatureFlagEngine:
    """Manages configurable boolean toggles for autonomous capabilities."""

    def __init__(self):
        # Initialize default flags if they don't exist
        defaults = [
            ("SAFE_MODE", True),
            ("ALLOW_INVENTORY_UPDATE", False),
            ("ALLOW_PURCHASE_ORDER", False),
            ("ALLOW_TRANSFER", False),
            ("ALLOW_PROMOTION", False),
            ("ALLOW_EMAIL", False),
            ("ALLOW_NOTIFICATION", False),
            ("ALLOW_IOT", False),
            ("ALLOW_EXTERNAL_APIS", False)
        ]
        db = SessionLocal()
        try:
            for key, val in defaults:
                if not db.query(EBFeatureFlag).filter_by(flag_key=key).first():
                    db.add(EBFeatureFlag(flag_key=key, is_enabled=val))
            db.commit()
        except Exception:
            db.rollback()
        finally:
            db.close()

    def is_enabled(self, flag_key: str) -> bool:
        db = SessionLocal()
        try:
            flag = db.query(EBFeatureFlag).filter_by(flag_key=flag_key).first()
            return flag.is_enabled if flag else False
        finally:
            db.close()
            
    def set_flag(self, flag_key: str, is_enabled: bool) -> bool:
        db = SessionLocal()
        try:
            flag = db.query(EBFeatureFlag).filter_by(flag_key=flag_key).first()
            if flag:
                flag.is_enabled = is_enabled
                db.commit()
                return True
            return False
        finally:
            db.close()
            
    def get_all_flags(self) -> Dict[str, bool]:
        db = SessionLocal()
        try:
            flags = db.query(EBFeatureFlag).all()
            return {f.flag_key: f.is_enabled for f in flags}
        finally:
            db.close()

feature_flag_engine = FeatureFlagEngine()
