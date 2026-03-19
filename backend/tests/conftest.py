"""Test fixtures for the AI Marketer backend."""

import uuid
from datetime import datetime, timezone
from unittest.mock import AsyncMock

import pytest
from fastapi.testclient import TestClient

from app.config import settings
from app.core.security import create_access_token
from app.main import app
from app.models.organization import Role


@pytest.fixture
def client():
    return TestClient(app)


@pytest.fixture
def test_user_id():
    return uuid.uuid4()


@pytest.fixture
def test_org_id():
    return uuid.uuid4()


@pytest.fixture
def test_workspace_id():
    return uuid.uuid4()


@pytest.fixture
def auth_headers(test_user_id, test_org_id):
    token = create_access_token(
        user_id=test_user_id,
        org_id=test_org_id,
        role=Role.AGENCY_OWNER,
    )
    return {
        "Authorization": f"Bearer {token}",
        "X-Organization-Id": str(test_org_id),
        "X-Workspace-Id": str(uuid.uuid4()),
    }


@pytest.fixture
def mock_db():
    """Mock async database session."""
    db = AsyncMock()
    db.execute = AsyncMock()
    db.commit = AsyncMock()
    db.flush = AsyncMock()
    db.rollback = AsyncMock()
    db.close = AsyncMock()
    return db
