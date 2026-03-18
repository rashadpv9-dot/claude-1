"""Mappers between Google Ads API objects and unified models."""

from app.channels.base import UnifiedCampaign, UnifiedMetric


STATUS_MAP = {
    "ENABLED": "active",
    "PAUSED": "paused",
    "REMOVED": "archived",
}

REVERSE_STATUS_MAP = {v: k for k, v in STATUS_MAP.items()}

OBJECTIVE_MAP = {
    "SEARCH": "search",
    "DISPLAY": "display",
    "SHOPPING": "shopping",
    "VIDEO": "video",
    "PERFORMANCE_MAX": "performance_max",
}


def map_status_to_unified(google_status: str) -> str:
    return STATUS_MAP.get(google_status, google_status.lower())


def map_status_from_unified(unified_status: str) -> str:
    return REVERSE_STATUS_MAP.get(unified_status, unified_status.upper())
