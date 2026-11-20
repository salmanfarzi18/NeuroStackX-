"""
Shared Memory Manager
Provides centralised read/write access for all future Executive Brain agents.
Separates working memory (ephemeral) from long-term memory (persistent).

Working memory:   in-process dict with optional TTL (eviction on read).
Long-term memory: bridges to existing SharedMemoryService (DB-backed).
"""
from __future__ import annotations
import logging
import threading
import time
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Set

logger = logging.getLogger("executive_brain.memory_manager")


# ---------------------------------------------------------------------------
# Working Memory entry
# ---------------------------------------------------------------------------

@dataclass
class WorkingMemoryEntry:
    key: str
    value: Any
    tags: Set[str] = field(default_factory=set)
    created_at: float = field(default_factory=time.time)
    ttl_seconds: Optional[float] = None   # None = no expiry

    def is_expired(self) -> bool:
        if self.ttl_seconds is None:
            return False
        return (time.time() - self.created_at) > self.ttl_seconds


# ---------------------------------------------------------------------------
# Long-term Memory entry
# ---------------------------------------------------------------------------

@dataclass
class LongTermMemoryEntry:
    key: str
    value: Any
    tags: Set[str] = field(default_factory=set)
    created_at: float = field(default_factory=time.time)
    updated_at: float = field(default_factory=time.time)
    source: str = "executive_brain"


# ---------------------------------------------------------------------------
# Memory Manager
# ---------------------------------------------------------------------------

class MemoryManager:
    """
    Centralised memory manager for the Executive Brain.

    Two tiers:
    - Working memory: Fast, in-process dict. Ephemeral. Supports TTL.
    - Long-term memory: Persistent, in-process dict backed by
      SharedMemoryService (DB) when a db session is provided.

    Thread-safe singleton — use MemoryManager.instance().
    """

    _instance: Optional["MemoryManager"] = None
    _lock: threading.Lock = threading.Lock()

    def __init__(self) -> None:
        self._working: Dict[str, WorkingMemoryEntry] = {}
        self._long_term: Dict[str, LongTermMemoryEntry] = {}
        self._rw_lock = threading.RLock()
        logger.info("MemoryManager initialised.")

    @classmethod
    def instance(cls) -> "MemoryManager":
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    cls._instance = cls()
        return cls._instance

    # ------------------------------------------------------------------
    # Working Memory
    # ------------------------------------------------------------------

    def write_working(
        self,
        key: str,
        value: Any,
        ttl_seconds: Optional[float] = None,
        tags: Optional[Set[str]] = None,
    ) -> None:
        """Write a value to working memory with optional TTL."""
        with self._rw_lock:
            self._working[key] = WorkingMemoryEntry(
                key=key,
                value=value,
                ttl_seconds=ttl_seconds,
                tags=tags or set(),
            )
            logger.debug("Working memory write | key=%s ttl=%s", key, ttl_seconds)

    def read_working(self, key: str) -> Optional[Any]:
        """Read from working memory. Returns None if missing or expired."""
        with self._rw_lock:
            entry = self._working.get(key)
            if entry is None:
                return None
            if entry.is_expired():
                del self._working[key]
                logger.debug("Working memory expired | key=%s", key)
                return None
            return entry.value

    def delete_working(self, key: str) -> bool:
        with self._rw_lock:
            if key in self._working:
                del self._working[key]
                return True
            return False

    def list_working_keys(self, tag_filter: Optional[str] = None) -> List[str]:
        """List all non-expired working memory keys, optionally filtered by tag."""
        with self._rw_lock:
            self._evict_expired()
            if tag_filter:
                return [
                    k for k, e in self._working.items()
                    if tag_filter in e.tags
                ]
            return list(self._working.keys())

    def _evict_expired(self) -> None:
        expired = [k for k, e in self._working.items() if e.is_expired()]
        for k in expired:
            del self._working[k]
            logger.debug("Evicted expired working memory key=%s", k)

    # ------------------------------------------------------------------
    # Long-term Memory
    # ------------------------------------------------------------------

    def write_long_term(
        self,
        key: str,
        value: Any,
        tags: Optional[Set[str]] = None,
        db_session=None,
        agent_name: str = "executive_brain",
    ) -> None:
        """
        Write a value to long-term memory.
        If db_session is provided, also persists via SharedMemoryService.
        """
        with self._rw_lock:
            entry = self._long_term.get(key)
            if entry:
                entry.value = value
                entry.updated_at = time.time()
                if tags:
                    entry.tags = tags
            else:
                self._long_term[key] = LongTermMemoryEntry(
                    key=key,
                    value=value,
                    tags=tags or set(),
                )

        if db_session is not None:
            try:
                from app.core.shared_memory.memory_service import SharedMemoryService
                SharedMemoryService.write_decision(
                    db=db_session,
                    agent_name=agent_name,
                    decision=key,
                    reason=f"Executive Brain long-term memory write: {key}",
                    context_dict={"value": str(value), "tags": list(tags or [])},
                )
            except Exception as exc:
                logger.warning(
                    "Could not persist long-term memory to DB: %s", exc
                )

        logger.debug("Long-term memory write | key=%s", key)

    def read_long_term(self, key: str) -> Optional[Any]:
        """Read from long-term memory. Returns None if not found."""
        with self._rw_lock:
            entry = self._long_term.get(key)
            return entry.value if entry else None

    def delete_long_term(self, key: str) -> bool:
        with self._rw_lock:
            if key in self._long_term:
                del self._long_term[key]
                return True
            return False

    def list_long_term_keys(self, tag_filter: Optional[str] = None) -> List[str]:
        with self._rw_lock:
            if tag_filter:
                return [
                    k for k, e in self._long_term.items()
                    if tag_filter in e.tags
                ]
            return list(self._long_term.keys())

    # ------------------------------------------------------------------
    # Diagnostics
    # ------------------------------------------------------------------

    def stats(self) -> Dict[str, Any]:
        with self._rw_lock:
            self._evict_expired()
            return {
                "working_memory_keys": len(self._working),
                "long_term_memory_keys": len(self._long_term),
            }
