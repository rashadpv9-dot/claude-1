import uuid

from fastapi import Depends, Header
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import NotFoundError, UnauthorizedError
from app.core.security import verify_access_token
from app.db.session import get_db
from app.models.organization import OrganizationMember
from app.models.user import User


async def get_current_user(
    authorization: str = Header(..., description="Bearer <token>"),
    db: AsyncSession = Depends(get_db),
) -> User:
    if not authorization.startswith("Bearer "):
        raise UnauthorizedError("Invalid authorization header")

    token = authorization[7:]
    payload = verify_access_token(token)

    user_id = uuid.UUID(payload["sub"])
    result = await db.execute(select(User).where(User.id == user_id, User.is_active.is_(True)))
    user = result.scalar_one_or_none()

    if not user:
        raise UnauthorizedError("User not found or inactive")

    return user


async def get_current_org_membership(
    current_user: User = Depends(get_current_user),
    x_organization_id: str = Header(..., description="Organization UUID"),
    db: AsyncSession = Depends(get_db),
) -> OrganizationMember:
    org_id = uuid.UUID(x_organization_id)
    result = await db.execute(
        select(OrganizationMember).where(
            OrganizationMember.organization_id == org_id,
            OrganizationMember.user_id == current_user.id,
        )
    )
    membership = result.scalar_one_or_none()
    if not membership:
        raise NotFoundError("You are not a member of this organization")
    return membership


class WorkspaceContext:
    """Resolved workspace context with user, org, and workspace IDs."""

    def __init__(self, user: User, membership: OrganizationMember, workspace_id: uuid.UUID):
        self.user = user
        self.membership = membership
        self.workspace_id = workspace_id
        self.organization_id = membership.organization_id
        self.role = membership.role


async def get_workspace_context(
    membership: OrganizationMember = Depends(get_current_org_membership),
    x_workspace_id: str = Header(..., description="Workspace UUID"),
    current_user: User = Depends(get_current_user),
) -> WorkspaceContext:
    workspace_id = uuid.UUID(x_workspace_id)
    return WorkspaceContext(
        user=current_user,
        membership=membership,
        workspace_id=workspace_id,
    )
