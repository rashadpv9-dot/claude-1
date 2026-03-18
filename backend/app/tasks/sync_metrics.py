"""Celery tasks for syncing metrics from ad platforms."""

import uuid
from datetime import date, datetime, timedelta, timezone

from app.tasks.celery_app import celery_app


@celery_app.task(name="app.tasks.sync_metrics.sync_metrics_task", bind=True, max_retries=3)
def sync_metrics_task(self, ad_account_id: str, days_back: int = 7):
    """Sync metrics for a specific ad account."""
    import asyncio

    asyncio.run(_sync_metrics(ad_account_id, days_back))


async def _sync_metrics(ad_account_id: str, days_back: int = 7):
    from sqlalchemy import select

    from app.channels.base import DateRange
    from app.channels.registry import channel_registry
    from app.db.session import async_session_factory
    from app.models.ad_account import AdAccount, Platform
    from app.models.metric import Metric

    async with async_session_factory() as db:
        result = await db.execute(
            select(AdAccount).where(AdAccount.id == uuid.UUID(ad_account_id))
        )
        ad_account = result.scalar_one_or_none()
        if not ad_account or not ad_account.is_active:
            return

        adapter = channel_registry.get_adapter(Platform(ad_account.platform), ad_account)
        date_range = DateRange(
            start_date=date.today() - timedelta(days=days_back),
            end_date=date.today(),
        )

        platform_metrics = await adapter.get_metrics(
            ad_account.platform_account_id, date_range
        )

        for pm in platform_metrics:
            # Calculate derived metrics
            ctr = (pm.clicks / pm.impressions * 100) if pm.impressions > 0 else 0
            cpc = (pm.spend / pm.clicks) if pm.clicks > 0 else 0
            cpm = (pm.spend / pm.impressions * 1000) if pm.impressions > 0 else 0
            roas = (pm.revenue / pm.spend) if pm.spend > 0 else 0

            metric = Metric(
                id=uuid.uuid4(),
                time=datetime.combine(pm.date, datetime.min.time(), tzinfo=timezone.utc),
                ad_account_id=ad_account.id,
                campaign_id=None,  # Would need campaign UUID mapping
                platform=ad_account.platform,
                impressions=pm.impressions,
                clicks=pm.clicks,
                spend=pm.spend,
                conversions=pm.conversions,
                revenue=pm.revenue,
                ctr=ctr,
                cpc=cpc,
                cpm=cpm,
                roas=roas,
            )
            db.add(metric)

        await db.commit()


@celery_app.task(name="app.tasks.sync_metrics.sync_all_metrics")
def sync_all_metrics():
    """Sync metrics for all active ad accounts."""
    import asyncio

    asyncio.run(_sync_all_metrics())


async def _sync_all_metrics():
    from sqlalchemy import select

    from app.db.session import async_session_factory
    from app.models.ad_account import AdAccount

    async with async_session_factory() as db:
        result = await db.execute(
            select(AdAccount.id).where(AdAccount.is_active.is_(True))
        )
        account_ids = [str(row[0]) for row in result.all()]

    for account_id in account_ids:
        sync_metrics_task.delay(account_id)
