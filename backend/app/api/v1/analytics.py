from datetime import date, timedelta

from fastapi import APIRouter, Depends, Query
from sqlalchemy import select, func, and_
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_db
from app.dependencies import WorkspaceContext, get_workspace_context
from app.models.ad_account import AdAccount
from app.models.campaign import Campaign
from app.models.metric import Metric
from app.schemas.analytics import (
    ByChannelResponse,
    ChannelBreakdown,
    MetricSummary,
    OverviewResponse,
    TimeseriesPoint,
    TimeseriesResponse,
    DateRangeParams,
)

router = APIRouter()


def _aggregate_metrics(rows) -> MetricSummary:
    """Aggregate raw metric rows into a summary."""
    total = MetricSummary()
    for row in rows:
        total.impressions += int(row.impressions or 0)
        total.clicks += int(row.clicks or 0)
        total.spend += float(row.spend or 0)
        total.conversions += int(row.conversions or 0)
        total.revenue += float(row.revenue or 0)

    if total.impressions > 0:
        total.ctr = round(total.clicks / total.impressions * 100, 4)
        total.cpm = round(total.spend / total.impressions * 1000, 4)
    if total.clicks > 0:
        total.cpc = round(total.spend / total.clicks, 4)
    if total.spend > 0:
        total.roas = round(total.revenue / total.spend, 4)

    return total


@router.get("/overview", response_model=OverviewResponse)
async def analytics_overview(
    ctx: WorkspaceContext = Depends(get_workspace_context),
    db: AsyncSession = Depends(get_db),
    start_date: date = Query(default_factory=lambda: date.today() - timedelta(days=30)),
    end_date: date = Query(default_factory=date.today),
):
    """Cross-channel KPI summary with period-over-period comparison."""
    accounts_q = select(AdAccount.id).where(
        AdAccount.workspace_id == ctx.workspace_id,
        AdAccount.is_active.is_(True),
    )

    # Current period metrics
    current_result = await db.execute(
        select(Metric).where(
            Metric.ad_account_id.in_(accounts_q),
            Metric.time >= start_date,
            Metric.time <= end_date,
        )
    )
    current_metrics = _aggregate_metrics(current_result.scalars().all())

    # Previous period (same duration, shifted back)
    period_days = (end_date - start_date).days
    prev_start = start_date - timedelta(days=period_days)
    prev_end = start_date - timedelta(days=1)

    prev_result = await db.execute(
        select(Metric).where(
            Metric.ad_account_id.in_(accounts_q),
            Metric.time >= prev_start,
            Metric.time <= prev_end,
        )
    )
    prev_metrics = _aggregate_metrics(prev_result.scalars().all())

    # Campaign counts
    campaigns_result = await db.execute(
        select(func.count(Campaign.id)).where(Campaign.ad_account_id.in_(accounts_q))
    )
    total_campaigns = campaigns_result.scalar() or 0

    active_result = await db.execute(
        select(func.count(Campaign.id)).where(
            Campaign.ad_account_id.in_(accounts_q),
            Campaign.status == "active",
        )
    )
    active_campaigns = active_result.scalar() or 0

    # Connected channels
    channels_result = await db.execute(
        select(func.count(func.distinct(AdAccount.platform))).where(
            AdAccount.workspace_id == ctx.workspace_id,
            AdAccount.is_active.is_(True),
        )
    )
    connected_channels = channels_result.scalar() or 0

    return OverviewResponse(
        current_period=current_metrics,
        previous_period=prev_metrics,
        total_campaigns=total_campaigns,
        active_campaigns=active_campaigns,
        connected_channels=connected_channels,
    )


@router.get("/by-channel", response_model=ByChannelResponse)
async def analytics_by_channel(
    ctx: WorkspaceContext = Depends(get_workspace_context),
    db: AsyncSession = Depends(get_db),
    start_date: date = Query(default_factory=lambda: date.today() - timedelta(days=30)),
    end_date: date = Query(default_factory=date.today),
):
    """Per-channel breakdown of metrics."""
    accounts_result = await db.execute(
        select(AdAccount).where(
            AdAccount.workspace_id == ctx.workspace_id,
            AdAccount.is_active.is_(True),
        )
    )
    accounts = accounts_result.scalars().all()
    accounts_by_platform: dict[str, list] = {}
    for acc in accounts:
        accounts_by_platform.setdefault(acc.platform, []).append(acc.id)

    channels = []
    for platform, account_ids in accounts_by_platform.items():
        result = await db.execute(
            select(Metric).where(
                Metric.ad_account_id.in_(account_ids),
                Metric.time >= start_date,
                Metric.time <= end_date,
            )
        )
        metrics = _aggregate_metrics(result.scalars().all())
        channels.append(ChannelBreakdown(platform=platform, metrics=metrics))

    return ByChannelResponse(
        channels=channels,
        date_range=DateRangeParams(start_date=start_date, end_date=end_date),
    )


@router.get("/timeseries", response_model=TimeseriesResponse)
async def analytics_timeseries(
    ctx: WorkspaceContext = Depends(get_workspace_context),
    db: AsyncSession = Depends(get_db),
    start_date: date = Query(default_factory=lambda: date.today() - timedelta(days=30)),
    end_date: date = Query(default_factory=date.today),
    granularity: str = Query("daily", description="daily or weekly"),
):
    """Time-series metrics for charting."""
    accounts_q = select(AdAccount.id).where(
        AdAccount.workspace_id == ctx.workspace_id,
        AdAccount.is_active.is_(True),
    )

    result = await db.execute(
        select(Metric).where(
            Metric.ad_account_id.in_(accounts_q),
            Metric.time >= start_date,
            Metric.time <= end_date,
        ).order_by(Metric.time)
    )
    metrics = result.scalars().all()

    # Group by date
    daily_data: dict[date, list] = {}
    for m in metrics:
        d = m.time.date() if hasattr(m.time, "date") else m.time
        daily_data.setdefault(d, []).append(m)

    data = []
    for d, rows in sorted(daily_data.items()):
        summary = _aggregate_metrics(rows)
        data.append(
            TimeseriesPoint(
                date=d,
                impressions=summary.impressions,
                clicks=summary.clicks,
                spend=summary.spend,
                conversions=summary.conversions,
                revenue=summary.revenue,
            )
        )

    return TimeseriesResponse(
        data=data,
        granularity=granularity,
        date_range=DateRangeParams(start_date=start_date, end_date=end_date),
    )
