from sqlalchemy.ext.asyncio import AsyncSession

from inventory_api.repositories.user_repository import UserRepository
from inventory_api.schemas.user import UserCreate, UserResponse
from inventory_api.services.password_service import hash_password


class UserService:
    def __init__(self, session: AsyncSession) -> None:
        self.repository = UserRepository(session)
        self.session = session

    async def create_user(
        self,
        user_data: UserCreate,
    ) -> UserResponse:
        async with self.session.begin():
            existing_user = await self.repository.get_by_email(str(user_data.email))

            if existing_user is not None:
                raise ValueError("A user with this email already exists.")

            role = await self.repository.get_role_by_id(user_data.role_id)

            if role is None:
                raise ValueError("Role not found.")

            password_hash = hash_password(user_data.password.get_secret_value())

            user = await self.repository.create(
                email=str(user_data.email),
                password_hash=password_hash,
                role_id=role.id,
            )

            result = UserResponse.model_validate(user)

        return result
