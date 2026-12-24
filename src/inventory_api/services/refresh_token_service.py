import hashlib
import secrets
from datetime import UTC, datetime, timedelta

from sqlalchemy.ext.asyncio import AsyncSession

from inventory_api.config import settings
from inventory_api.models import RefreshToken
from inventory_api.repositories.refresh_token_repository import (
    RefreshTokenRepository,
)
from inventory_api.repositories.user_repository import UserRepository


class RefreshTokenService:
    def __init__(self, session: AsyncSession) -> None:
        self.repository = RefreshTokenRepository(session)
        self.user_repository = UserRepository(session)
        self._session = session

    @property
    def session(self) -> AsyncSession:
        return self._session

    @staticmethod
    def _hash_token(token: str) -> str:
        return hashlib.sha256(token.encode()).hexdigest()

    async def create(self, user_id: int) -> tuple[str, RefreshToken]:
        raw_token = secrets.token_urlsafe(64)
        token_hash = self._hash_token(raw_token)
        expires_at = datetime.now(UTC) + timedelta(
            days=settings.refresh_token_expire_days
        )
        refresh_token = await self.repository.create(
            user_id=user_id,
            token_hash=token_hash,
            expires_at=expires_at,
        )
        return raw_token, refresh_token

    async def get_valid_token(self, raw_token: str) -> RefreshToken | None:
        token_hash = self._hash_token(raw_token)
        refresh_token = await self.repository.get_by_hash(token_hash)
        if refresh_token is None:
            return None
        now = datetime.now(UTC)
        if refresh_token.revoked_at is not None or refresh_token.expires_at <= now:
            return None
        return refresh_token

    async def rotate(
        self,
        raw_token: str,
    ) -> tuple[str, RefreshToken] | None:
        token_hash = self._hash_token(raw_token)
        now = datetime.now(UTC)

        async with self.session.begin():
            candidate = await self.repository.get_by_hash(token_hash)
            if candidate is None:
                return None

            # Lock the owning user first so refresh/logout operations for all of
            # that user's sessions are serialized in a consistent lock order.
            user = await self.user_repository.get_by_id(
                candidate.user_id,
                for_update=True,
            )
            if user is None:
                return None

            refresh_token = await self.repository.get_by_hash(
                token_hash,
                for_update=True,
            )
            if refresh_token is None:
                return None

            if refresh_token.revoked_at is not None:
                if refresh_token.replaced_by_id is not None:
                    await self.repository.revoke_all_for_user(
                        user_id=refresh_token.user_id,
                        revoked_at=now,
                    )
                return None

            if refresh_token.expires_at <= now:
                return None

            if not user.is_active:
                await self.repository.revoke_all_for_user(
                    user_id=user.id,
                    revoked_at=now,
                )
                return None

            new_raw_token, new_refresh_token = await self.create(user.id)
            await self.repository.revoke(
                refresh_token,
                revoked_at=now,
                replaced_by_id=new_refresh_token.id,
            )

        return new_raw_token, new_refresh_token

    async def revoke(self, raw_token: str) -> bool:
        token_hash = self._hash_token(raw_token)
        now = datetime.now(UTC)

        async with self.session.begin():
            candidate = await self.repository.get_by_hash(token_hash)
            if candidate is None:
                return False

            user = await self.user_repository.get_by_id(
                candidate.user_id,
                for_update=True,
            )
            if user is None:
                return False

            refresh_token = await self.repository.get_by_hash(
                token_hash,
                for_update=True,
            )
            if refresh_token is None:
                return False

            if refresh_token.revoked_at is not None:
                if refresh_token.replaced_by_id is not None:
                    await self.repository.revoke_all_for_user(
                        user_id=refresh_token.user_id,
                        revoked_at=now,
                    )
                return False

            await self.repository.revoke(refresh_token, revoked_at=now)

        return True
