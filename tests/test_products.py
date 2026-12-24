import pytest
from httpx import AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker
from sqlalchemy.orm import selectinload

from inventory_api.models import Role, User
from inventory_api.services.token_service import create_access_token


def authorization_header(user_id: int) -> dict[str, str]:
    return {"Authorization": f"Bearer {create_access_token(user_id)}"}


@pytest.mark.asyncio
async def test_products_require_authentication(client: AsyncClient) -> None:
    response = await client.get("/api/v1/products")

    assert response.status_code == 401


@pytest.mark.asyncio
async def test_products_reject_invalid_access_token(client: AsyncClient) -> None:
    response = await client.get(
        "/api/v1/products",
        headers={"Authorization": "Bearer invalid-token"},
    )

    assert response.status_code == 401


@pytest.mark.asyncio
async def test_inventory_manager_can_read_products(
    client: AsyncClient,
    seeded_data: dict[str, int | str],
) -> None:
    response = await client.get(
        "/api/v1/products",
        headers=authorization_header(int(seeded_data["manager_id"])),
    )

    assert response.status_code == 200
    assert len(response.json()) == 1
    assert response.json()[0]["name"] == "Test Keyboard"


@pytest.mark.asyncio
async def test_viewer_can_read_products(
    client: AsyncClient,
    seeded_data: dict[str, int | str],
) -> None:
    response = await client.get(
        "/api/v1/products",
        headers=authorization_header(int(seeded_data["viewer_id"])),
    )

    assert response.status_code == 200


@pytest.mark.asyncio
async def test_admin_without_product_permission_is_forbidden(
    client: AsyncClient,
    seeded_data: dict[str, int | str],
) -> None:
    response = await client.get(
        "/api/v1/products",
        headers=authorization_header(int(seeded_data["admin_id"])),
    )

    assert response.status_code == 403


@pytest.mark.asyncio
async def test_permission_changes_apply_to_existing_access_token(
    client: AsyncClient,
    seeded_data: dict[str, int | str],
    test_session_factory: async_sessionmaker[AsyncSession],
) -> None:
    user_id = int(seeded_data["manager_id"])
    token = create_access_token(user_id)

    async with test_session_factory() as session:
        user = await session.scalar(select(User).where(User.id == user_id))
        assert user is not None

        role = await session.scalar(
            select(Role)
            .options(selectinload(Role.permissions))
            .where(Role.id == user.role_id)
        )
        assert role is not None
        role.permissions = [
            permission
            for permission in role.permissions
            if permission.name != "products:read"
        ]
        await session.commit()

    response = await client.get(
        "/api/v1/products",
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 403


@pytest.mark.asyncio
async def test_viewer_cannot_create_product(
    client: AsyncClient,
    seeded_data: dict[str, int | str],
) -> None:
    response = await client.post(
        "/api/v1/products",
        headers=authorization_header(int(seeded_data["viewer_id"])),
        json={
            "name": "Wireless Mouse",
            "price": 25,
            "stock": 10,
            "category": "Electronics",
        },
    )

    assert response.status_code == 403


@pytest.mark.asyncio
async def test_inventory_manager_can_create_product(
    client: AsyncClient,
    seeded_data: dict[str, int | str],
) -> None:
    response = await client.post(
        "/api/v1/products",
        headers=authorization_header(int(seeded_data["manager_id"])),
        json={
            "name": "Wireless Mouse",
            "price": 25,
            "stock": 10,
            "category": "Electronics",
        },
    )

    assert response.status_code == 201
    assert response.json()["name"] == "Wireless Mouse"


@pytest.mark.asyncio
async def test_product_create_validates_payload(
    client: AsyncClient,
    seeded_data: dict[str, int | str],
) -> None:
    response = await client.post(
        "/api/v1/products",
        headers=authorization_header(int(seeded_data["manager_id"])),
        json={
            "name": "Invalid Product",
            "price": 0,
            "stock": 10,
            "category": "Electronics",
        },
    )

    assert response.status_code == 422


@pytest.mark.asyncio
async def test_inventory_manager_can_update_product(
    client: AsyncClient,
    seeded_data: dict[str, int | str],
) -> None:
    response = await client.put(
        f"/api/v1/products/{seeded_data['product_id']}",
        headers=authorization_header(int(seeded_data["manager_id"])),
        json={
            "name": "Updated Keyboard",
            "price": 95,
            "stock": 25,
            "category": "Electronics",
        },
    )

    assert response.status_code == 200
    assert response.json()["name"] == "Updated Keyboard"


@pytest.mark.asyncio
async def test_viewer_cannot_update_product(
    client: AsyncClient,
    seeded_data: dict[str, int | str],
) -> None:
    response = await client.put(
        f"/api/v1/products/{seeded_data['product_id']}",
        headers=authorization_header(int(seeded_data["viewer_id"])),
        json={
            "name": "Unauthorized Update",
            "price": 95,
            "stock": 25,
            "category": "Electronics",
        },
    )

    assert response.status_code == 403


@pytest.mark.asyncio
async def test_viewer_cannot_delete_product(
    client: AsyncClient,
    seeded_data: dict[str, int | str],
) -> None:
    response = await client.delete(
        f"/api/v1/products/{seeded_data['product_id']}",
        headers=authorization_header(int(seeded_data["viewer_id"])),
    )

    assert response.status_code == 403


@pytest.mark.asyncio
async def test_inventory_manager_can_delete_product(
    client: AsyncClient,
    seeded_data: dict[str, int | str],
) -> None:
    response = await client.delete(
        f"/api/v1/products/{seeded_data['product_id']}",
        headers=authorization_header(int(seeded_data["manager_id"])),
    )

    assert response.status_code == 204
    assert response.content == b""


@pytest.mark.asyncio
async def test_viewer_cannot_increase_stock(
    client: AsyncClient,
    seeded_data: dict[str, int | str],
) -> None:
    response = await client.post(
        f"/api/v1/products/{seeded_data['product_id']}/increase-stock",
        params={"quantity": 5},
        headers=authorization_header(int(seeded_data["viewer_id"])),
    )

    assert response.status_code == 403


@pytest.mark.asyncio
async def test_inventory_manager_can_increase_stock(
    client: AsyncClient,
    seeded_data: dict[str, int | str],
) -> None:
    response = await client.post(
        f"/api/v1/products/{seeded_data['product_id']}/increase-stock",
        params={"quantity": 5},
        headers=authorization_header(int(seeded_data["manager_id"])),
    )

    assert response.status_code == 200
    assert response.json()["stock"] == 25
