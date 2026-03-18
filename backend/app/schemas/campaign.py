import uuid
from datetime import date, datetime

from pydantic import BaseModel


class CampaignCreate(BaseModel):
    ad_account_id: uuid.UUID
    name: str
    objective: str | None = None
    budget_type: str | None = "daily"
    budget_amount: float | None = None
    currency: str = "USD"
    start_date: date | None = None
    end_date: date | None = None
    targeting: dict | None = None
    platform_specific_data: dict | None = None


class CampaignUpdate(BaseModel):
    name: str | None = None
    status: str | None = None
    budget_type: str | None = None
    budget_amount: float | None = None
    targeting: dict | None = None
    platform_specific_data: dict | None = None


class CampaignResponse(BaseModel):
    id: uuid.UUID
    ad_account_id: uuid.UUID
    platform_campaign_id: str
    name: str
    status: str
    objective: str | None
    budget_type: str | None
    budget_amount: float | None
    currency: str
    start_date: date | None
    end_date: date | None
    targeting: dict | None
    platform_specific_data: dict | None
    synced_at: datetime | None
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class CampaignListResponse(BaseModel):
    campaigns: list[CampaignResponse]
    total: int
    page: int
    per_page: int
