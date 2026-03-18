"""Tests for JWT and magic link token handling."""

import uuid

import pytest

from app.core.security import (
    create_access_token,
    create_magic_link_token,
    create_refresh_token,
    verify_access_token,
    verify_magic_link_token,
    verify_refresh_token,
)
from app.core.exceptions import UnauthorizedError


def test_create_and_verify_access_token():
    user_id = uuid.uuid4()
    org_id = uuid.uuid4()
    token = create_access_token(user_id=user_id, org_id=org_id, role="agency_owner")

    payload = verify_access_token(token)
    assert payload["sub"] == str(user_id)
    assert payload["org_id"] == str(org_id)
    assert payload["role"] == "agency_owner"
    assert payload["type"] == "access"


def test_create_and_verify_refresh_token():
    user_id = uuid.uuid4()
    token = create_refresh_token(user_id=user_id)

    result_user_id = verify_refresh_token(token)
    assert result_user_id == str(user_id)


def test_create_and_verify_magic_link_token():
    email = "test@example.com"
    token = create_magic_link_token(email=email)

    result_email = verify_magic_link_token(token)
    assert result_email == email


def test_verify_invalid_access_token():
    with pytest.raises(UnauthorizedError):
        verify_access_token("invalid-token")


def test_verify_invalid_magic_link_token():
    with pytest.raises(UnauthorizedError):
        verify_magic_link_token("invalid-token")


def test_verify_invalid_refresh_token():
    with pytest.raises(UnauthorizedError):
        verify_refresh_token("invalid-token")


def test_access_token_cannot_be_used_as_refresh():
    user_id = uuid.uuid4()
    access_token = create_access_token(user_id=user_id)

    with pytest.raises(UnauthorizedError):
        verify_refresh_token(access_token)


def test_refresh_token_cannot_be_used_as_access():
    user_id = uuid.uuid4()
    refresh_token = create_refresh_token(user_id=user_id)

    with pytest.raises(UnauthorizedError):
        verify_access_token(refresh_token)
