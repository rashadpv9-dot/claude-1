from datetime import date, datetime

from pydantic import BaseModel


class DateRangeParams(BaseModel):
    start_date: date
    end_date: date


class MetricSummary(BaseModel):
    impressions: int = 0
    clicks: int = 0
    spend: float = 0.0
    conversions: int = 0
    revenue: float = 0.0
    ctr: float = 0.0
    cpc: float = 0.0
    cpm: float = 0.0
    roas: float = 0.0


class OverviewResponse(BaseModel):
    current_period: MetricSummary
    previous_period: MetricSummary
    total_campaigns: int
    active_campaigns: int
    connected_channels: int


class ChannelBreakdown(BaseModel):
    platform: str
    metrics: MetricSummary


class ByChannelResponse(BaseModel):
    channels: list[ChannelBreakdown]
    date_range: DateRangeParams


class TimeseriesPoint(BaseModel):
    date: date
    impressions: int = 0
    clicks: int = 0
    spend: float = 0.0
    conversions: int = 0
    revenue: float = 0.0


class TimeseriesResponse(BaseModel):
    data: list[TimeseriesPoint]
    granularity: str
    date_range: DateRangeParams
