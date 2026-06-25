import json
import logging
from typing import Optional

from fastapi import Request, Response
from itsdangerous import BadSignature, URLSafeSerializer

from core.config import settings

logger = logging.getLogger(__name__)

COOKIE_NAME = "_flash"

CATEGORIES = ("success", "error", "info", "warning")

_serializer = URLSafeSerializer(settings.SECRET_KEY)


def set_flash(response: Response, message: str, category: str = "info") -> None:
    """Sign *message* + *category* and store them in a short-lived cookie."""
    if category not in CATEGORIES:
        category = "info"
    payload = json.dumps({"message": message, "category": category})
    signed = _serializer.dumps(payload)
    response.set_cookie(
        key=COOKIE_NAME,
        value=signed,
        path="/",
        httponly=True,
        max_age=60,
    )


def get_flash(request: Request) -> Optional[dict]:
    """Read and unsign the flash cookie.

    Returns ``{'message': str, 'category': str}`` when a valid flash is
    present, otherwise ``None``.  The cookie is **not** deleted here — the
    caller must clear it via :func:`clear_flash` on the outgoing response.
    """
    raw = request.cookies.get(COOKIE_NAME)
    if raw is None:
        return None
    try:
        payload_str = _serializer.loads(raw)
        data = json.loads(payload_str)
        if isinstance(data, dict) and "message" in data and "category" in data:
            return {"message": data["message"], "category": data["category"]}
        return None
    except (BadSignature, json.JSONDecodeError):
        logger.debug("Invalid or tampered flash cookie — ignoring")
        return None


def clear_flash(response: Response) -> None:
    """Delete the flash cookie by expiring it immediately."""
    response.set_cookie(
        key=COOKIE_NAME,
        value="",
        path="/",
        httponly=True,
        max_age=0,
    )


async def flash_dependency(request: Request) -> Optional[dict]:
    """FastAPI dependency that extracts the current flash message.

    Inject into route handlers or template-context builders so the flash
    is available for rendering::

        @router.get("/")
        async def home(flash: dict | None = Depends(flash_dependency)):
            ...

    The caller is responsible for calling :func:`clear_flash` on the
    ``Response`` after consuming the flash so it does not persist across
    requests.
    """
    return get_flash(request)
