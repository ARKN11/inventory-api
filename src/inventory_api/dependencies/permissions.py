from collections.abc import Awaitable, Callable

from fastapi import HTTPException, status

from inventory_api.dependencies.authentication import CurrentUser
from inventory_api.models import User


def require_permission(
    permission_name: str,
) -> Callable[[CurrentUser], Awaitable[User]]:
    async def permission_checker(
        current_user: CurrentUser,
    ) -> User:
        role = current_user.role

        if role is None:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Insufficient permissions.",
            )

        user_permissions = {permission.name for permission in role.permissions}

        if permission_name not in user_permissions:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Insufficient permissions.",
            )

        return current_user

    return permission_checker
