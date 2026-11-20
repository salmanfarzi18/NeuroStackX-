"""
Performance Tracking
Records and retrieves metrics for Agent and Tool performance.
"""
from typing import List, Dict, Any
from sqlalchemy.orm import Session
from app.models.eb_models import EBAgentPerformance, EBToolPerformance

class PerformanceTracking:
    @staticmethod
    def update_agent_performance(db: Session, agent_name: str, success: bool, duration_seconds: float) -> EBAgentPerformance:
        agent = db.query(EBAgentPerformance).filter(EBAgentPerformance.agent_name == agent_name).first()
        if not agent:
            agent = EBAgentPerformance(agent_name=agent_name)
            db.add(agent)
            
        agent.total_executions += 1
        if not success:
            agent.failures_count += 1
            
        # Moving average
        agent.average_duration_seconds = ((agent.average_duration_seconds * (agent.total_executions - 1)) + duration_seconds) / agent.total_executions
        agent.success_rate = (agent.total_executions - agent.failures_count) / agent.total_executions
        
        db.commit()
        db.refresh(agent)
        return agent

    @staticmethod
    def update_tool_performance(db: Session, tool_name: str, success: bool, latency_ms: float) -> EBToolPerformance:
        tool = db.query(EBToolPerformance).filter(EBToolPerformance.tool_name == tool_name).first()
        if not tool:
            tool = EBToolPerformance(tool_name=tool_name)
            db.add(tool)
            
        tool.usage_frequency += 1
        
        # Simulating moving average for latency
        tool.latency_ms = ((tool.latency_ms * (tool.usage_frequency - 1)) + latency_ms) / tool.usage_frequency
        
        db.commit()
        db.refresh(tool)
        return tool

    @staticmethod
    def get_agent_rankings(db: Session) -> List[EBAgentPerformance]:
        return db.query(EBAgentPerformance).order_by(EBAgentPerformance.success_rate.desc(), EBAgentPerformance.average_duration_seconds.asc()).all()

    @staticmethod
    def get_tool_rankings(db: Session) -> List[EBToolPerformance]:
        return db.query(EBToolPerformance).order_by(EBToolPerformance.usage_frequency.desc()).all()
