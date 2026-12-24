from typing import Literal

from pydantic import BaseModel, SecretStr


class RefreshTokenRequest(BaseModel):
    refresh_token: SecretStr


class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: Literal["bearer"] = "bearer"
