from functools import wraps

from fastapi import Depends

from app.core.exceptions import ForbiddenError
from app.models.organization import Role


# Role hierarchy: owner > admin > manager > viewer
ROLE_HIERARCHY = {
    Role.AGENCY_OWNER: 4,
    Role.AGENCY_ADMIN: 3,
    Role.MANAGER: 2,
    Role.VIEWER: 1,
}


def require_role(minimum_role: Role):
    """Dependency that checks if the current user has at least the required role."""

    def check_role(current_user_role: str = "viewer"):
        user_level = ROLE_HIERARCHY.get(current_user_role, 0)
        required_level = ROLE_HIERARCHY.get(minimum_role, 0)
        if user_level < required_level:
            raise ForbiddenError(
                f"Role '{minimum_role}' or higher required. You have '{current_user_role}'."
            )
        return current_user_role

    return check_role


def is_at_least(user_role: str, minimum_role: Role) -> bool:
    """Check if a role meets the minimum requirement."""
    return ROLE_HIERARCHY.get(user_role, 0) >= ROLE_HIERARCHY.get(minimum_role, 0)
