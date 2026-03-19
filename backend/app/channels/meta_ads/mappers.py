"""Mappers between Meta Ads API objects and unified models."""

STATUS_MAP = {
    "ACTIVE": "active",
    "PAUSED": "paused",
    "ARCHIVED": "archived",
    "DELETED": "archived",
}

REVERSE_STATUS_MAP = {v: k for k, v in STATUS_MAP.items()}

OBJECTIVE_MAP = {
    "OUTCOME_AWARENESS": "awareness",
    "OUTCOME_TRAFFIC": "traffic",
    "OUTCOME_ENGAGEMENT": "engagement",
    "OUTCOME_LEADS": "leads",
    "OUTCOME_APP_PROMOTION": "app_promotion",
    "OUTCOME_SALES": "conversions",
}


def map_status_to_unified(meta_status: str) -> str:
    return STATUS_MAP.get(meta_status, meta_status.lower())


def map_status_from_unified(unified_status: str) -> str:
    return REVERSE_STATUS_MAP.get(unified_status, unified_status.upper())
