"""Admin router for FlavorVault – dashboard, tag/user/review management."""

import logging
from pathlib import Path

from fastapi import APIRouter, Depends, Form, Request
from fastapi.responses import RedirectResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session
from starlette.responses import Response as StarletteResponse

from core.database import get_db
from core.flash import clear_flash, get_flash, set_flash
from core.security import get_current_user
from models.user import User
from services.admin_service import (
    create_tag,
    delete_tag,
    delete_user,
    edit_tag,
    get_dashboard_stats,
    get_recent_reviews,
    list_tags,
    list_users,
)
from services.review_service import delete_review

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Templates
# ---------------------------------------------------------------------------
_TEMPLATES_DIR = Path(__file__).resolve().parent.parent / "templates"
templates = Jinja2Templates(directory=str(_TEMPLATES_DIR))

# ---------------------------------------------------------------------------
# Router – NO prefix here; prefix is set in main.py via include_router
# ---------------------------------------------------------------------------
router = APIRouter(tags=["admin"])


# ---------------------------------------------------------------------------
# Admin redirect exception + handler
# ---------------------------------------------------------------------------
class _AdminRedirectException(Exception):
    """Internal exception used to trigger a redirect from a dependency."""

    def __init__(self, response: RedirectResponse) -> None:
        self.response = response


async def admin_redirect_handler(
    request: Request,
    exc: _AdminRedirectException,
) -> StarletteResponse:
    """Exception handler that returns the redirect response.

    Must be registered on the FastAPI app in ``main.py``::

        from routers.admin import _AdminRedirectException, admin_redirect_handler
        app.add_exception_handler(_AdminRedirectException, admin_redirect_handler)
    """
    return exc.response


# ---------------------------------------------------------------------------
# Admin guard dependency
# ---------------------------------------------------------------------------
def require_admin(
    request: Request,
    current_user: User = Depends(get_current_user),
) -> User:
    """Ensure the current user is an admin.

    If the user is not an admin, redirect to ``/recipes`` with a flash error.
    This dependency is used on every admin route.
    """
    if not current_user.is_admin:
        response = RedirectResponse(url="/recipes", status_code=303)
        set_flash(response, "You do not have permission to access the admin area.", "error")
        raise _AdminRedirectException(response)
    return current_user


# ---------------------------------------------------------------------------
# Dashboard
# ---------------------------------------------------------------------------
@router.get("/admin/dashboard")
def admin_dashboard(
    request: Request,
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> StarletteResponse:
    """Render the admin dashboard with stats, reviews, tags, and users."""
    stats = get_dashboard_stats(db)
    reviews = get_recent_reviews(db)
    tags = list_tags(db)
    users, _users_total = list_users(db)
    flash = get_flash(request)

    response = templates.TemplateResponse(
        request,
        "admin_dashboard.html",
        context={
            "stats": stats,
            "reviews": reviews,
            "tags": tags,
            "users": users,
            "user": current_user,
            "flash": flash,
        },
    )
    if flash is not None:
        clear_flash(response)
    return response


# ---------------------------------------------------------------------------
# Review deletion (admin)
# ---------------------------------------------------------------------------
@router.post("/admin/reviews/{review_id}/delete")
def admin_delete_review(
    review_id: int,
    request: Request,
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> RedirectResponse:
    """Delete a review as admin and redirect back to the dashboard."""
    deleted = delete_review(db, review_id, user_id=current_user.id, is_admin=True)
    response = RedirectResponse(url="/admin/dashboard", status_code=303)
    if deleted:
        set_flash(response, "Review deleted successfully.", "success")
    else:
        set_flash(response, "Review not found or could not be deleted.", "error")
    return response


# ---------------------------------------------------------------------------
# Tag management
# ---------------------------------------------------------------------------
@router.post("/admin/tags")
def admin_create_tag(
    request: Request,
    name: str = Form(...),
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> RedirectResponse:
    """Create a new tag and redirect back to the dashboard."""
    tag, error = create_tag(db, name)
    response = RedirectResponse(url="/admin/dashboard", status_code=303)
    if error is not None:
        set_flash(response, error, "error")
    else:
        set_flash(response, f"Tag '{tag.name}' created successfully.", "success")
    return response


@router.post("/admin/tags/{tag_id}/edit")
def admin_edit_tag(
    tag_id: int,
    request: Request,
    name: str = Form(...),
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> RedirectResponse:
    """Rename an existing tag and redirect back to the dashboard."""
    tag, error = edit_tag(db, tag_id, name)
    response = RedirectResponse(url="/admin/dashboard", status_code=303)
    if error is not None:
        set_flash(response, error, "error")
    else:
        set_flash(response, f"Tag renamed to '{tag.name}' successfully.", "success")
    return response


@router.post("/admin/tags/{tag_id}/delete")
def admin_delete_tag(
    tag_id: int,
    request: Request,
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> RedirectResponse:
    """Delete a tag and redirect back to the dashboard."""
    deleted = delete_tag(db, tag_id)
    response = RedirectResponse(url="/admin/dashboard", status_code=303)
    if deleted:
        set_flash(response, "Tag deleted successfully.", "success")
    else:
        set_flash(response, "Tag not found or could not be deleted.", "error")
    return response


# ---------------------------------------------------------------------------
# User management
# ---------------------------------------------------------------------------
@router.post("/admin/users/{user_id}/delete")
def admin_delete_user(
    user_id: int,
    request: Request,
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> RedirectResponse:
    """Delete a user account and redirect back to the dashboard."""
    success, error = delete_user(db, user_id, acting_admin_id=current_user.id)
    response = RedirectResponse(url="/admin/dashboard", status_code=303)
    if success:
        set_flash(response, "User deleted successfully.", "success")
    else:
        set_flash(response, error or "User could not be deleted.", "error")
    return response
