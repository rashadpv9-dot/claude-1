import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import ForbiddenError, NotFoundError
from app.core.permissions import is_at_least
from app.db.session import get_db
from app.dependencies import get_current_org_membership
from app.models.organization import OrganizationMember, Role
from app.models.user import User
from app.models.workspace import Workspace, WorkspaceMember
from app.schemas.workspace import (
    OrganizationResponse,
    WorkspaceCreate,
    WorkspaceMemberAdd,
    WorkspaceResponse,
    WorkspaceUpdate,
)

router = APIRouter()


@router.get("/", response_model=list[WorkspaceResponse])
async def list_workspaces(
    membership: OrganizationMember = Depends(get_current_org_membership),
    db: AsyncSession = Depends(get_db),
):
    """List all workspaces in the current organization."""
    result = await db.execute(
        select(Workspace).where(Workspace.organization_id == membership.organization_id)
    )
    return result.scalars().all()


@router.post("/", response_model=WorkspaceResponse, status_code=201)
async def create_workspace(
    data: WorkspaceCreate,
    membership: OrganizationMember = Depends(get_current_org_membership),
    db: AsyncSession = Depends(get_db),
):
    """Create a new workspace (client). Requires manager+ role."""
    if not is_at_least(membership.role, Role.MANAGER):
        raise ForbiddenError("Manager role or higher required to create workspaces")

    workspace = Workspace(
        id=uuid.uuid4(),
        organization_id=membership.organization_id,
        name=data.name,
    )
    db.add(workspace)

    # Auto-add creator as workspace member
    member = WorkspaceMember(workspace_id=workspace.id, user_id=membership.user_id)
    db.add(member)

    await db.flush()
    return workspace


@router.get("/{workspace_id}", response_model=WorkspaceResponse)
async def get_workspace(
    workspace_id: uuid.UUID,
    membership: OrganizationMember = Depends(get_current_org_membership),
    db: AsyncSession = Depends(get_db),
):
    """Get a specific workspace."""
    result = await db.execute(
        select(Workspace).where(
            Workspace.id == workspace_id,
            Workspace.organization_id == membership.organization_id,
        )
    )
    workspace = result.scalar_one_or_none()
    if not workspace:
        raise NotFoundError("Workspace not found")
    return workspace


@router.put("/{workspace_id}", response_model=WorkspaceResponse)
async def update_workspace(
    workspace_id: uuid.UUID,
    data: WorkspaceUpdate,
    membership: OrganizationMember = Depends(get_current_org_membership),
    db: AsyncSession = Depends(get_db),
):
    """Update a workspace. Requires manager+ role."""
    if not is_at_least(membership.role, Role.MANAGER):
        raise ForbiddenError("Manager role or higher required")

    result = await db.execute(
        select(Workspace).where(
            Workspace.id == workspace_id,
            Workspace.organization_id == membership.organization_id,
        )
    )
    workspace = result.scalar_one_or_none()
    if not workspace:
        raise NotFoundError("Workspace not found")

    if data.name is not None:
        workspace.name = data.name

    await db.flush()
    return workspace


@router.delete("/{workspace_id}", status_code=204)
async def delete_workspace(
    workspace_id: uuid.UUID,
    membership: OrganizationMember = Depends(get_current_org_membership),
    db: AsyncSession = Depends(get_db),
):
    """Delete a workspace. Requires admin+ role."""
    if not is_at_least(membership.role, Role.AGENCY_ADMIN):
        raise ForbiddenError("Admin role or higher required")

    result = await db.execute(
        select(Workspace).where(
            Workspace.id == workspace_id,
            Workspace.organization_id == membership.organization_id,
        )
    )
    workspace = result.scalar_one_or_none()
    if not workspace:
        raise NotFoundError("Workspace not found")

    await db.delete(workspace)


@router.post("/{workspace_id}/members", status_code=201)
async def add_workspace_member(
    workspace_id: uuid.UUID,
    data: WorkspaceMemberAdd,
    membership: OrganizationMember = Depends(get_current_org_membership),
    db: AsyncSession = Depends(get_db),
):
    """Add a user to a workspace. Requires manager+ role."""
    if not is_at_least(membership.role, Role.MANAGER):
        raise ForbiddenError("Manager role or higher required")

    member = WorkspaceMember(workspace_id=workspace_id, user_id=data.user_id)
    db.add(member)
    await db.flush()
    return {"message": "Member added"}
