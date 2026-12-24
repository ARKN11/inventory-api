import pytest
from httpx import AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from inventory_api.models import Role, User
from inventory_api.services.token_service import create_access_token


def authorization_header(user_id: int) -> dict[str, str]:
    return {"Authorization": f"Bearer {create_access_token(user_id)}"}


@pytest.mark.asyncio
async def test_admin_can_list_users(
    client: AsyncClient,
    seeded_data: dict[str, int | str],
) -> None:
    response = await client.get(
        "/api/v1/users",
        headers=authorization_header(int(seeded_data["admin_id"])),
    )
    assert response.status_code == 200
    assert len(response.json()) == 4
    assert "password_hash" not in response.json()[0]


@pytest.mark.asyncio
async def test_viewer_cannot_list_users(
    client: AsyncClient,
    seeded_data: dict[str, int | str],
) -> None:
    response = await client.get(
        "/api/v1/users",
        headers=authorization_header(int(seeded_data["viewer_id"])),
    )
    assert response.status_code == 403


@pytest.mark.asyncio
async def test_admin_can_create_user(
    client: AsyncClient,
    seeded_data: dict[str, int | str],
) -> None:
    headers = authorization_header(int(seeded_data["admin_id"]))
    roles_response = await client.get("/api/v1/roles", headers=headers)
    manager_role_id = next(
        role["id"]
        for role in roles_response.json()
        if role["name"] == "inventory_manager"
    )

    response = await client.post(
        "/api/v1/users",
        headers=headers,
        json={
            "email": "new-user@example.com",
            "password": "New-user-password-123",
            "role_id": manager_role_id,
        },
    )
    assert response.status_code == 201
    assert response.json()["email"] == "new-user@example.com"
    assert response.json()["role_id"] == manager_role_id
    assert "password" not in response.json()
    assert "password_hash" not in response.json()


@pytest.mark.asyncio
async def test_admin_cannot_modify_own_account(
    client: AsyncClient,
    seeded_data: dict[str, int | str],
) -> None:
    admin_id = int(seeded_data["admin_id"])
    response = await client.patch(
        f"/api/v1/users/{admin_id}",
        headers=authorization_header(admin_id),
        json={"is_active": False},
    )
    assert response.status_code == 409


@pytest.mark.asyncio
async def test_admin_can_deactivate_another_admin_when_one_remains(
    client: AsyncClient,
    seeded_data: dict[str, int | str],
    test_session_factory: async_sessionmaker[AsyncSession],
) -> None:
    async with test_session_factory() as session:
        role = await session.scalar(select(Role).where(Role.name == "admin"))
        assert role is not None
        second_admin = User(
            email="second-admin@example.com",
            password_hash="not-used-in-this-test",
            role_id=role.id,
        )
        session.add(second_admin)
        await session.commit()
        second_admin_id = second_admin.id

    response = await client.patch(
        f"/api/v1/users/{second_admin_id}",
        headers=authorization_header(int(seeded_data["admin_id"])),
        json={"is_active": False},
    )
    assert response.status_code == 200
    assert response.json()["is_active"] is False


@pytest.mark.asyncio
async def test_admin_can_create_and_delete_custom_role(
    client: AsyncClient,
    seeded_data: dict[str, int | str],
) -> None:
    headers = authorization_header(int(seeded_data["admin_id"]))
    create_response = await client.post(
        "/api/v1/roles",
        headers=headers,
        json={"name": "auditor", "description": "Read-only audit role."},
    )
    assert create_response.status_code == 201
    role_id = create_response.json()["id"]

    delete_response = await client.delete(f"/api/v1/roles/{role_id}", headers=headers)
    assert delete_response.status_code == 204


@pytest.mark.asyncio
async def test_system_role_cannot_be_deleted(
    client: AsyncClient,
    seeded_data: dict[str, int | str],
) -> None:
    headers = authorization_header(int(seeded_data["admin_id"]))
    roles_response = await client.get("/api/v1/roles", headers=headers)
    admin_role_id = next(
        role["id"] for role in roles_response.json() if role["name"] == "admin"
    )

    response = await client.delete(f"/api/v1/roles/{admin_role_id}", headers=headers)
    assert response.status_code == 409


@pytest.mark.asyncio
async def test_admin_can_assign_permissions_to_role(
    client: AsyncClient,
    seeded_data: dict[str, int | str],
) -> None:
    headers = authorization_header(int(seeded_data["admin_id"]))
    roles_response = await client.get("/api/v1/roles", headers=headers)
    viewer_role_id = next(
        role["id"] for role in roles_response.json() if role["name"] == "viewer"
    )
    permissions_response = await client.get("/api/v1/permissions", headers=headers)
    product_read_id = next(
        permission["id"]
        for permission in permissions_response.json()
        if permission["name"] == "products:read"
    )

    response = await client.put(
        f"/api/v1/roles/{viewer_role_id}/permissions",
        headers=headers,
        json={"permission_ids": [product_read_id]},
    )
    assert response.status_code == 200
    assert [item["name"] for item in response.json()["permissions"]] == [
        "products:read"
    ]


@pytest.mark.asyncio
async def test_admin_role_cannot_lose_management_permissions(
    client: AsyncClient,
    seeded_data: dict[str, int | str],
) -> None:
    headers = authorization_header(int(seeded_data["admin_id"]))
    roles_response = await client.get("/api/v1/roles", headers=headers)
    admin_role_id = next(
        role["id"] for role in roles_response.json() if role["name"] == "admin"
    )

    response = await client.put(
        f"/api/v1/roles/{admin_role_id}/permissions",
        headers=headers,
        json={"permission_ids": []},
    )
    assert response.status_code == 409
