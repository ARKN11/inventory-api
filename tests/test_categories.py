import pytest
from httpx import AsyncClient

from inventory_api.services.token_service import create_access_token


def authorization_header(user_id: int) -> dict[str, str]:
    return {"Authorization": f"Bearer {create_access_token(user_id)}"}


@pytest.mark.asyncio
async def test_categories_require_authentication(client: AsyncClient) -> None:
    response = await client.get("/api/v1/categories")

    assert response.status_code == 401


@pytest.mark.asyncio
async def test_viewer_can_read_categories(
    client: AsyncClient,
    seeded_data: dict[str, int | str],
) -> None:
    response = await client.get(
        "/api/v1/categories",
        headers=authorization_header(int(seeded_data["viewer_id"])),
    )

    assert response.status_code == 200
    assert response.json()[0]["name"] == "Electronics"


@pytest.mark.asyncio
async def test_viewer_cannot_create_category(
    client: AsyncClient,
    seeded_data: dict[str, int | str],
) -> None:
    response = await client.post(
        "/api/v1/categories",
        headers=authorization_header(int(seeded_data["viewer_id"])),
        json={"name": "Furniture"},
    )

    assert response.status_code == 403


@pytest.mark.asyncio
async def test_inventory_manager_can_create_category(
    client: AsyncClient,
    seeded_data: dict[str, int | str],
) -> None:
    response = await client.post(
        "/api/v1/categories",
        headers=authorization_header(int(seeded_data["manager_id"])),
        json={"name": "Office Supplies"},
    )

    assert response.status_code == 201
    assert response.json()["name"] == "Office Supplies"


@pytest.mark.asyncio
async def test_duplicate_category_returns_conflict(
    client: AsyncClient,
    seeded_data: dict[str, int | str],
) -> None:
    response = await client.post(
        "/api/v1/categories",
        headers=authorization_header(int(seeded_data["manager_id"])),
        json={"name": "Electronics"},
    )

    assert response.status_code == 409


@pytest.mark.asyncio
async def test_inventory_manager_can_update_category(
    client: AsyncClient,
    seeded_data: dict[str, int | str],
) -> None:
    response = await client.put(
        f"/api/v1/categories/{seeded_data['category_id']}",
        headers=authorization_header(int(seeded_data["manager_id"])),
        json={"name": "Consumer Electronics"},
    )

    assert response.status_code == 200
    assert response.json()["name"] == "Consumer Electronics"


@pytest.mark.asyncio
async def test_viewer_cannot_update_category(
    client: AsyncClient,
    seeded_data: dict[str, int | str],
) -> None:
    response = await client.put(
        f"/api/v1/categories/{seeded_data['category_id']}",
        headers=authorization_header(int(seeded_data["viewer_id"])),
        json={"name": "Unauthorized Category"},
    )

    assert response.status_code == 403


@pytest.mark.asyncio
async def test_category_with_products_cannot_be_deleted(
    client: AsyncClient,
    seeded_data: dict[str, int | str],
) -> None:
    response = await client.delete(
        f"/api/v1/categories/{seeded_data['category_id']}",
        headers=authorization_header(int(seeded_data["manager_id"])),
    )

    assert response.status_code == 409


@pytest.mark.asyncio
async def test_viewer_cannot_delete_category(
    client: AsyncClient,
    seeded_data: dict[str, int | str],
) -> None:
    response = await client.delete(
        f"/api/v1/categories/{seeded_data['category_id']}",
        headers=authorization_header(int(seeded_data["viewer_id"])),
    )

    assert response.status_code == 403


@pytest.mark.asyncio
async def test_inventory_manager_can_delete_empty_category(
    client: AsyncClient,
    seeded_data: dict[str, int | str],
) -> None:
    create_response = await client.post(
        "/api/v1/categories",
        headers=authorization_header(int(seeded_data["manager_id"])),
        json={"name": "Temporary"},
    )
    category_id = create_response.json()["id"]

    response = await client.delete(
        f"/api/v1/categories/{category_id}",
        headers=authorization_header(int(seeded_data["manager_id"])),
    )

    assert response.status_code == 204
    assert response.content == b""
