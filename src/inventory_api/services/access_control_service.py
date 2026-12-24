from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from inventory_api.models import Permission, Role, User
from inventory_api.schemas.permission import PermissionResponse
from inventory_api.schemas.role import (
    RoleCreate,
    RolePermissionUpdate,
    RoleResponse,
    RoleUpdate,
)
from inventory_api.schemas.user import UserCreate, UserResponse, UserUpdate
from inventory_api.services.password_service import hash_password

SYSTEM_ROLES = {"admin", "inventory_manager", "viewer"}
ADMIN_REQUIRED_PERMISSIONS = {
    "users:read",
    "users:create",
    "users:update",
    "roles:read",
    "roles:create",
    "roles:update",
    "roles:delete",
    "permissions:read",
    "permissions:assign",
}


class AccessControlService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def list_users(self) -> list[UserResponse]:
        statement = select(User).options(selectinload(User.role)).order_by(User.id)
        result = await self.session.scalars(statement)
        return [UserResponse.model_validate(user) for user in result.all()]

    async def create_user(self, data: UserCreate) -> UserResponse:
        async with self.session.begin():
            email = str(data.email)
            existing = await self.session.scalar(
                select(User.id).where(User.email == email)
            )
            if existing is not None:
                raise ValueError("A user with this email already exists.")

            role = await self.session.get(Role, data.role_id)
            if role is None:
                raise ValueError("Role not found.")

            user = User(
                email=email,
                password_hash=hash_password(data.password.get_secret_value()),
                role_id=role.id,
            )
            self.session.add(user)
            await self.session.flush()
            return UserResponse.model_validate(user)

    async def update_user(
        self,
        user_id: int,
        data: UserUpdate,
    ) -> UserResponse | None:
        async with self.session.begin():
            user = await self.session.scalar(
                select(User)
                .options(selectinload(User.role))
                .where(User.id == user_id)
                .with_for_update()
            )
            if user is None:
                return None

            new_role: Role | None = None
            if data.role_id is not None:
                new_role = await self.session.get(Role, data.role_id)
                if new_role is None:
                    raise ValueError("Role not found.")

            will_remove_admin = (
                user.role.name == "admin"
                and (
                    data.is_active is False
                    or (new_role is not None and new_role.id != user.role_id)
                )
            )
            if will_remove_admin:
                # Serialize changes to admin membership to prevent two concurrent
                # requests from removing the final active administrator.
                await self.session.scalar(
                    select(Role).where(Role.name == "admin").with_for_update()
                )
                active_admin_count = await self.session.scalar(
                    select(func.count(User.id))
                    .join(Role, User.role_id == Role.id)
                    .where(Role.name == "admin", User.is_active.is_(True))
                )
                if active_admin_count is not None and active_admin_count <= 1:
                    raise ValueError(
                        "The last active admin cannot be deactivated or demoted."
                    )

            if data.is_active is not None:
                user.is_active = data.is_active
            if new_role is not None:
                user.role_id = new_role.id

            await self.session.flush()
            return UserResponse.model_validate(user)

    async def list_roles(self) -> list[RoleResponse]:
        statement = (
            select(Role)
            .options(selectinload(Role.permissions))
            .order_by(Role.id)
        )
        result = await self.session.scalars(statement)
        return [RoleResponse.model_validate(role) for role in result.all()]

    async def create_role(self, data: RoleCreate) -> RoleResponse:
        async with self.session.begin():
            existing = await self.session.scalar(
                select(Role.id).where(Role.name == data.name)
            )
            if existing is not None:
                raise ValueError("A role with this name already exists.")

            role = Role(
                name=data.name,
                description=data.description,
                permissions=[],
            )
            self.session.add(role)
            await self.session.flush()
            return RoleResponse.model_validate(role)

    async def update_role(
        self,
        role_id: int,
        data: RoleUpdate,
    ) -> RoleResponse | None:
        async with self.session.begin():
            role = await self.session.scalar(
                select(Role)
                .options(selectinload(Role.permissions))
                .where(Role.id == role_id)
                .with_for_update()
            )
            if role is None:
                return None

            if data.name is not None and data.name != role.name:
                if role.name in SYSTEM_ROLES:
                    raise ValueError("System roles cannot be renamed.")
                duplicate = await self.session.scalar(
                    select(Role.id).where(Role.name == data.name)
                )
                if duplicate is not None:
                    raise ValueError("A role with this name already exists.")
                role.name = data.name

            if "description" in data.model_fields_set:
                role.description = data.description

            await self.session.flush()
            return RoleResponse.model_validate(role)

    async def delete_role(self, role_id: int) -> bool:
        async with self.session.begin():
            role = await self.session.scalar(
                select(Role)
                .options(selectinload(Role.users), selectinload(Role.permissions))
                .where(Role.id == role_id)
                .with_for_update()
            )
            if role is None:
                return False
            if role.name in SYSTEM_ROLES:
                raise ValueError("System roles cannot be deleted.")
            if role.users:
                raise ValueError("A role assigned to users cannot be deleted.")

            await self.session.delete(role)
            return True

    async def list_permissions(self) -> list[PermissionResponse]:
        result = await self.session.scalars(
            select(Permission).order_by(Permission.name)
        )
        return [
            PermissionResponse.model_validate(permission)
            for permission in result.all()
        ]

    async def assign_permissions(
        self,
        role_id: int,
        data: RolePermissionUpdate,
    ) -> RoleResponse | None:
        async with self.session.begin():
            role = await self.session.scalar(
                select(Role)
                .options(selectinload(Role.permissions))
                .where(Role.id == role_id)
                .with_for_update()
            )
            if role is None:
                return None

            permissions = list(
                (
                    await self.session.scalars(
                        select(Permission).where(
                            Permission.id.in_(data.permission_ids)
                        )
                    )
                ).all()
            )
            if len(permissions) != len(data.permission_ids):
                raise ValueError("One or more permissions do not exist.")

            if role.name == "admin":
                selected_names = {permission.name for permission in permissions}
                if not ADMIN_REQUIRED_PERMISSIONS.issubset(selected_names):
                    raise ValueError(
                        "The admin role must retain all user, role, and "
                        "permission management permissions."
                    )

            role.permissions = permissions
            await self.session.flush()
            return RoleResponse.model_validate(role)
