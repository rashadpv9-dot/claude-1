"""Abstract base class for all ad platform channel adapters."""

import uuid
from abc import ABC, abstractmethod
from dataclasses import dataclass
from datetime import date

from app.schemas.campaign import CampaignCreate


@dataclass
class TokenPair:
    access_token: str
    refresh_token: str | None = None
    expires_in: int | None = None
    extra_data: dict | None = None


@dataclass
class AdAccountInfo:
    platform_account_id: str
    account_name: str
    currency: str = "USD"
    extra: dict | None = None


@dataclass
class UnifiedCampaign:
    id: str
    name: str
    status: str
    objective: str | None = None
    budget_type: str | None = None
    budget_amount: float | None = None
    currency: str = "USD"
    start_date: date | None = None
    end_date: date | None = None
    targeting: dict | None = None
    platform_specific_data: dict | None = None


@dataclass
class UnifiedMetric:
    date: date
    campaign_id: str | None = None
    impressions: int = 0
    clicks: int = 0
    spend: float = 0.0
    conversions: int = 0
    revenue: float = 0.0


@dataclass
class DateRange:
    start_date: date
    end_date: date


class ChannelAdapter(ABC):
    """Unified interface for all ad platform integrations.

    Each platform implements this interface to provide consistent
    campaign management, metrics retrieval, and audience targeting.
    """

    @abstractmethod
    async def authenticate(self, auth_code: str) -> TokenPair:
        """Exchange OAuth auth code for access/refresh tokens."""
        ...

    @abstractmethod
    async def refresh_token(self, refresh_token: str) -> TokenPair:
        """Refresh an expired access token."""
        ...

    @abstractmethod
    async def list_ad_accounts(self) -> list[AdAccountInfo]:
        """List all ad accounts accessible with current credentials."""
        ...

    @abstractmethod
    async def get_campaigns(self, account_id: str) -> list[UnifiedCampaign]:
        """Get all campaigns for an ad account."""
        ...

    @abstractmethod
    async def create_campaign(
        self, account_id: str, campaign: CampaignCreate
    ) -> dict:
        """Create a new campaign. Returns platform-specific response."""
        ...

    @abstractmethod
    async def update_campaign(
        self, account_id: str, campaign_id: str, updates: dict
    ) -> UnifiedCampaign:
        """Update an existing campaign."""
        ...

    @abstractmethod
    async def pause_campaign(self, account_id: str, campaign_id: str) -> None:
        """Pause a campaign."""
        ...

    @abstractmethod
    async def get_metrics(
        self, account_id: str, date_range: DateRange, campaign_ids: list[str] | None = None
    ) -> list[UnifiedMetric]:
        """Get performance metrics for campaigns."""
        ...

    @abstractmethod
    async def get_audiences(self, account_id: str) -> list[dict]:
        """Get audience segments from the platform."""
        ...


class ChannelAuthHandler(ABC):
    """Handles the OAuth flow for connecting an ad platform."""

    @abstractmethod
    async def get_auth_url(
        self, workspace_id: uuid.UUID, organization_id: uuid.UUID
    ) -> tuple[str, str]:
        """Generate OAuth authorization URL. Returns (auth_url, state)."""
        ...

    @abstractmethod
    async def handle_callback(
        self, code: str, state: str, db=None
    ) -> list[dict]:
        """Handle OAuth callback. Returns list of connected ad accounts."""
        ...
