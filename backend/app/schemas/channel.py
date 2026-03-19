import uuid
from datetime import datetime

from pydantic import BaseModel


class ChannelConnectRequest(BaseModel):
    """Initiates OAuth flow for a platform."""

    redirect_url: str | None = None  # Custom redirect after auth


class ChannelConnectResponse(BaseModel):
    """Returns the OAuth redirect URL."""

    auth_url: str
    state: str


class ChannelCallbackRequest(BaseModel):
    """OAuth callback parameters."""

    code: str
    state: str


class AdAccountResponse(BaseModel):
    id: uuid.UUID
    workspace_id: uuid.UUID
    platform: str
    platform_account_id: str
    account_name: str | None
    is_active: bool
    created_at: datetime

    model_config = {"from_attributes": True}


class PlatformStatus(BaseModel):
    platform: str
    display_name: str
    connected: bool
    account_count: int = 0
