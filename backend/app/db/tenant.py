from contextlib import asynccontextmanager
from uuid import UUID

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession


@asynccontextmanager
async def tenant_context(session: AsyncSession, organization_id: UUID):
    """Set the current tenant (organization) for RLS policies.

    All queries within this context will be automatically filtered
    by the PostgreSQL RLS policies using app.current_org_id.
    """
    await session.execute(
        text("SET LOCAL app.current_org_id = :org_id"),
        {"org_id": str(organization_id)},
    )
    try:
        yield session
    finally:
        await session.execute(text("RESET app.current_org_id"))


async def set_tenant(session: AsyncSession, organization_id: UUID) -> None:
    """Set tenant context for the current transaction (non-context-manager version)."""
    await session.execute(
        text("SET LOCAL app.current_org_id = :org_id"),
        {"org_id": str(organization_id)},
    )
