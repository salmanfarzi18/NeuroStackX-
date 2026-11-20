from sqlalchemy.orm import Session
from app.services.llm_service import LLMService
from app.services.rag_retriever import RAGRetriever
from app.models.models import ExecutiveDecision, ProcurementPlan, AgentStatus, Product

class ExplanationEngine:
    def __init__(self, db: Session):
        self.db = db
        self.llm = LLMService(db)
        self.retriever = RAGRetriever(db)

    def explain_decision(self, decision_id: int) -> dict:
        decision = self.db.query(ExecutiveDecision).filter(ExecutiveDecision.id == decision_id).first()
        if not decision:
            return {"error": "Decision not found"}
        
        prod_name = decision.product.name if decision.product else "Unknown Product"
        context, sources = self.retriever.retrieve_context(prod_name)
        
        system_prompt = (
            "You are the NeuroStackX (NSX) Executive Explanation Engine. "
            "Explain why a specific Executive Decision was made. "
            "Structure your response to clearly cover:\n"
            "1. The business context and driver (stockout risk, overstock, supplier failure).\n"
            "2. The collaborative agent suggestions considered.\n"
            "3. The priority reasoning applied (Risk > Demand > Inventory > Cost > Promotion).\n"
            "4. The expected business impact.\n"
            "Keep the response professional, concise, and grounded in the database context."
        )
        
        prompt = (
            f"Decision Details:\n"
            f"- Product: {prod_name} (ID: {decision.product_id})\n"
            f"- Decision Type: {decision.decision_type}\n"
            f"- Final Decision: {decision.final_decision}\n"
            f"- Reason Cited: {decision.decision_reason}\n"
            f"- System Priority: {decision.priority}\n"
            f"- Executive Score: {decision.executive_score}/100\n"
            f"- Confidence Score: {decision.confidence_score}\n\n"
            f"Retrieved Database Context:\n"
            f"{context}\n\n"
            f"Generate a detailed decision explanation."
        )
        
        res = self.llm.generate_response(prompt, system_prompt)
        res["sources"] = list(set(res["sources"] + sources))
        return res

    def explain_procurement(self, plan_id: int) -> dict:
        plan = self.db.query(ProcurementPlan).filter(ProcurementPlan.id == plan_id).first()
        if not plan:
            return {"error": "Procurement plan not found"}
            
        prod_name = plan.product.name if plan.product else "Unknown Product"
        supplier_name = plan.supplier.name if plan.supplier else "Unknown Supplier"
        context, sources = self.retriever.retrieve_context(prod_name)
        
        system_prompt = (
            "You are the NeuroStackX (NSX) Procurement Explanation Engine. "
            "Explain the procurement plan details. "
            "Justify the supplier choice, quantity size, cost analysis, delivery timeframe, "
            "savings, and risk levels using the database records provided."
        )
        
        prompt = (
            f"Procurement Plan Details:\n"
            f"- Product: {prod_name}\n"
            f"- Supplier: {supplier_name}\n"
            f"- Order Quantity: {plan.quantity}\n"
            f"- Total Cost: ${plan.expected_cost:.2f}\n"
            f"- Expected Savings: ${plan.expected_savings:.2f}\n"
            f"- Estimated Delivery Date: {plan.expected_delivery_date.strftime('%Y-%m-%d') if plan.expected_delivery_date else 'N/A'}\n"
            f"- Procurement Risk: {plan.procurement_risk}\n"
            f"- Explanation: {plan.explanation}\n\n"
            f"Retrieved Database Context:\n"
            f"{context}\n\n"
            f"Generate a detailed procurement explanation."
        )
        
        res = self.llm.generate_response(prompt, system_prompt)
        res["sources"] = list(set(res["sources"] + sources))
        return res

    def explain_agent(self, agent_name: str) -> dict:
        agent_clean = agent_name.lower().replace(" ", "_")
        status_rec = self.db.query(AgentStatus).filter(AgentStatus.agent_name == agent_clean).first()
        
        context, sources = self.retriever.retrieve_context(agent_clean)
        
        status_info = "No agent status record found."
        if status_rec:
            status_info = (
                f"- Name: {status_rec.agent_name}\n"
                f"- Status: {status_rec.status}\n"
                f"- Last Run: {status_rec.last_run.strftime('%Y-%m-%d %H:%M:%S')}\n"
                f"- Execution Time: {status_rec.execution_time:.2f}s\n"
                f"- Records Processed: {status_rec.records_processed}\n"
            )
            sources.append("Agent Status Table")
            
        system_prompt = (
            "You are the NeuroStackX (NSX) Agent explanation service. "
            "Your job is to explain the operational logic, role, and current status of a specific agent. "
            "If the agent has active recommendations in the retrieved context, summarize them."
        )
        
        prompt = (
            f"Requested Agent: {agent_name}\n"
            f"Database Status:\n{status_info}\n\n"
            f"Retrieved Database Context:\n"
            f"{context}\n\n"
            f"Generate an explanation of this agent's current state and role."
        )
        
        res = self.llm.generate_response(prompt, system_prompt)
        res["sources"] = list(set(res["sources"] + sources))
        return res
