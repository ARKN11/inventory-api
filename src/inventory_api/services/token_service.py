from datetime import UTC, datetime, timedelta
from typing import Any
from uuid import uuid4

import jwt
from jwt.exceptions import InvalidTokenError

from inventory_api.config import settings


def create_access_token(user_id: int) -> str:
    now = datetime.now(UTC)

    payload: dict[str, Any] = {
        "sub": str(user_id),
        "iat": now,
        "exp": now + timedelta(minutes=settings.access_token_expire_minutes),
        "jti": str(uuid4()),
        "type": "access",
    }

    return jwt.encode(
        payload,
        settings.jwt_secret_key.get_secret_value(),
        algorithm=settings.jwt_algorithm,
    )


def decode_access_token(token: str) -> dict[str, Any]:
    payload = jwt.decode(
        token,
        settings.jwt_secret_key.get_secret_value(),
        algorithms=[settings.jwt_algorithm],
        options={
            "require": ["sub", "exp", "iat", "jti", "type"],
        },
    )

    subject = payload["sub"]
    token_id = payload["jti"]

    if not isinstance(subject, str) or not subject.isdigit():
        raise InvalidTokenError("Invalid token subject.")

    if int(subject) <= 0:
        raise InvalidTokenError("Invalid token subject.")

    if not isinstance(token_id, str) or not token_id:
        raise InvalidTokenError("Invalid token ID.")

    if payload["type"] != "access":
        raise InvalidTokenError("Invalid token type.")

    return payload
