from datetime import UTC, datetime

from sqlalchemy.ext.asyncio import AsyncSession

from inventory_api.repositories.user_repository import UserRepository
from inventory_api.schemas.token import TokenResponse
from inventory_api.schemas.user import UserLogin, UserResponse
from inventory_api.services.password_service import verify_password
from inventory_api.services.refresh_token_service import RefreshTokenService
from inventory_api.services.token_service import create_access_token


class AuthenticationError(Exception):
    pass


class AuthService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.user_repository = UserRepository(session)
        self.refresh_token_service = RefreshTokenService(session)

    async def authenticate(
        self,
        credentials: UserLogin,
    ) -> UserResponse:
        email = str(credentials.email)

        user = await self.user_repository.get_by_email(email)

        if user is None:
            raise AuthenticationError("Invalid email or password.")

        is_password_valid = verify_password(
            credentials.password.get_secret_value(),
            user.password_hash,
        )

        if not is_password_valid or not user.is_active:
            raise AuthenticationError("Invalid email or password.")

        return UserResponse.model_validate(user)

    async def login(self, credentials: UserLogin) -> TokenResponse:
        user = await self.authenticate(credentials)

        refresh_token, _ = await self.refresh_token_service.create(user.id)

        response = TokenResponse(
            access_token=create_access_token(user.id),
            refresh_token=refresh_token,
        )

        await self.session.commit()

        return response

    async def refresh(self, raw_token: str) -> TokenResponse:
        rotated = await self.refresh_token_service.rotate(raw_token)

        if rotated is None:
            raise AuthenticationError("Invalid refresh token.")

        new_refresh_token, refresh_token_record = rotated

        return TokenResponse(
            access_token=create_access_token(refresh_token_record.user_id),
            refresh_token=new_refresh_token,
        )

    async def logout(self, raw_token: str) -> None:
        refresh_token = await self.refresh_token_service.get_valid_token(raw_token)

        if refresh_token is None:
            raise AuthenticationError("Invalid refresh token.")

        await self.refresh_token_service.repository.revoke(
            refresh_token,
            revoked_at=datetime.now(UTC),
        )

        await self.session.commit()
