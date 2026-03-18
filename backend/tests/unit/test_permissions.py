"""Tests for RBAC permission checks."""

from app.core.permissions import is_at_least
from app.models.organization import Role


def test_owner_has_all_permissions():
    assert is_at_least(Role.AGENCY_OWNER, Role.VIEWER)
    assert is_at_least(Role.AGENCY_OWNER, Role.MANAGER)
    assert is_at_least(Role.AGENCY_OWNER, Role.AGENCY_ADMIN)
    assert is_at_least(Role.AGENCY_OWNER, Role.AGENCY_OWNER)


def test_admin_has_manager_and_viewer():
    assert is_at_least(Role.AGENCY_ADMIN, Role.VIEWER)
    assert is_at_least(Role.AGENCY_ADMIN, Role.MANAGER)
    assert is_at_least(Role.AGENCY_ADMIN, Role.AGENCY_ADMIN)
    assert not is_at_least(Role.AGENCY_ADMIN, Role.AGENCY_OWNER)


def test_manager_has_manager_and_viewer():
    assert is_at_least(Role.MANAGER, Role.VIEWER)
    assert is_at_least(Role.MANAGER, Role.MANAGER)
    assert not is_at_least(Role.MANAGER, Role.AGENCY_ADMIN)
    assert not is_at_least(Role.MANAGER, Role.AGENCY_OWNER)


def test_viewer_only_has_viewer():
    assert is_at_least(Role.VIEWER, Role.VIEWER)
    assert not is_at_least(Role.VIEWER, Role.MANAGER)
    assert not is_at_least(Role.VIEWER, Role.AGENCY_ADMIN)
    assert not is_at_least(Role.VIEWER, Role.AGENCY_OWNER)
