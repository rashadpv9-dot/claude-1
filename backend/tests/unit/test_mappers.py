"""Tests for platform-specific mappers."""

from app.channels.google_ads.mappers import map_status_from_unified, map_status_to_unified
from app.channels.meta_ads.mappers import (
    map_status_from_unified as meta_from_unified,
    map_status_to_unified as meta_to_unified,
)


def test_google_status_to_unified():
    assert map_status_to_unified("ENABLED") == "active"
    assert map_status_to_unified("PAUSED") == "paused"
    assert map_status_to_unified("REMOVED") == "archived"


def test_google_status_from_unified():
    assert map_status_from_unified("active") == "ENABLED"
    assert map_status_from_unified("paused") == "PAUSED"
    assert map_status_from_unified("archived") == "REMOVED"


def test_meta_status_to_unified():
    assert meta_to_unified("ACTIVE") == "active"
    assert meta_to_unified("PAUSED") == "paused"
    assert meta_to_unified("ARCHIVED") == "archived"


def test_meta_status_from_unified():
    assert meta_from_unified("active") == "ACTIVE"
    assert meta_from_unified("paused") == "PAUSED"
