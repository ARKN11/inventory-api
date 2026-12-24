import hashlib
from datetime import UTC, datetime, timedelta

import pytest
from httpx import AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from inventory_api.models import RefreshToken, User
from inventory_api.services.token_service import create_access_token


@pytest.mark.asyncio
async def test_login_returns_access_and_refresh_tokens(
    client: AsyncClient,
    seeded_data: dict[str, int | str],
) -> None:
    response = await client.post(
        "/api/v1/auth/login",
        json={
            "email": "manager@example.com",
            "password": seeded_data["manager_password"],
        },
    )

    assert response.status_code == 200
    payload = response.json()
    assert payload["token_type"] == "bearer"
    assert payload["access_token"]
    assert payload["refresh_token"]


@pytest.mark.asyncio
async def test_login_rejects_invalid_password(
    client: AsyncClient,
    seeded_data: dict[str, int | str],
) -> None:
    response = await client.post(
        "/api/v1/auth/login",
        json={
            "email": "manager@example.com",
            "password": "Wrong-password-123",
        },
    )
    assert response.status_code == 401


@pytest.mark.asyncio
async def test_login_rejects_unknown_email(client: AsyncClient) -> None:
    response = await client.post(
        "/api/v1/auth/login",
        json={"email": "unknown@example.com", "password": "Unknown-password-123"},
    )
    assert response.status_code == 401


@pytest.mark.asyncio
async def test_login_rejects_inactive_user(
    client: AsyncClient,
    seeded_data: dict[str, int | str],
) -> None:
    response = await client.post(
        "/api/v1/auth/login",
        json={
            "email": "inactive@example.com",
            "password": seeded_data["inactive_password"],
        },
    )
    assert response.status_code == 401


@pytest.mark.asyncio
async def test_login_validates_request_body(client: AsyncClient) -> None:
    response = await client.post(
        "/api/v1/auth/login",
        json={"email": "not-an-email", "password": "short"},
    )
    assert response.status_code == 422


@pytest.mark.asyncio
async def test_refresh_rotates_refresh_token(
    client: AsyncClient,
    seeded_data: dict[str, int | str],
) -> None:
    login_response = await client.post(
        "/api/v1/auth/login",
        json={
            "email": "manager@example.com",
            "password": seeded_data["manager_password"],
        },
    )
    old_refresh_token = login_response.json()["refresh_token"]

    refresh_response = await client.post(
        "/api/v1/auth/refresh",
        json={"refresh_token": old_refresh_token},
    )

    assert refresh_response.status_code == 200
    new_tokens = refresh_response.json()
    assert new_tokens["access_token"]
    assert new_tokens["refresh_token"] != old_refresh_token


@pytest.mark.asyncio
async def test_refresh_rejects_expired_token(
    client: AsyncClient,
    seeded_data: dict[str, int | str],
    test_session_factory: async_sessionmaker[AsyncSession],
) -> None:
    login_response = await client.post(
        "/api/v1/auth/login",
        json={
            "email": "manager@example.com",
            "password": seeded_data["manager_password"],
        },
    )
    raw_token = login_response.json()["refresh_token"]
    token_hash = hashlib.sha256(raw_token.encode()).hexdigest()

    async with test_session_factory() as session:
        refresh_token = await session.scalar(
            select(RefreshToken).where(RefreshToken.token_hash == token_hash)
        )
        assert refresh_token is not None
        refresh_token.expires_at = datetime.now(UTC) - timedelta(seconds=1)
        await session.commit()

    response = await client.post(
        "/api/v1/auth/refresh",
        json={"refresh_token": raw_token},
    )
    assert response.status_code == 401


@pytest.mark.asyncio
async def test_refresh_rejects_inactive_user(
    client: AsyncClient,
    seeded_data: dict[str, int | str],
    test_session_factory: async_sessionmaker[AsyncSession],
) -> None:
    login_response = await client.post(
        "/api/v1/auth/login",
        json={
            "email": "manager@example.com",
            "password": seeded_data["manager_password"],
        },
    )
    raw_token = login_response.json()["refresh_token"]

    async with test_session_factory() as session:
        user = await session.get(User, int(seeded_data["manager_id"]))
        assert user is not None
        user.is_active = False
        await session.commit()

    response = await client.post(
        "/api/v1/auth/refresh",
        json={"refresh_token": raw_token},
    )
    assert response.status_code == 401

    token_hash = hashlib.sha256(raw_token.encode()).hexdigest()
    async with test_session_factory() as session:
        stored_token = await session.scalar(
            select(RefreshToken).where(RefreshToken.token_hash == token_hash)
        )
        assert stored_token is not None
        assert stored_token.revoked_at is not None


@pytest.mark.asyncio
async def test_reusing_rotated_refresh_token_revokes_token_family(
    client: AsyncClient,
    seeded_data: dict[str, int | str],
) -> None:
    login_response = await client.post(
        "/api/v1/auth/login",
        json={
            "email": "manager@example.com",
            "password": seeded_data["manager_password"],
        },
    )
    original_refresh_token = login_response.json()["refresh_token"]

    rotation_response = await client.post(
        "/api/v1/auth/refresh",
        json={"refresh_token": original_refresh_token},
    )
    assert rotation_response.status_code == 200
    replacement_refresh_token = rotation_response.json()["refresh_token"]

    reuse_response = await client.post(
        "/api/v1/auth/refresh",
        json={"refresh_token": original_refresh_token},
    )
    assert reuse_response.status_code == 401

    replacement_response = await client.post(
        "/api/v1/auth/refresh",
        json={"refresh_token": replacement_refresh_token},
    )
    assert replacement_response.status_code == 401


@pytest.mark.asyncio
async def test_logout_revokes_refresh_token(
    client: AsyncClient,
    seeded_data: dict[str, int | str],
) -> None:
    login_response = await client.post(
        "/api/v1/auth/login",
        json={
            "email": "manager@example.com",
            "password": seeded_data["manager_password"],
        },
    )
    refresh_token = login_response.json()["refresh_token"]

    logout_response = await client.post(
        "/api/v1/auth/logout",
        json={"refresh_token": refresh_token},
    )
    assert logout_response.status_code == 204
    assert logout_response.content == b""

    refresh_response = await client.post(
        "/api/v1/auth/refresh",
        json={"refresh_token": refresh_token},
    )
    assert refresh_response.status_code == 401


@pytest.mark.asyncio
async def test_logout_rejects_unknown_refresh_token(client: AsyncClient) -> None:
    response = await client.post(
        "/api/v1/auth/logout",
        json={"refresh_token": "unknown-refresh-token"},
    )
    assert response.status_code == 401


@pytest.mark.asyncio
async def test_refresh_rejects_invalid_request_body(client: AsyncClient) -> None:
    response = await client.post("/api/v1/auth/refresh", json={})
    assert response.status_code == 422


@pytest.mark.asyncio
async def test_refresh_token_is_stored_as_a_hash(
    client: AsyncClient,
    seeded_data: dict[str, int | str],
    test_session_factory: async_sessionmaker[AsyncSession],
) -> None:
    login_response = await client.post(
        "/api/v1/auth/login",
        json={
            "email": "manager@example.com",
            "password": seeded_data["manager_password"],
        },
    )
    raw_token = login_response.json()["refresh_token"]
    expected_hash = hashlib.sha256(raw_token.encode()).hexdigest()

    async with test_session_factory() as session:
        stored_token = await session.scalar(
            select(RefreshToken).where(RefreshToken.token_hash == expected_hash)
        )

    assert stored_token is not None
    assert stored_token.token_hash == expected_hash
    assert stored_token.token_hash != raw_token


@pytest.mark.asyncio
async def test_access_token_can_authenticate_after_login(
    client: AsyncClient,
    seeded_data: dict[str, int | str],
) -> None:
    login_response = await client.post(
        "/api/v1/auth/login",
        json={
            "email": "manager@example.com",
            "password": seeded_data["manager_password"],
        },
    )
    access_token = login_response.json()["access_token"]

    response = await client.get(
        "/api/v1/products",
        headers={"Authorization": f"Bearer {access_token}"},
    )
    assert response.status_code == 200


@pytest.mark.asyncio
async def test_access_token_for_inactive_user_is_rejected(
    client: AsyncClient,
    seeded_data: dict[str, int | str],
) -> None:
    access_token = create_access_token(int(seeded_data["inactive_user_id"]))
    response = await client.get(
        "/api/v1/products",
        headers={"Authorization": f"Bearer {access_token}"},
    )
    assert response.status_code == 401
