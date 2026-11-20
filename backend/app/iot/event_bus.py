import logging
from typing import Callable, Dict, List

logger = logging.getLogger("iot_event_bus")

class EventBus:
    """Central Event Bus for distributing real-time IoT events within the backend."""
    
    _subscribers: Dict[str, List[Callable]] = {}

    @classmethod
    def subscribe(cls, event_type: str, callback: Callable):
        """Subscribes a callback function to a specific event type."""
        if event_type not in cls._subscribers:
            cls._subscribers[event_type] = []
        cls._subscribers[event_type].append(callback)
        logger.debug(f"Subscribed callback to event: {event_type}")

    @classmethod
    def unsubscribe(cls, event_type: str, callback: Callable):
        """Unsubscribes a callback from an event type."""
        if event_type in cls._subscribers and callback in cls._subscribers[event_type]:
            cls._subscribers[event_type].remove(callback)
            logger.debug(f"Unsubscribed callback from event: {event_type}")

    @classmethod
    def publish(cls, event_type: str, payload: dict):
        """Publishes an event to all subscribed listeners."""
        # Wildcard or exact match
        subscribers = cls._subscribers.get(event_type, []).copy()
        wildcards = cls._subscribers.get("*", []).copy()
        
        all_subs = subscribers + wildcards
        if not all_subs:
            logger.debug(f"No subscribers for event: {event_type}")
            return

        for callback in all_subs:
            try:
                callback(event_type, payload)
            except Exception as e:
                logger.error(f"Error executing callback for event {event_type}: {e}")
                
# Global listener to mock AI Agent triggers
def mock_agent_event_listener(event_type: str, payload: dict):
    """Interactions between IoT events and completed AI agents (Risk, Expiry, Inventory, Procurement)."""
    device_id = payload.get("device_id", "Unknown")
    
    if event_type == "ALERT":
        alert_type = payload.get("alert_type")
        description = payload.get("description", "")
        severity = payload.get("severity", "Warning")
        
        logger.warning(f"[AI Agent Hook] Risk Detection Agent flagged alert from {device_id}: {alert_type} ({severity}) - '{description}'")
        
    elif event_type == "SENSOR_READING":
        sensor_type = payload.get("sensor_type")
        value = payload.get("value")
        unit = payload.get("unit")
        
        # Trigger Expiry Agent or Risk Agent warning if temperature is critical
        if sensor_type == "TEMPERATURE" and value > 8.0 and "cold" in device_id.lower():
            logger.warning(f"[AI Agent Hook] Expiry Intelligence Agent: Cold storage temperature spike detected ({value}{unit}). Triggering FEFO risk evaluation!")

    elif event_type == "RFID_SCAN":
        product_name = payload.get("product_name")
        sku = payload.get("sku")
        scan_type = payload.get("event_type")
        
        logger.info(f"[AI Agent Hook] Inventory Optimization Agent: Registered RFID {scan_type} for '{product_name}' (SKU: {sku}). Recalculating stock quantities.")

# Register the global mock agent listener
EventBus.subscribe("*", mock_agent_event_listener)
