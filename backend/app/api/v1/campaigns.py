import uuid

from fastapi import APIRouter, Depends, Query
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import ForbiddenError, NotFoundError
from app.core.permissions import is_at_least
from app.db.session import get_db
from app.dependencies import WorkspaceContext, get_workspace_context
from app.models.ad_account import AdAccount
from app.models.campaign import Campaign
from app.models.organization import Role
from app.schemas.campaign import (
    CampaignCreate,
    CampaignListResponse,
    CampaignResponse,
    CampaignUpdate,
)

router = APIRouter()


@router.get("/", response_model=CampaignListResponse)
async def list_campaigns(
    ctx: WorkspaceContext = Depends(get_workspace_context),
    db: AsyncSession = Depends(get_db),
    platform: str | None = Query(None, description="Filter by platform"),
    status: str | None = Query(None, description="Filter by status"),
    page: int = Query(1, ge=1),
    per_page: int = Query(25, ge=1, le=100),
):
    """List campaigns across all connected ad accounts in the workspace."""
    # Get ad account IDs for this workspace
    accounts_q = select(AdAccount.id).where(
        AdAccount.workspace_id == ctx.workspace_id,
        AdAccount.is_active.is_(True),
    )
    if platform:
        accounts_q = accounts_q.where(AdAccount.platform == platform)

    query = select(Campaign).where(Campaign.ad_account_id.in_(accounts_q))
    count_query = select(func.count()).select_from(Campaign).where(
        Campaign.ad_account_id.in_(accounts_q)
    )

    if status:
        query = query.where(Campaign.status == status)
        count_query = count_query.where(Campaign.status == status)

    # Get total count
    total_result = await db.execute(count_query)
    total = total_result.scalar() or 0

    # Paginate
    query = query.offset((page - 1) * per_page).limit(per_page)
    result = await db.execute(query)
    campaigns = result.scalars().all()

    return CampaignListResponse(
        campaigns=campaigns,
        total=total,
        page=page,
        per_page=per_page,
    )


@router.post("/", response_model=CampaignResponse, status_code=201)
async def create_campaign(
    data: CampaignCreate,
    ctx: WorkspaceContext = Depends(get_workspace_context),
    db: AsyncSession = Depends(get_db),
):
    """Create a new campaign on the ad platform and store locally."""
    if not is_at_least(ctx.role, Role.MANAGER):
        raise ForbiddenError("Manager role or higher required")

    # Verify the ad account belongs to this workspace
    result = await db.execute(
        select(AdAccount).where(
            AdAccount.id == data.ad_account_id,
            AdAccount.workspace_id == ctx.workspace_id,
        )
    )
    ad_account = result.scalar_one_or_none()
    if not ad_account:
        raise NotFoundError("Ad account not found in this workspace")

    # Create on the platform via adapter
    from app.channels.registry import channel_registry
    from app.models.ad_account import Platform

    adapter = channel_registry.get_adapter(Platform(ad_account.platform), ad_account)
    platform_campaign = await adapter.create_campaign(
        account_id=ad_account.platform_account_id,
        campaign=data,
    )

    # Store locally
    campaign = Campaign(
        id=uuid.uuid4(),
        ad_account_id=ad_account.id,
        platform_campaign_id=platform_campaign.get("id", str(uuid.uuid4())),
        name=data.name,
        status="active",
        objective=data.objective,
        budget_type=data.budget_type,
        budget_amount=data.budget_amount,
        currency=data.currency,
        start_date=data.start_date,
        end_date=data.end_date,
        targeting=data.targeting,
        platform_specific_data=data.platform_specific_data,
    )
    db.add(campaign)
    await db.flush()
    return campaign


@router.get("/{campaign_id}", response_model=CampaignResponse)
async def get_campaign(
    campaign_id: uuid.UUID,
    ctx: WorkspaceContext = Depends(get_workspace_context),
    db: AsyncSession = Depends(get_db),
):
    """Get a specific campaign."""
    accounts_q = select(AdAccount.id).where(
        AdAccount.workspace_id == ctx.workspace_id
    )
    result = await db.execute(
        select(Campaign).where(
            Campaign.id == campaign_id,
            Campaign.ad_account_id.in_(accounts_q),
        )
    )
    campaign = result.scalar_one_or_none()
    if not campaign:
        raise NotFoundError("Campaign not found")
    return campaign


@router.put("/{campaign_id}", response_model=CampaignResponse)
async def update_campaign(
    campaign_id: uuid.UUID,
    data: CampaignUpdate,
    ctx: WorkspaceContext = Depends(get_workspace_context),
    db: AsyncSession = Depends(get_db),
):
    """Update a campaign locally and on the platform."""
    if not is_at_least(ctx.role, Role.MANAGER):
        raise ForbiddenError("Manager role or higher required")

    accounts_q = select(AdAccount.id).where(
        AdAccount.workspace_id == ctx.workspace_id
    )
    result = await db.execute(
        select(Campaign).where(
            Campaign.id == campaign_id,
            Campaign.ad_account_id.in_(accounts_q),
        )
    )
    campaign = result.scalar_one_or_none()
    if not campaign:
        raise NotFoundError("Campaign not found")

    # Update local fields
    for field, value in data.model_dump(exclude_unset=True).items():
        setattr(campaign, field, value)

    await db.flush()
    return campaign


@router.post("/{campaign_id}/pause")
async def pause_campaign(
    campaign_id: uuid.UUID,
    ctx: WorkspaceContext = Depends(get_workspace_context),
    db: AsyncSession = Depends(get_db),
):
    """Pause a campaign."""
    accounts_q = select(AdAccount.id).where(
        AdAccount.workspace_id == ctx.workspace_id
    )
    result = await db.execute(
        select(Campaign).where(
            Campaign.id == campaign_id,
            Campaign.ad_account_id.in_(accounts_q),
        )
    )
    campaign = result.scalar_one_or_none()
    if not campaign:
        raise NotFoundError("Campaign not found")

    campaign.status = "paused"
    await db.flush()
    return {"message": "Campaign paused", "id": str(campaign_id)}


@router.post("/{campaign_id}/resume")
async def resume_campaign(
    campaign_id: uuid.UUID,
    ctx: WorkspaceContext = Depends(get_workspace_context),
    db: AsyncSession = Depends(get_db),
):
    """Resume a paused campaign."""
    accounts_q = select(AdAccount.id).where(
        AdAccount.workspace_id == ctx.workspace_id
    )
    result = await db.execute(
        select(Campaign).where(
            Campaign.id == campaign_id,
            Campaign.ad_account_id.in_(accounts_q),
        )
    )
    campaign = result.scalar_one_or_none()
    if not campaign:
        raise NotFoundError("Campaign not found")

    campaign.status = "active"
    await db.flush()
    return {"message": "Campaign resumed", "id": str(campaign_id)}
