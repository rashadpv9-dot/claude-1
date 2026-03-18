"""Celery tasks for syncing campaigns from ad platforms."""

import uuid
from datetime import datetime, timezone

from app.tasks.celery_app import celery_app


@celery_app.task(name="app.tasks.sync_campaigns.sync_campaigns_task", bind=True, max_retries=3)
def sync_campaigns_task(self, ad_account_id: str):
    """Sync campaigns for a specific ad account from the platform."""
    import asyncio

    asyncio.run(_sync_campaigns(ad_account_id))


async def _sync_campaigns(ad_account_id: str):
    from sqlalchemy import select

    from app.channels.registry import channel_registry
    from app.db.session import async_session_factory
    from app.models.ad_account import AdAccount, Platform
    from app.models.campaign import Campaign

    async with async_session_factory() as db:
        result = await db.execute(
            select(AdAccount).where(AdAccount.id == uuid.UUID(ad_account_id))
        )
        ad_account = result.scalar_one_or_none()
        if not ad_account or not ad_account.is_active:
            return

        adapter = channel_registry.get_adapter(Platform(ad_account.platform), ad_account)
        platform_campaigns = await adapter.get_campaigns(ad_account.platform_account_id)

        for pc in platform_campaigns:
            # Upsert: find existing or create new
            result = await db.execute(
                select(Campaign).where(
                    Campaign.ad_account_id == ad_account.id,
                    Campaign.platform_campaign_id == pc.id,
                )
            )
            campaign = result.scalar_one_or_none()

            if campaign:
                campaign.name = pc.name
                campaign.status = pc.status
                campaign.budget_amount = pc.budget_amount
                campaign.budget_type = pc.budget_type
                campaign.synced_at = datetime.now(timezone.utc)
            else:
                campaign = Campaign(
                    id=uuid.uuid4(),
                    ad_account_id=ad_account.id,
                    platform_campaign_id=pc.id,
                    name=pc.name,
                    status=pc.status,
                    objective=pc.objective,
                    budget_type=pc.budget_type,
                    budget_amount=pc.budget_amount,
                    currency=pc.currency,
                    synced_at=datetime.now(timezone.utc),
                )
                db.add(campaign)

        await db.commit()


@celery_app.task(name="app.tasks.sync_campaigns.sync_all_campaigns")
def sync_all_campaigns():
    """Sync campaigns for all active ad accounts."""
    import asyncio

    asyncio.run(_sync_all_campaigns())


async def _sync_all_campaigns():
    from sqlalchemy import select

    from app.db.session import async_session_factory
    from app.models.ad_account import AdAccount

    async with async_session_factory() as db:
        result = await db.execute(
            select(AdAccount.id).where(AdAccount.is_active.is_(True))
        )
        account_ids = [str(row[0]) for row in result.all()]

    for account_id in account_ids:
        sync_campaigns_task.delay(account_id)
