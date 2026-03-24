"""Pydantic schemas for API request/response validation."""

from datetime import datetime

from pydantic import BaseModel


# --- Ad Schemas ---
class AdBase(BaseModel):
    ad_id: str
    page_id: str | None = None
    page_name: str | None = None
    ad_creative_body: str | None = None
    ad_creative_link_caption: str | None = None
    ad_creative_link_title: str | None = None
    ad_creative_link_url: str | None = None
    country_code: str | None = None
    publisher_platforms: str | None = None
    ad_delivery_start_time: datetime | None = None
    ad_delivery_stop_time: datetime | None = None
    spend_lower: float | None = None
    spend_upper: float | None = None
    impressions_lower: int | None = None
    impressions_upper: int | None = None
    currency: str | None = None
    ad_snapshot_url: str | None = None
    languages: str | None = None
    status: str | None = None
    search_term: str | None = None


class AdResponse(AdBase):
    id: int
    fetched_at: datetime | None = None

    class Config:
        from_attributes = True


# --- Competitor Schemas ---
class CompetitorCreate(BaseModel):
    page_id: str
    page_name: str
    industry: str | None = None
    notes: str | None = None
    countries: str | None = None


class CompetitorResponse(CompetitorCreate):
    id: int
    created_at: datetime | None = None
    updated_at: datetime | None = None

    class Config:
        from_attributes = True


# --- Analytics Schemas ---
class SpendByCountry(BaseModel):
    country_code: str
    country_name: str
    total_spend_lower: float
    total_spend_upper: float
    ad_count: int


class TopAdvertiser(BaseModel):
    page_id: str
    page_name: str
    ad_count: int
    total_spend_lower: float
    total_spend_upper: float


class AdTrend(BaseModel):
    date: str
    ad_count: int
    spend_lower: float
    spend_upper: float


class DashboardSummary(BaseModel):
    total_ads: int
    total_advertisers: int
    total_countries: int
    active_ads: int
    total_spend_lower: float
    total_spend_upper: float
    ads_by_country: list[SpendByCountry]
    top_advertisers: list[TopAdvertiser]
    ad_trends: list[AdTrend]


# --- Fetch Request ---
class FetchRequest(BaseModel):
    search_terms: list[str]
    country_codes: list[str] | None = None  # None = all GCC
    limit: int = 100
