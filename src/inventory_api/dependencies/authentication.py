from typing import Annotated

from fastapi import Depends, HTTPException, status
from fastapi.security import (
    HTTPAuthorizationCredentials,
    HTTPBearer,
)
from jwt.exceptions import InvalidTokenError

from inventory_api.database.connection import SessionFactory
from inventory_api.models import User
from inventory_api.repositories.user_repository import UserRepository
from inventory_api.services.token_service import decode_access_token

bearer_scheme = HTTPBearer(auto_error=False)


async def get_current_user(
    credentials: Annotated[
        HTTPAuthorizationCredentials | None,
        Depends(bearer_scheme),
    ],
) -> User:
    unauthorized = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials.",
        headers={"WWW-Authenticate": "Bearer"},
    )

    if credentials is None:
        raise unauthorized

    try:
        payload = decode_access_token(credentials.credentials)
        subject = payload["sub"]

        if not isinstance(subject, str):
            raise unauthorized

        user_id = int(subject)

    except (InvalidTokenError, KeyError, TypeError, ValueError):
        raise unauthorized from None

    if user_id <= 0:
        raise unauthorized

    async with SessionFactory() as session:
        repository = UserRepository(session)
        user = await repository.get_by_id(user_id)

        if user is None or not user.is_active:
            raise unauthorized

    return user


CurrentUser = Annotated[User, Depends(get_current_user)]
