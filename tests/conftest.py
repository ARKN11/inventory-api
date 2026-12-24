import os
from collections.abc import AsyncIterator
from uuid import uuid4

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy import text
from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

import inventory_api.dependencies.authentication as authentication
from inventory_api.config import settings
from inventory_api.database.base import Base
from inventory_api.database.connection import get_session
from inventory_api.main import app
from inventory_api.models import Category, Permission, Product, Role, User
from inventory_api.services.password_service import hash_password

TEST_SCHEMA = f"inventory_test_{uuid4().hex}"

ROLE_PERMISSIONS = {
    "admin": [
        "users:read",
        "users:create",
        "users:update",
        "roles:read",
        "roles:create",
        "roles:update",
        "roles:delete",
        "permissions:read",
        "permissions:assign",
    ],
    "inventory_manager": [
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
    ],
    "viewer": [
        "products:read",
        "categories:read",
        "inventory:read",
    ],
}


@pytest.fixture(scope="session")
async def test_engine() -> AsyncIterator[AsyncEngine]:
    database_url = os.getenv("TEST_DATABASE_URL", settings.database_url)
    engine = create_async_engine(
        database_url,
        pool_pre_ping=True,
        execution_options={
            "schema_translate_map": {"inventory": TEST_SCHEMA},
        },
    )

    try:
        async with engine.begin() as connection:
            await connection.execute(text(f'CREATE SCHEMA "{TEST_SCHEMA}"'))
            await connection.run_sync(Base.metadata.create_all)

        yield engine
    finally:
        async with engine.begin() as connection:
            await connection.run_sync(Base.metadata.drop_all)
            await connection.execute(text(f'DROP SCHEMA "{TEST_SCHEMA}" CASCADE'))
        await engine.dispose()


@pytest.fixture
async def test_session_factory(
    test_engine: AsyncEngine,
) -> AsyncIterator[async_sessionmaker[AsyncSession]]:
    async with test_engine.connect() as connection:
        transaction = await connection.begin()
        session_factory = async_sessionmaker(
            bind=connection,
            class_=AsyncSession,
            expire_on_commit=False,
            join_transaction_mode="create_savepoint",
        )

        try:
            yield session_factory
        finally:
            await transaction.rollback()


@pytest.fixture
async def client(
    monkeypatch: pytest.MonkeyPatch,
    test_session_factory: async_sessionmaker[AsyncSession],
) -> AsyncIterator[AsyncClient]:
    monkeypatch.setattr(authentication, "SessionFactory", test_session_factory)

    async def override_get_session() -> AsyncIterator[AsyncSession]:
        async with test_session_factory() as session:
            yield session

    app.dependency_overrides[get_session] = override_get_session

    try:
        async with AsyncClient(
            transport=ASGITransport(app=app),
            base_url="http://test",
        ) as test_client:
            yield test_client
    finally:
        app.dependency_overrides.clear()


@pytest.fixture
async def seeded_data(
    test_session_factory: async_sessionmaker[AsyncSession],
) -> dict[str, int | str]:
    async with test_session_factory() as session:
        permissions = {
            name: Permission(name=name)
            for names in ROLE_PERMISSIONS.values()
            for name in names
        }

        roles = {
            role_name: Role(
                name=role_name,
                permissions=[permissions[name] for name in permission_names],
            )
            for role_name, permission_names in ROLE_PERMISSIONS.items()
        }
        session.add_all(roles.values())
        await session.flush()

        manager_password = "Manager-password-123"
        viewer_password = "Viewer-password-123"
        admin_password = "Admin-password-123"
        inactive_password = "Inactive-password-123"

        manager = User(
            email="manager@example.com",
            password_hash=hash_password(manager_password),
            role=roles["inventory_manager"],
        )
        viewer = User(
            email="viewer@example.com",
            password_hash=hash_password(viewer_password),
            role=roles["viewer"],
        )
        admin = User(
            email="admin@example.com",
            password_hash=hash_password(admin_password),
            role=roles["admin"],
        )
        inactive_user = User(
            email="inactive@example.com",
            password_hash=hash_password(inactive_password),
            role=roles["inventory_manager"],
            is_active=False,
        )

        category = Category(name="Electronics")
        session.add_all([manager, viewer, admin, inactive_user, category])
        await session.flush()

        product = Product(
            name="Test Keyboard",
            price=85,
            stock=20,
            category=category,
        )
        session.add(product)
        await session.commit()

        return {
            "manager_id": manager.id,
            "viewer_id": viewer.id,
            "admin_id": admin.id,
            "inactive_user_id": inactive_user.id,
            "category_id": category.id,
            "product_id": product.id,
            "manager_password": manager_password,
            "viewer_password": viewer_password,
            "admin_password": admin_password,
            "inactive_password": inactive_password,
        }
