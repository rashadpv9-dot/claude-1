import uuid
from datetime import datetime, timezone

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.core.exceptions import BadRequestError
from app.core.security import (
    create_access_token,
    create_magic_link_token,
    create_refresh_token,
    verify_magic_link_token,
    verify_refresh_token,
)
from app.db.session import get_db
from app.models.organization import Organization, OrganizationMember, Role
from app.models.user import User
from app.schemas.auth import (
    MagicLinkRequest,
    MagicLinkVerify,
    RefreshTokenRequest,
    TokenResponse,
    UserResponse,
)

router = APIRouter()


@router.post("/magic-link", status_code=200)
async def request_magic_link(
    request: MagicLinkRequest,
    db: AsyncSession = Depends(get_db),
):
    """Send a magic link to the user's email. Creates account if new."""
    token = create_magic_link_token(request.email)
    magic_link_url = f"{settings.magic_link_base_url}?token={token}"

    # In production, send this via email. For dev, return in response.
    # TODO: Integrate email sending (aiosmtplib)
    return {
        "message": "Magic link sent to your email",
        "email": request.email,
        # Only include in development
        **({"magic_link": magic_link_url, "token": token} if settings.debug else {}),
    }


@router.post("/verify", response_model=TokenResponse)
async def verify_magic_link(
    request: MagicLinkVerify,
    db: AsyncSession = Depends(get_db),
):
    """Verify magic link token and return JWT tokens. Creates user if new."""
    email = verify_magic_link_token(request.token)

    # Find or create user
    result = await db.execute(select(User).where(User.email == email))
    user = result.scalar_one_or_none()

    if not user:
        user = User(id=uuid.uuid4(), email=email, is_active=True)
        db.add(user)

        # Create default organization
        org_slug = email.split("@")[0].lower().replace(".", "-")
        org = Organization(
            id=uuid.uuid4(),
            name=f"{email}'s Organization",
            slug=f"{org_slug}-{uuid.uuid4().hex[:6]}",
        )
        db.add(org)

        # Add user as owner
        membership = OrganizationMember(
            organization_id=org.id,
            user_id=user.id,
            role=Role.AGENCY_OWNER,
        )
        db.add(membership)
        await db.flush()

    # Update last login
    user.last_login_at = datetime.now(timezone.utc)

    # Get primary org membership for token
    result = await db.execute(
        select(OrganizationMember).where(OrganizationMember.user_id == user.id).limit(1)
    )
    membership = result.scalar_one_or_none()

    access_token = create_access_token(
        user_id=user.id,
        org_id=membership.organization_id if membership else None,
        role=membership.role if membership else None,
    )
    refresh_token = create_refresh_token(user_id=user.id)

    return TokenResponse(
        access_token=access_token,
        refresh_token=refresh_token,
        expires_in=settings.jwt_access_token_expire_minutes * 60,
    )


@router.post("/refresh", response_model=TokenResponse)
async def refresh_token(
    request: RefreshTokenRequest,
    db: AsyncSession = Depends(get_db),
):
    """Refresh access token using refresh token."""
    user_id = verify_refresh_token(request.refresh_token)

    result = await db.execute(select(User).where(User.id == uuid.UUID(user_id)))
    user = result.scalar_one_or_none()
    if not user or not user.is_active:
        raise BadRequestError("User not found or inactive")

    result = await db.execute(
        select(OrganizationMember).where(OrganizationMember.user_id == user.id).limit(1)
    )
    membership = result.scalar_one_or_none()

    access_token = create_access_token(
        user_id=user.id,
        org_id=membership.organization_id if membership else None,
        role=membership.role if membership else None,
    )
    new_refresh_token = create_refresh_token(user_id=user.id)

    return TokenResponse(
        access_token=access_token,
        refresh_token=new_refresh_token,
        expires_in=settings.jwt_access_token_expire_minutes * 60,
    )


@router.get("/me", response_model=UserResponse)
async def get_current_user_info(
    db: AsyncSession = Depends(get_db),
    authorization: str = Depends(lambda authorization="": authorization),
):
    """Get current user info."""
    from app.dependencies import get_current_user

    # This endpoint uses a simplified flow for /me
    pass
