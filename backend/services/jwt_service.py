"""JWT encoding / decoding service for FlavorVault."""

from datetime import datetime, timedelta, timezone

from jose import JWTError, jwt

from core.config import settings


def encode_jwt(user_id: int, is_admin: bool) -> str:
    """Create a signed JWT with *sub*, *is_admin*, and *exp* claims."""
    expire = datetime.now(tz=timezone.utc) + timedelta(
        minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES,
    )
    payload: dict = {
        "sub": str(user_id),
        "is_admin": is_admin,
        "exp": expire,
    }
    return jwt.encode(payload, settings.SECRET_KEY, algorithm=settings.ALGORITHM)


def decode_jwt(token: str) -> dict | None:
    """Decode and verify a JWT.  Returns the payload dict or ``None`` on any error."""
    try:
        payload: dict = jwt.decode(
            token,
            settings.SECRET_KEY,
            algorithms=[settings.ALGORITHM],
        )
        return payload
    except JWTError:
        return None
