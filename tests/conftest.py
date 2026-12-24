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

MANAGER_PASSWORD = "Manager-password-123"
VIEWER_PASSWORD = "Viewer-password-123"
ADMIN_PASSWORD = "Admin-password-123"
INACTIVE_PASSWORD = "Inactive-password-123"

MANAGER_PASSWORD_HASH = hash_password(MANAGER_PASSWORD)
VIEWER_PASSWORD_HASH = hash_password(VIEWER_PASSWORD)
ADMIN_PASSWORD_HASH = hash_password(ADMIN_PASSWORD)
INACTIVE_PASSWORD_HASH = hash_password(INACTIVE_PASSWORD)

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


@pytest.fixture
async def test_engine() -> AsyncIterator[AsyncEngine]:
    database_url = os.getenv("TEST_DATABASE_URL", settings.database_url)
    engine = create_async_engine(
        database_url,
        pool_pre_ping=True,
        execution_options={
            "schema_translate_map": {"inventory": TEST_SCHEMA},
        },
    )
    schema_created = False

    try:
        async with engine.begin() as connection:
            await connection.execute(text(f'CREATE SCHEMA "{TEST_SCHEMA}"'))
            schema_created = True
            await connection.run_sync(Base.metadata.create_all)

        yield engine
    finally:
        if schema_created:
            async with engine.begin() as connection:
                await connection.execute(
                    text(f'DROP SCHEMA "{TEST_SCHEMA}" CASCADE')
                )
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

        manager = User(
            email="manager@example.com",
            password_hash=MANAGER_PASSWORD_HASH,
            role=roles["inventory_manager"],
        )
        viewer = User(
            email="viewer@example.com",
            password_hash=VIEWER_PASSWORD_HASH,
            role=roles["viewer"],
        )
        admin = User(
            email="admin@example.com",
            password_hash=ADMIN_PASSWORD_HASH,
            role=roles["admin"],
        )
        inactive_user = User(
            email="inactive@example.com",
            password_hash=INACTIVE_PASSWORD_HASH,
            role=roles["inventory_manager"],
            is_active=False,
        )

        electronics = Category(name="Electronics")
        furniture = Category(name="Furniture")
        stationery = Category(name="Stationery")
        session.add_all(
            [manager, viewer, admin, inactive_user, electronics, furniture, stationery]
        )
        await session.flush()

        products = [
            Product(
                name="Test Keyboard",
                price=85,
                stock=20,
                category=electronics,
            ),
            Product(
                name="Test Mouse",
                price=25,
                stock=50,
                category=electronics,
            ),
            Product(
                name="Test Monitor",
                price=220,
                stock=15,
                category=electronics,
            ),
            Product(
                name="Test Chair",
                price=150,
                stock=10,
                category=furniture,
            ),
            Product(
                name="Test Desk",
                price=300,
                stock=5,
                category=furniture,
            ),
            Product(
                name="Test Notebook",
                price=5,
                stock=100,
                category=stationery,
            ),
        ]
        session.add_all(products)
        await session.flush()
        await session.commit()

        return {
            "manager_id": manager.id,
            "viewer_id": viewer.id,
            "admin_id": admin.id,
            "inactive_user_id": inactive_user.id,
            "category_id": electronics.id,
            "product_id": products[0].id,
            "manager_password": MANAGER_PASSWORD,
            "viewer_password": VIEWER_PASSWORD,
            "admin_password": ADMIN_PASSWORD,
            "inactive_password": INACTIVE_PASSWORD,
        }
