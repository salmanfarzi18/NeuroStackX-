from typing import Dict, Any

class PromotionSelectorEngine:
    @staticmethod
    def select_campaign(expiry_days: int = None, is_slow_moving: bool = False) -> Dict[str, Any]:
        """
        Selects the best promotion campaign based on expiry and slow moving flags.
        """
        if expiry_days is not None and is_slow_moving:
            if expiry_days <= 7:
                return {"type": "CLEARANCE", "name": "Clearance + Slow Moving Event"}
            return {"type": "BUY_X_GET_Y", "name": "Buy 2 Get 1 Free"}

        if expiry_days is not None:
            if expiry_days <= 5:
                return {"type": "CLEARANCE", "name": "Final Clearance"}
            elif expiry_days <= 15:
                return {"type": "FLASH_SALE", "name": "24 Hour Flash Sale"}
            else:
                return {"type": "DISCOUNT", "name": "Early Bird Expiry Discount"}

        if is_slow_moving:
            return {"type": "DISCOUNT", "name": "Special Discount"}

        return {"type": "BUNDLE", "name": "Combo Pack"}

    @staticmethod
    def calculate_readiness_score(expiry_days: int = None, is_slow_moving: bool = False, current_stock: int = 0) -> int:
        """
        Calculates Promotion Readiness Score (0-100).
        """
        score = 0
        if expiry_days is not None:
            if expiry_days <= 5:
                score += 90
            elif expiry_days <= 15:
                score += 70
            elif expiry_days <= 30:
                score += 40
            else:
                score += 10
        
        if is_slow_moving:
            score += 40

        if current_stock > 100:
            score += 20
        elif current_stock > 50:
            score += 10

        return min(100, score)
