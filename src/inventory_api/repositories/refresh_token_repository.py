from datetime import datetime

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from inventory_api.models import RefreshToken


class RefreshTokenRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def get_by_hash(
        self,
        token_hash: str,
        *,
        for_update: bool = False,
    ) -> RefreshToken | None:
        statement = select(RefreshToken).where(RefreshToken.token_hash == token_hash)

        if for_update:
            statement = statement.with_for_update()

        result = await self.session.execute(statement)

        return result.scalar_one_or_none()

    async def create(
        self,
        user_id: int,
        token_hash: str,
        expires_at: datetime,
    ) -> RefreshToken:
        refresh_token = RefreshToken(
            user_id=user_id,
            token_hash=token_hash,
            expires_at=expires_at,
        )

        self.session.add(refresh_token)
        await self.session.flush()

        return refresh_token

    async def revoke(
        self,
        refresh_token: RefreshToken,
        revoked_at: datetime,
        replaced_by_id: int | None = None,
    ) -> None:
        refresh_token.revoked_at = revoked_at
        refresh_token.replaced_by_id = replaced_by_id

        await self.session.flush()

    async def revoke_all_for_user(
        self,
        user_id: int,
        revoked_at: datetime,
    ) -> None:
        statement = (
            select(RefreshToken)
            .where(
                RefreshToken.user_id == user_id,
                RefreshToken.revoked_at.is_(None),
            )
            .with_for_update()
        )

        result = await self.session.execute(statement)
        refresh_tokens = result.scalars().all()

        for refresh_token in refresh_tokens:
            refresh_token.revoked_at = revoked_at

        await self.session.flush()
