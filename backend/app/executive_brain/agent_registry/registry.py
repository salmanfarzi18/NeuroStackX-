"""
Agent Registry
Register and discover existing v1.0 agents by capability.
No modifications to agent implementations.
"""
from __future__ import annotations
import logging
import threading
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Set

logger = logging.getLogger("executive_brain.agent_registry")


@dataclass
class AgentDescriptor:
    """
    Metadata descriptor for a registered agent.
    Does not hold a reference to the agent instance — registry is declarative.
    """
    agent_id: str
    name: str
    description: str
    capabilities: Set[str]           # e.g. {"inventory", "reorder"}
    module_path: str                 # Python import path for documentation
    version: str = "1.0.0"
    is_active: bool = True
    tags: List[str] = field(default_factory=list)
    metadata: Dict = field(default_factory=dict)


class AgentRegistry:
    """
    Centralised registry for all Executive Brain-visible agents.

    Thread-safe singleton pattern — use AgentRegistry.instance().
    Agents are registered by name and discoverable by capability.
    """

    _instance: Optional["AgentRegistry"] = None
    _lock: threading.Lock = threading.Lock()

    def __init__(self) -> None:
        self._agents: Dict[str, AgentDescriptor] = {}
        logger.info("AgentRegistry initialised.")

    # ------------------------------------------------------------------
    # Singleton
    # ------------------------------------------------------------------

    @classmethod
    def instance(cls) -> "AgentRegistry":
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    cls._instance = cls()
                    cls._instance._seed_v1_agents()
        return cls._instance

    # ------------------------------------------------------------------
    # Registration API
    # ------------------------------------------------------------------

    def register(self, descriptor: AgentDescriptor) -> None:
        """Register an agent descriptor. Overwrites existing registration."""
        self._agents[descriptor.agent_id] = descriptor
        logger.info(
            "Agent registered | id=%s capabilities=%s",
            descriptor.agent_id, descriptor.capabilities
        )

    def unregister(self, agent_id: str) -> bool:
        """Remove an agent from the registry. Returns True if found."""
        if agent_id in self._agents:
            del self._agents[agent_id]
            logger.info("Agent unregistered | id=%s", agent_id)
            return True
        return False

    def deactivate(self, agent_id: str) -> bool:
        """Mark an agent as inactive without removing it."""
        if agent_id in self._agents:
            self._agents[agent_id].is_active = False
            return True
        return False

    # ------------------------------------------------------------------
    # Discovery API
    # ------------------------------------------------------------------

    def discover(self, capability: str, active_only: bool = True) -> List[AgentDescriptor]:
        """Return all agents that support the given capability."""
        cap = capability.lower()
        return [
            a for a in self._agents.values()
            if cap in {c.lower() for c in a.capabilities}
            and (not active_only or a.is_active)
        ]

    def get(self, agent_id: str) -> Optional[AgentDescriptor]:
        """Return a single agent descriptor by ID."""
        return self._agents.get(agent_id)

    def list_all(self, active_only: bool = False) -> List[AgentDescriptor]:
        """List all registered agents."""
        agents = list(self._agents.values())
        if active_only:
            agents = [a for a in agents if a.is_active]
        return agents

    def list_capabilities(self) -> Set[str]:
        """Return the union of all capabilities across all registered agents."""
        caps: Set[str] = set()
        for a in self._agents.values():
            caps.update(a.capabilities)
        return caps

    # ------------------------------------------------------------------
    # Seed: v1.0 Existing Agents
    # (No changes to their implementations — registry only)
    # ------------------------------------------------------------------

    def _seed_v1_agents(self) -> None:
        """Pre-populate registry with all existing v1.0 agents."""
        v1_agents = [
            AgentDescriptor(
                agent_id="inventory_agent",
                name="Inventory Agent",
                description="Analyses stock levels, generates reorder and buffer recommendations.",
                capabilities={"inventory", "reorder", "safety_stock", "stock_analysis"},
                module_path="app.agents.inventory_agent",
                tags=["v1", "core"],
            ),
            AgentDescriptor(
                agent_id="demand_agent",
                name="Demand Agent",
                description="Forecasts product demand using historical sales data.",
                capabilities={"demand", "forecast", "sales_trend", "prediction"},
                module_path="app.agents.demand_agent",
                tags=["v1", "forecasting"],
            ),
            AgentDescriptor(
                agent_id="cost_agent",
                name="Cost Agent",
                description="Analyses cost drivers, margins, and budget adherence.",
                capabilities={"cost", "pricing", "budget", "margin_analysis"},
                module_path="app.agents.cost_agent",
                tags=["v1", "finance"],
            ),
            AgentDescriptor(
                agent_id="risk_agent",
                name="Risk Agent",
                description="Evaluates inventory risk: expiry, shortage, excess.",
                capabilities={"risk", "expiry_risk", "shortage_risk", "excess_risk"},
                module_path="app.agents.risk_agent",
                tags=["v1", "risk"],
            ),
            AgentDescriptor(
                agent_id="slow_moving_agent",
                name="Slow Moving Agent",
                description="Identifies and recommends actions for slow-moving inventory.",
                capabilities={"slow_moving", "inventory", "clearance"},
                module_path="app.agents.slow_moving_agent",
                tags=["v1", "inventory"],
            ),
            AgentDescriptor(
                agent_id="fast_moving_agent",
                name="Fast Moving Agent",
                description="Monitors fast-moving SKUs and triggers replenishment.",
                capabilities={"fast_moving", "inventory", "replenishment"},
                module_path="app.agents.fast_moving_agent",
                tags=["v1", "inventory"],
            ),
            AgentDescriptor(
                agent_id="expiry_agent",
                name="Expiry Agent",
                description="Tracks product expiry dates and triggers clearance actions.",
                capabilities={"expiry", "risk", "perishables"},
                module_path="app.agents.expiry_agent",
                tags=["v1", "risk"],
            ),
            AgentDescriptor(
                agent_id="promotion_agent",
                name="Promotion Agent",
                description="Generates and evaluates promotional campaign recommendations.",
                capabilities={"promotion", "marketing", "demand"},
                module_path="app.agents.promotion_agent",
                tags=["v1", "marketing"],
            ),
            AgentDescriptor(
                agent_id="procurement_agent",
                name="Procurement Agent",
                description="Manages supplier evaluation and purchase order generation.",
                capabilities={"procurement", "supplier", "purchase_order"},
                module_path="app.agents.procurement_agent",
                tags=["v1", "procurement"],
            ),
            AgentDescriptor(
                agent_id="executive_agent",
                name="Executive Agent",
                description="Consolidates decisions from all sub-agents into unified actions.",
                capabilities={"orchestration", "decision", "consolidation"},
                module_path="app.agents.executive_agent",
                tags=["v1", "executive"],
            ),
            AgentDescriptor(
                agent_id="orchestrator_agent",
                name="Orchestrator Agent",
                description="Schedules and sequences all Month-4 agents.",
                capabilities={"orchestration", "scheduling", "coordination"},
                module_path="app.agents.orchestrator_agent",
                tags=["v1", "orchestration"],
            ),
            AgentDescriptor(
                agent_id="digital_twin_agent",
                name="Digital Twin Agent",
                description="Simulates warehouse state and predicts operational outcomes.",
                capabilities={"digital_twin", "simulation", "prediction"},
                module_path="app.agents.digital_twin_agent",
                tags=["v1", "simulation"],
            ),
            AgentDescriptor(
                agent_id="predictive_intelligence",
                name="Predictive Intelligence",
                description="ML-powered prediction suite: demand, expiry, risk, supplier, financial.",
                capabilities={"prediction", "ml", "forecast", "risk", "financial"},
                module_path="app.agents.predictive_intelligence",
                tags=["v1", "ml", "forecasting"],
            ),
            AgentDescriptor(
                agent_id="business_intelligence",
                name="Business Intelligence Agent",
                description="Generates BI reports, dashboards, and KPI analytics.",
                capabilities={"business_intelligence", "reporting", "kpi", "analytics"},
                module_path="app.agents.business_intelligence",
                tags=["v1", "bi"],
            ),
            AgentDescriptor(
                agent_id="vision_agent",
                name="Vision Agent",
                description="YOLO-based object detection, barcode scanning, and OCR.",
                capabilities={"vision", "object_detection", "ocr", "barcode"},
                module_path="app.vision",
                tags=["v1", "vision"],
            ),
        ]

        for agent in v1_agents:
            self.register(agent)

        logger.info("Seeded %d v1.0 agents into AgentRegistry.", len(v1_agents))
