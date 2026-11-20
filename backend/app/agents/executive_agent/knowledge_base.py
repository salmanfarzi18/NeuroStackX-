import random

class ExecutiveKnowledgeBase:
    def create_simulated_outcome(self, decision_type: str, priority: str, confidence_score: float) -> dict:
        """
        Creates a simulated outcome and Decision Effectiveness Score for the knowledge base.
        """
        # Base success score influenced by confidence
        base_score = confidence_score * 100
        
        # Add some random variance
        variance = random.uniform(-10.0, 10.0)
        
        success_score = max(0.0, min(100.0, base_score + variance))
        
        if success_score >= 85:
            outcome = "Highly Successful"
            if decision_type == "procure":
                business_impact = "Prevented stockout and captured 100% of forecasted demand."
            else:
                business_impact = "Action yielded significant positive ROI."
        elif success_score >= 60:
            outcome = "Successful"
            if decision_type == "procure":
                business_impact = "Met most demand, minor overstock created."
            else:
                business_impact = "Action achieved intended baseline goals."
        else:
            outcome = "Suboptimal"
            business_impact = "Forecast variance led to suboptimal inventory levels. Review model weights."
            
        return {
            "outcome": outcome,
            "success_score": round(success_score, 2),
            "business_impact": business_impact
        }
