from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from inventory_api.database.connection import get_session
from inventory_api.dependencies.authentication import CurrentUser
from inventory_api.dependencies.permissions import require_permission
from inventory_api.schemas.permission import PermissionResponse
from inventory_api.schemas.role import (
    RoleCreate,
    RolePermissionUpdate,
    RoleResponse,
    RoleUpdate,
)
from inventory_api.schemas.user import UserCreate, UserResponse, UserUpdate
from inventory_api.services.access_control_service import AccessControlService

router = APIRouter(tags=["Access Control"])
SessionDep = Annotated[AsyncSession, Depends(get_session)]


@router.get(
    "/users",
    response_model=list[UserResponse],
    dependencies=[Depends(require_permission("users:read"))],
)
async def list_users(session: SessionDep) -> list[UserResponse]:
    return await AccessControlService(session).list_users()


@router.post(
    "/users",
    response_model=UserResponse,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(require_permission("users:create"))],
)
async def create_user(data: UserCreate, session: SessionDep) -> UserResponse:
    try:
        return await AccessControlService(session).create_user(data)
    except ValueError as error:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(error),
        ) from error


@router.patch(
    "/users/{user_id}",
    response_model=UserResponse,
    dependencies=[Depends(require_permission("users:update"))],
)
async def update_user(
    user_id: int,
    data: UserUpdate,
    session: SessionDep,
    current_user: CurrentUser,
) -> UserResponse:
    if current_user.id == user_id:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Administrators cannot modify their own account through this endpoint.",
        )

    try:
        user = await AccessControlService(session).update_user(user_id, data)
    except ValueError as error:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(error),
        ) from error

    if user is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found.",
        )
    return user


@router.get(
    "/roles",
    response_model=list[RoleResponse],
    dependencies=[Depends(require_permission("roles:read"))],
)
async def list_roles(session: SessionDep) -> list[RoleResponse]:
    return await AccessControlService(session).list_roles()


@router.post(
    "/roles",
    response_model=RoleResponse,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(require_permission("roles:create"))],
)
async def create_role(data: RoleCreate, session: SessionDep) -> RoleResponse:
    try:
        return await AccessControlService(session).create_role(data)
    except ValueError as error:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(error),
        ) from error


@router.patch(
    "/roles/{role_id}",
    response_model=RoleResponse,
    dependencies=[Depends(require_permission("roles:update"))],
)
async def update_role(
    role_id: int,
    data: RoleUpdate,
    session: SessionDep,
) -> RoleResponse:
    try:
        role = await AccessControlService(session).update_role(role_id, data)
    except ValueError as error:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(error),
        ) from error

    if role is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Role not found.",
        )
    return role


@router.delete(
    "/roles/{role_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    dependencies=[Depends(require_permission("roles:delete"))],
)
async def delete_role(role_id: int, session: SessionDep) -> None:
    try:
        deleted = await AccessControlService(session).delete_role(role_id)
    except ValueError as error:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(error),
        ) from error

    if not deleted:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Role not found.",
        )


@router.get(
    "/permissions",
    response_model=list[PermissionResponse],
    dependencies=[Depends(require_permission("permissions:read"))],
)
async def list_permissions(session: SessionDep) -> list[PermissionResponse]:
    return await AccessControlService(session).list_permissions()


@router.put(
    "/roles/{role_id}/permissions",
    response_model=RoleResponse,
    dependencies=[Depends(require_permission("permissions:assign"))],
)
async def assign_role_permissions(
    role_id: int,
    data: RolePermissionUpdate,
    session: SessionDep,
) -> RoleResponse:
    try:
        role = await AccessControlService(session).assign_permissions(role_id, data)
    except ValueError as error:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(error),
        ) from error

    if role is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Role not found.",
        )
    return role
