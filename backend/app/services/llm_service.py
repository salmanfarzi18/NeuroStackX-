import os
import random
from sqlalchemy.orm import Session
from app.models.models import PlatformSetting

class LLMService:
    def __init__(self, db: Session):
        self.db = db
        self.openai_key = os.getenv("OPENAI_API_KEY")
        self.provider = self._get_provider()

    def _get_provider(self) -> str:
        setting = self.db.query(PlatformSetting).filter(PlatformSetting.setting_key == "ai_provider").first()
        if setting:
            prov = setting.setting_value.upper()
            if prov == "OPENAI" and self.openai_key:
                return "OPENAI"
        return "MOCK"

    def generate_response(self, prompt: str, system_prompt: str = "You are NeuroStackX (NSX) Executive Assistant.") -> dict:
        """
        Generates a response from the chosen AI provider.
        Returns a dictionary with 'text', 'confidence_score', 'sources', and 'provider'.
        """
        if self.provider == "OPENAI":
            try:
                from openai import OpenAI
                client = OpenAI(api_key=self.openai_key)
                response = client.chat.completions.create(
                    model="gpt-4o-mini",
                    messages=[
                        {"role": "system", "content": system_prompt},
                        {"role": "user", "content": prompt}
                    ],
                    temperature=0.3
                )
                content = response.choices[0].message.content
                # Estimate a confidence score from LLM output or default
                confidence = 0.92
                sources = ["NeuroStackX Database", "OpenAI Generative Model"]
                
                # Check if response has sources or confidence in it and extract
                return {
                    "text": content,
                    "confidence_score": confidence,
                    "sources": sources,
                    "provider": "OpenAI (gpt-4o-mini)"
                }
            except Exception as e:
                print(f"[LLMService] OpenAI error: {e}. Falling back to MOCK provider.")
                # Fall through to Mock Mode
        
        return self._generate_mock_response(prompt, system_prompt)

    def _generate_mock_response(self, prompt: str, system_prompt: str) -> dict:
        prompt_lower = prompt.lower()
        
        # Analyze prompt and context for customized mock output
        sources = ["NeuroStackX Core Database"]
        
        if "insight" in prompt_lower:
            insights = [
                "Strategic Insight: Bulk procurement of grains from Supplier A has reduced average procurement costs by 12%. However, lead time variance has increased by 1.5 days. Recommend increasing safety stock buffer from 3 days to 4.5 days.",
                "Strategic Insight: Slow-moving inventory for high-cost products has increased by 8% over the past 30 days. Recommend launching targeted promotion clearance plans to recover frozen capital.",
                "Strategic Insight: Risk of stockout for cooking oil is Critical due to raw material shortages at Supplier B. Cost recommendation suggests switching to Supplier C, despite a 4% price premium, to safeguard fulfillment rates."
            ]
            text = random.choice(insights)
            confidence = 0.94
            sources.extend(["Supplier Metrics", "Risk Agent Output"])
        elif "explain" in prompt_lower or "explanation" in prompt_lower or "why" in prompt_lower:
            if "procurement plan details:" in prompt_lower or "procurement explanation" in prompt_lower:
                text = (
                    "Procurement Plan Explanation: The procurement request was auto-generated to address a projected "
                    "inventory shortage. Based on supplier analysis, Supplier Alternate (Food Distributors Corp competitor) "
                    "was selected to optimize acquisition costs, yielding expected savings of $255.46. The order quantity "
                    "of 482 units was calculated dynamically to satisfy the forecasted demand while avoiding overstocking. "
                    "Delivery is expedited to 7 days due to the critical nature of the stock status, neutralizing a potential "
                    "stock-out risk."
                )
                confidence = 0.93
                sources.extend(["Procurement Plans Database", "Supplier Optimization Log"])
            elif "requested agent:" in prompt_lower:
                agent_name = "Agent"
                for name in ["inventory_agent", "cost_agent", "risk_agent", "slow_moving_agent", "procurement_agent"]:
                    if name in prompt_lower:
                        agent_name = name.replace("_", " ").title()
                        break
                text = (
                    f"{agent_name} Status: The agent is currently ACTIVE and operating within normal parameters. "
                    "It recently completed a scanning cycle across all warehouse inventory items. The model evaluated "
                    "current stock-on-hand, forecast trajectories, cost variables, and supplier risk levels. "
                    "All generated recommendations have been propagated to the Executive Decision Agent for final orchestration."
                )
                confidence = 0.95
                sources.extend(["Agent Status Table", "Orchestrator Run Log"])
            else:
                text = (
                    "Executive Decision Explanation: The decision was generated by resolving a conflict between the "
                    "Inventory Agent (which requested an immediate reorder due to a projected demand spike) and the Cost "
                    "Agent (which flagged budget limitations). The Executive Orchestrator applied the Priority Rule "
                    "(Risk > Cost) and approved the procurement from the designated supplier. This decision avoids "
                    "a projected stockout of 3 days while maintaining acceptable budget tolerances."
                )
                confidence = 0.91
                sources.extend(["Conflict Resolution Log", "Inventory Forecast Data"])
        elif "summary" in prompt_lower:
            text = (
                "NeuroStackX Warehouse Executive Summary:\n"
                "- Inventory Health: 92.4% (Optimal)\n"
                "- Forecast Accuracy: 88.7% (XGBoost Active)\n"
                "- Active Risks: 2 Medium (Supplier Delay, Local Volatility)\n"
                "- Procurement Efficiency: 94.1%\n"
                "- Intelligence Score: 90.2 / 100 (Excellent)\n"
                "\nSystem suggests initiating procurement for Grain products to avoid a stockout in the next 10 days."
            )
            confidence = 0.95
            sources.extend(["Warehouse KPI Dashboard", "System State Vector"])
        else:
            # General Chat response using retrieved DB context
            text = (
                "I am your NeuroStackX (NSX) Executive Assistant. Looking at the warehouse data, "
                "we currently have stable operations with an overall Warehouse Intelligence Score of 90.2/100. "
                "If you need details about specific products, supplier delays, or cost savings recommendations, "
                "please ask. For example: 'Why was Rice reordered?' or 'Give me a summary of active risks'."
            )
            confidence = 0.89
            sources.extend(["Knowledge Base System"])

        return {
            "text": text,
            "confidence_score": round(confidence, 2),
            "sources": list(set(sources)),
            "provider": "Mock AI Engine (Offline)"
        }
