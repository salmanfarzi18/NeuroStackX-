import logging
from datetime import datetime

logger = logging.getLogger("orchestrator_event_bus")
logger.setLevel(logging.INFO)

class EventBus:
    def __init__(self):
        self._subscribers = {}

    def subscribe(self, event_type: str, handler):
        if event_type not in self._subscribers:
            self._subscribers[event_type] = []
        self._subscribers[event_type].append(handler)
        logger.info(f"Subscribed handler to event: {event_type}")

    def publish(self, db, event_type: str, payload: dict):
        logger.info(f"Publishing event: {event_type} with payload: {payload}")
        
        # Import dynamically to avoid circular dependencies
        from app.agents.orchestrator_agent.planner import AIPlanner
        
        # Create planner and plan workflow
        planner = AIPlanner(db)
        workflow = planner.plan_workflow(event_type, payload)
        
        # Trigger subscribers if any
        if event_type in self._subscribers:
            for handler in self._subscribers[event_type]:
                try:
                    handler(db, event_type, payload)
                except Exception as e:
                    logger.error(f"Error in subscriber handler for event {event_type}: {e}")

        return workflow

# Global event bus instance
event_bus = EventBus()
