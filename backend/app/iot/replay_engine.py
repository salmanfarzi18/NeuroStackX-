import json
import time
import logging
import threading
from datetime import datetime
from sqlalchemy.orm import Session
from app.models.models import EventReplayLog, SimulationSession
from app.iot.event_bus import EventBus
from app.core.database import SessionLocal

logger = logging.getLogger("iot_replay_engine")

class ReplayEngine:
    """Records real-time simulation events and plays them back chronologically."""
    
    _record_session_id = None
    _record_start_time = None
    _replay_thread = None
    _replay_stop_event = threading.Event()

    @classmethod
    def start_recording(cls, session_id: int):
        """Starts recording published events for the given session ID."""
        cls._record_session_id = session_id
        cls._record_start_time = time.time()
        
        # Subscribe the recorder hook to the event bus
        EventBus.subscribe("*", cls._record_event_hook)
        logger.info(f"Started recording events for session ID: {session_id}")

    @classmethod
    def stop_recording(cls):
        """Stops recording events."""
        if cls._record_session_id is not None:
            EventBus.unsubscribe("*", cls._record_event_hook)
            logger.info(f"Stopped recording events for session ID: {cls._record_session_id}")
            cls._record_session_id = None
            cls._record_start_time = None

    @classmethod
    def _record_event_hook(cls, event_type: str, payload: dict):
        """Internal callback to write Event Bus broadcasts into replay log table."""
        if cls._record_session_id is None or cls._record_start_time is None:
            return
        
        # Calculate time offset since start of recording
        offset = time.time() - cls._record_start_time
        
        db = SessionLocal()
        try:
            log_entry = EventReplayLog(
                session_id=cls._record_session_id,
                timestamp_offset=round(offset, 3),
                event_type=event_type,
                payload=json.dumps(payload)
            )
            db.add(log_entry)
            db.commit()
            logger.debug(f"Recorded event '{event_type}' at offset {offset:.3f}s")
        except Exception as e:
            logger.error(f"Error saving event replay log: {e}")
        finally:
            db.close()

    @classmethod
    def play_session(cls, session_id: int):
        """Starts a background thread to play back events for a session."""
        cls._replay_stop_event.clear()
        
        if cls._replay_thread and cls._replay_thread.is_alive():
            logger.warning("A playback session is already running.")
            return False

        cls._replay_thread = threading.Thread(
            target=cls._run_playback,
            args=(session_id,),
            name=f"IoT-Replay-Player-{session_id}",
            daemon=True
        )
        cls._replay_thread.start()
        logger.info(f"Started playback thread for session ID: {session_id}")
        return True

    @classmethod
    def stop_playback(cls):
        """Stops active playback thread."""
        cls._replay_stop_event.set()
        if cls._replay_thread:
            cls._replay_thread.join(timeout=2.0)
            cls._replay_thread = None
        logger.info("Playback thread stopped.")

    @classmethod
    def _run_playback(cls, session_id: int):
        """Background thread executing the chronological playback of stored events."""
        db = SessionLocal()
        try:
            # Query all recorded events for this session
            events = db.query(EventReplayLog).filter(
                EventReplayLog.session_id == session_id
            ).order_by(EventReplayLog.timestamp_offset.asc()).all()
            
            if not events:
                logger.warning(f"No replay events found for session: {session_id}")
                return

            logger.info(f"Playback starting. Found {len(events)} events.")
            start_time = time.time()

            for event in events:
                if cls._replay_stop_event.is_set():
                    logger.info("Playback interrupted by stop request.")
                    break

                # Sleep until the event's chronological offset is reached
                target_time = start_time + event.timestamp_offset
                delay = target_time - time.time()
                if delay > 0:
                    time.sleep(delay)

                # Deserialize payload and re-publish on Event Bus
                try:
                    payload = json.loads(event.payload)
                    # Add an indicator that this is a replayed event
                    payload["replayed"] = True
                    payload["replayed_offset"] = event.timestamp_offset
                    
                    logger.info(f"Playing back event '{event.event_type}' (offset: {event.timestamp_offset}s)")
                    EventBus.publish(event.event_type, payload)
                except Exception as e:
                    logger.error(f"Error parsing or re-publishing replay event {event.id}: {e}")

            logger.info("Playback completed successfully.")
        finally:
            db.close()
