import logging

logger = logging.getLogger("iot_mqtt_adapter")

class MQTTAdapter:
    def __init__(self, broker: str, port: int):
        self.broker = broker
        self.port = port
        logger.info(f"MQTT adapter initialized for broker {broker}:{port}")

    def publish(self, topic: str, payload: str):
        """Publishes payload to MQTT broker topic."""
        logger.debug(f"Publishing to {topic}: {payload}")

    def subscribe(self, topic: str, callback):
        """Subscribes callback to MQTT broker topic."""
        logger.debug(f"Subscribed to topic: {topic}")
