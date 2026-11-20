import asyncio
import json
from typing import Dict, List, Callable, Optional, Any
from app.executive_brain.collaboration.communication_protocol import MACFMessage, MessageTypes

class MessagingEngine:
    """Inter-Agent Messaging Engine supporting direct, broadcast, and pub/sub."""

    def __init__(self):
        self._queues: Dict[str, asyncio.Queue] = {}
        self._subscriptions: Dict[str, List[Callable]] = {}
        self._dead_letter_queue: List[MACFMessage] = []

    def register_agent(self, agent_name: str):
        if agent_name not in self._queues:
            self._queues[agent_name] = asyncio.Queue()

    def subscribe(self, topic: str, callback: Callable):
        if topic not in self._subscriptions:
            self._subscriptions[topic] = []
        self._subscriptions[topic].append(callback)

    async def send_direct(self, message: MACFMessage):
        if not message.receiver:
            self._dead_letter_queue.append(message)
            return False
            
        if message.receiver not in self._queues:
            self.register_agent(message.receiver)
            
        await self._queues[message.receiver].put(message)
        return True

    async def broadcast(self, message: MACFMessage):
        """Send to all registered agents except sender."""
        for agent_name, queue in self._queues.items():
            if agent_name != message.sender:
                # Clone message for each receiver
                cloned = message.copy(update={"receiver": agent_name})
                await queue.put(cloned)
        return True

    async def publish(self, topic: str, message: MACFMessage):
        """Publish to all subscribers of a topic."""
        if topic in self._subscriptions:
            for callback in self._subscriptions[topic]:
                if asyncio.iscoroutinefunction(callback):
                    await callback(message)
                else:
                    callback(message)
        return True
        
    async def get_message(self, agent_name: str, timeout: float = 1.0) -> Optional[MACFMessage]:
        if agent_name not in self._queues:
            return None
        try:
            return await asyncio.wait_for(self._queues[agent_name].get(), timeout=timeout)
        except asyncio.TimeoutError:
            return None

# Singleton instance
messaging_engine = MessagingEngine()
