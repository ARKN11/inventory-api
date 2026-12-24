from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from inventory_api.database.connection import get_session
from inventory_api.schemas.token import RefreshTokenRequest, TokenResponse
from inventory_api.schemas.user import UserLogin
from inventory_api.services.auth_service import (
    AuthenticationError,
    AuthService,
)

router = APIRouter(prefix="/auth", tags=["Authentication"])

SessionDep = Annotated[AsyncSession, Depends(get_session)]


@router.post("/login", response_model=TokenResponse)
async def login(
    credentials: UserLogin,
    session: SessionDep,
) -> TokenResponse:
    service = AuthService(session)

    try:
        return await service.login(credentials)
    except AuthenticationError as error:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password.",
            headers={"WWW-Authenticate": "Bearer"},
        ) from error


@router.post("/refresh", response_model=TokenResponse)
async def refresh(
    request: RefreshTokenRequest,
    session: SessionDep,
) -> TokenResponse:
    service = AuthService(session)

    try:
        return await service.refresh(request.refresh_token.get_secret_value())
    except AuthenticationError as error:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid refresh token.",
        ) from error


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
async def logout(
    request: RefreshTokenRequest,
    session: SessionDep,
) -> None:
    service = AuthService(session)

    try:
        await service.logout(request.refresh_token.get_secret_value())
    except AuthenticationError as error:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid refresh token.",
        ) from error
