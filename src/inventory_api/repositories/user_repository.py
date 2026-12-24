from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from inventory_api.models import Role, User


class UserRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def get_by_email(self, email: str) -> User | None:
        statement = select(User).where(User.email == email)
        result = await self.session.execute(statement)
        return result.scalar_one_or_none()

    async def get_role_by_id(self, role_id: int) -> Role | None:
        statement = select(Role).where(Role.id == role_id)
        result = await self.session.execute(statement)
        return result.scalar_one_or_none()

    async def create(
        self,
        email: str,
        password_hash: str,
        role_id: int,
    ) -> User:
        user = User(
            email=email,
            password_hash=password_hash,
            role_id=role_id,
        )
        self.session.add(user)
        await self.session.flush()
        return user

    async def get_by_id(
        self,
        user_id: int,
        *,
        for_update: bool = False,
    ) -> User | None:
        statement = (
            select(User)
            .options(selectinload(User.role).selectinload(Role.permissions))
            .where(User.id == user_id)
        )
        if for_update:
            statement = statement.with_for_update()
        result = await self.session.execute(statement)
        return result.scalar_one_or_none()
