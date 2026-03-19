"""Tests for model definitions and enums."""

from app.models.ad_account import Platform
from app.models.organization import PlanType, Role


def test_platform_enum_values():
    assert Platform.GOOGLE_ADS == "google_ads"
    assert Platform.META_ADS == "meta_ads"
    assert Platform.TIKTOK_ADS == "tiktok_ads"
    assert Platform.LINKEDIN_ADS == "linkedin_ads"
    assert Platform.TWITTER_ADS == "twitter_ads"
    assert Platform.SNAPCHAT_ADS == "snapchat_ads"


def test_role_enum_values():
    assert Role.AGENCY_OWNER == "agency_owner"
    assert Role.AGENCY_ADMIN == "agency_admin"
    assert Role.MANAGER == "manager"
    assert Role.VIEWER == "viewer"


def test_plan_enum_values():
    assert PlanType.STARTER == "starter"
    assert PlanType.PROFESSIONAL == "professional"
    assert PlanType.ENTERPRISE == "enterprise"


def test_platform_from_string():
    assert Platform("google_ads") == Platform.GOOGLE_ADS
    assert Platform("meta_ads") == Platform.META_ADS
