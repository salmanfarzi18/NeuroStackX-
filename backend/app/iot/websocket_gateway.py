import asyncio
import logging
from typing import List
from fastapi import WebSocket, WebSocketDisconnect

logger = logging.getLogger("iot_websocket_gateway")

class ConnectionManager:
    """Manages active WebSocket connections and broadcasts events to the frontend."""

    def __init__(self):
        self.active_connections: List[WebSocket] = []
        self.loop = None

    async def connect(self, websocket: WebSocket, protocol: str | None = None):
        await websocket.accept(subprotocol=protocol)
        self.active_connections.append(websocket)
        # Capture the active event loop to allow thread-safe scheduling from background threads
        try:
            self.loop = asyncio.get_running_loop()
        except RuntimeError:
            self.loop = asyncio.get_event_loop()
        logger.info(f"New WebSocket client connected. Active connections: {len(self.active_connections)}")

    def disconnect(self, websocket: WebSocket):
        if websocket in self.active_connections:
            self.active_connections.remove(websocket)
        logger.info(f"WebSocket client disconnected. Active connections: {len(self.active_connections)}")

    async def send_personal_message(self, message: dict, websocket: WebSocket):
        try:
            await websocket.send_json(message)
        except Exception as e:
            logger.error(f"Error sending message to client: {e}")

    async def broadcast(self, message: dict):
        """Broadcasts a JSON message to all active WebSocket clients."""
        if not self.active_connections:
            return
        
        logger.debug(f"Broadcasting message to {len(self.active_connections)} clients.")
        disconnected_sockets = []
        for connection in self.active_connections:
            try:
                await connection.send_json(message)
            except Exception as e:
                logger.warning(f"Error broadcasting to a WebSocket connection, marking for removal: {e}")
                disconnected_sockets.append(connection)

        # Cleanup failed connections
        for conn in disconnected_sockets:
            self.disconnect(conn)

    def broadcast_sync(self, message: dict):
        """Thread-safe synchronous wrapper to broadcast from background simulation threads."""
        if not self.active_connections:
            return
        
        if self.loop and self.loop.is_running():
            asyncio.run_coroutine_threadsafe(self.broadcast(message), self.loop)
        else:
            # Fallback if loop is not running or not captured yet
            try:
                loop = asyncio.get_event_loop()
                if loop.is_running():
                    asyncio.run_coroutine_threadsafe(self.broadcast(message), loop)
                else:
                    loop.run_until_complete(self.broadcast(message))
            except Exception as e:
                logger.error(f"Could not broadcast sync: {e}")

# Global Connection Manager Instance
manager = ConnectionManager()

def websocket_event_forwarder(event_type: str, payload: dict):
    """Subscribes to EventBus and forwards all events directly to WebSockets."""
    message = {
        "event_type": event_type,
        "payload": payload
    }
    manager.broadcast_sync(message)

# Subscribe the WebSocket forwarder to the Event Bus
from app.iot.event_bus import EventBus
EventBus.subscribe("*", websocket_event_forwarder)
