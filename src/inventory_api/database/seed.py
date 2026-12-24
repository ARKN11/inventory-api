import asyncio

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from inventory_api.database.connection import SessionFactory, engine
from inventory_api.models import Permission, Role

PERMISSIONS: dict[str, str] = {
    "products:read": "View products.",
    "products:create": "Create products.",
    "products:update": "Update products.",
    "products:delete": "Delete products.",
    "categories:read": "View categories.",
    "categories:create": "Create categories.",
    "categories:update": "Update categories.",
    "categories:delete": "Delete categories.",
    "inventory:read": "View inventory information.",
    "inventory:update": "Update product stock.",
    "users:read": "View users.",
    "users:create": "Create users.",
    "users:update": "Update users.",
    "roles:read": "View roles.",
    "roles:create": "Create roles.",
    "roles:update": "Update roles.",
    "roles:delete": "Delete roles.",
    "permissions:read": "View permissions.",
    "permissions:assign": "Assign permissions to roles.",
}


ROLE_PERMISSIONS: dict[str, tuple[str, ...]] = {
    "admin": (
        "products:read",
        "products:create",
        "products:update",
        "products:delete",
        "categories:read",
        "categories:create",
        "categories:update",
        "categories:delete",
        "inventory:read",
        "inventory:update",
        "users:read",
        "users:create",
        "users:update",
        "roles:read",
        "roles:create",
        "roles:update",
        "roles:delete",
        "permissions:read",
        "permissions:assign",
    ),
    "inventory_manager": (
        "products:read",
        "products:create",
        "products:update",
        "products:delete",
        "categories:read",
        "categories:create",
        "categories:update",
        "categories:delete",
        "inventory:read",
        "inventory:update",
    ),
    "viewer": (
        "products:read",
        "categories:read",
        "inventory:read",
    ),
}


ROLE_DESCRIPTIONS: dict[str, str] = {
    "admin": "Manages users, roles, and permissions.",
    "inventory_manager": "Manages products, categories, and inventory.",
    "viewer": "Can view products, categories, and inventory.",
}


async def seed_rbac(session: AsyncSession) -> None:
    roles_result = await session.scalars(
        select(Role).options(selectinload(Role.permissions))
    )
    roles = {role.name: role for role in roles_result.all()}

    for role_name, description in ROLE_DESCRIPTIONS.items():
        if role_name not in roles:
            role = Role(
                name=role_name,
                description=description,
                permissions=[],
            )
            session.add(role)
            roles[role_name] = role

    await session.flush()

    permissions_result = await session.scalars(select(Permission))
    permissions = {
        permission.name: permission for permission in permissions_result.all()
    }

    for permission_name, description in PERMISSIONS.items():
        if permission_name not in permissions:
            permission = Permission(
                name=permission_name,
                description=description,
            )
            session.add(permission)
            permissions[permission_name] = permission

    await session.flush()

    for role_name, permission_names in ROLE_PERMISSIONS.items():
        role = roles[role_name]

        existing_permission_ids = {permission.id for permission in role.permissions}

        for permission_name in permission_names:
            permission = permissions[permission_name]

            if permission.id not in existing_permission_ids:
                role.permissions.append(permission)


async def main() -> None:
    try:
        async with SessionFactory.begin() as session:
            await seed_rbac(session)

        print("RBAC seed completed successfully.")
    finally:
        await engine.dispose()


if __name__ == "__main__":
    asyncio.run(main())
