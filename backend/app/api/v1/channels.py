import uuid

from fastapi import APIRouter, Depends, Path
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import BadRequestError, NotFoundError
from app.db.session import get_db
from app.dependencies import WorkspaceContext, get_workspace_context
from app.models.ad_account import AdAccount, Platform
from app.schemas.channel import (
    AdAccountResponse,
    ChannelConnectResponse,
    PlatformStatus,
)

router = APIRouter()

PLATFORM_DISPLAY_NAMES = {
    Platform.GOOGLE_ADS: "Google Ads",
    Platform.META_ADS: "Meta Ads",
    Platform.TIKTOK_ADS: "TikTok Ads",
    Platform.LINKEDIN_ADS: "LinkedIn Ads",
    Platform.TWITTER_ADS: "Twitter/X Ads",
    Platform.SNAPCHAT_ADS: "Snapchat Ads",
}


@router.get("/platforms", response_model=list[PlatformStatus])
async def list_platforms(
    ctx: WorkspaceContext = Depends(get_workspace_context),
    db: AsyncSession = Depends(get_db),
):
    """List all available ad platforms and their connection status."""
    # Count connected accounts per platform for this workspace
    result = await db.execute(
        select(AdAccount.platform, func.count(AdAccount.id))
        .where(
            AdAccount.workspace_id == ctx.workspace_id,
            AdAccount.is_active.is_(True),
        )
        .group_by(AdAccount.platform)
    )
    connected_counts = dict(result.all())

    statuses = []
    for platform in Platform:
        count = connected_counts.get(platform.value, 0)
        statuses.append(
            PlatformStatus(
                platform=platform.value,
                display_name=PLATFORM_DISPLAY_NAMES.get(platform, platform.value),
                connected=count > 0,
                account_count=count,
            )
        )
    return statuses


@router.post("/connect/{platform}", response_model=ChannelConnectResponse)
async def connect_platform(
    platform: str = Path(..., description="Platform to connect"),
    ctx: WorkspaceContext = Depends(get_workspace_context),
):
    """Initiate OAuth flow for an ad platform. Returns the auth URL to redirect to."""
    try:
        platform_enum = Platform(platform)
    except ValueError:
        raise BadRequestError(f"Unknown platform: {platform}")

    from app.channels.registry import channel_registry

    adapter = channel_registry.get_auth_handler(platform_enum)
    auth_url, state = await adapter.get_auth_url(
        workspace_id=ctx.workspace_id,
        organization_id=ctx.organization_id,
    )

    return ChannelConnectResponse(auth_url=auth_url, state=state)


@router.get("/callback/{platform}")
async def oauth_callback(
    platform: str,
    code: str,
    state: str,
    db: AsyncSession = Depends(get_db),
):
    """Handle OAuth callback from an ad platform."""
    try:
        platform_enum = Platform(platform)
    except ValueError:
        raise BadRequestError(f"Unknown platform: {platform}")

    from app.channels.registry import channel_registry

    adapter = channel_registry.get_auth_handler(platform_enum)
    ad_accounts = await adapter.handle_callback(code=code, state=state, db=db)

    return {"message": f"Connected {len(ad_accounts)} ad accounts", "accounts": ad_accounts}


@router.get("/accounts", response_model=list[AdAccountResponse])
async def list_ad_accounts(
    ctx: WorkspaceContext = Depends(get_workspace_context),
    db: AsyncSession = Depends(get_db),
):
    """List all connected ad accounts in the current workspace."""
    result = await db.execute(
        select(AdAccount).where(
            AdAccount.workspace_id == ctx.workspace_id,
            AdAccount.is_active.is_(True),
        )
    )
    return result.scalars().all()


@router.delete("/accounts/{account_id}", status_code=204)
async def disconnect_account(
    account_id: uuid.UUID,
    ctx: WorkspaceContext = Depends(get_workspace_context),
    db: AsyncSession = Depends(get_db),
):
    """Disconnect an ad account."""
    result = await db.execute(
        select(AdAccount).where(
            AdAccount.id == account_id,
            AdAccount.workspace_id == ctx.workspace_id,
        )
    )
    account = result.scalar_one_or_none()
    if not account:
        raise NotFoundError("Ad account not found")

    account.is_active = False
    await db.flush()


@router.post("/accounts/{account_id}/sync")
async def force_sync(
    account_id: uuid.UUID,
    ctx: WorkspaceContext = Depends(get_workspace_context),
    db: AsyncSession = Depends(get_db),
):
    """Force sync campaigns and metrics for an ad account."""
    result = await db.execute(
        select(AdAccount).where(
            AdAccount.id == account_id,
            AdAccount.workspace_id == ctx.workspace_id,
        )
    )
    account = result.scalar_one_or_none()
    if not account:
        raise NotFoundError("Ad account not found")

    # Trigger async Celery tasks
    from app.tasks.sync_campaigns import sync_campaigns_task
    from app.tasks.sync_metrics import sync_metrics_task

    sync_campaigns_task.delay(str(account_id))
    sync_metrics_task.delay(str(account_id))

    return {"message": "Sync started", "account_id": str(account_id)}
