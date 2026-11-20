# Utility helpers for Warehouse Orchestrator Agent
from datetime import datetime

def format_timestamp(dt: datetime) -> str:
    if not dt:
        return ""
    return dt.strftime("%Y-%m-%d %H:%M:%S")
