"""Celery task for proactively refreshing ad platform tokens."""

from datetime import datetime, timedelta, timezone

from app.tasks.celery_app import celery_app


@celery_app.task(name="app.tasks.refresh_tokens.refresh_expiring_tokens")
def refresh_expiring_tokens():
    """Refresh tokens that will expire within the next hour."""
    import asyncio

    asyncio.run(_refresh_tokens())


async def _refresh_tokens():
    from sqlalchemy import select

    from app.channels.registry import channel_registry
    from app.channels.token_manager import token_manager
    from app.db.session import async_session_factory
    from app.models.ad_account import AdAccount, AdAccountCredentials, Platform

    threshold = datetime.now(timezone.utc) + timedelta(hours=1)

    async with async_session_factory() as db:
        result = await db.execute(
            select(AdAccountCredentials)
            .join(AdAccount)
            .where(
                AdAccount.is_active.is_(True),
                AdAccountCredentials.token_expires_at.isnot(None),
                AdAccountCredentials.token_expires_at <= threshold,
            )
        )
        expiring_creds = result.scalars().all()

        for creds in expiring_creds:
            ad_account_result = await db.execute(
                select(AdAccount).where(AdAccount.id == creds.ad_account_id)
            )
            ad_account = ad_account_result.scalar_one_or_none()
            if not ad_account:
                continue

            try:
                adapter = channel_registry.get_adapter(
                    Platform(ad_account.platform), ad_account
                )

                if creds.refresh_token_enc:
                    refresh_token = token_manager.decrypt(creds.refresh_token_enc)
                    new_tokens = await adapter.refresh_token(refresh_token)

                    creds.access_token_enc = token_manager.encrypt(new_tokens.access_token)
                    if new_tokens.refresh_token:
                        creds.refresh_token_enc = token_manager.encrypt(new_tokens.refresh_token)
                    if new_tokens.expires_in:
                        creds.token_expires_at = datetime.now(timezone.utc) + timedelta(
                            seconds=new_tokens.expires_in
                        )
            except Exception:
                # Log error but continue with other tokens
                continue

        await db.commit()
