"""Profile routes for FlavorVault — view, edit profile, change password."""

import logging
from pathlib import Path
from typing import Optional

from fastapi import APIRouter, Depends, Form, Request
from fastapi.responses import RedirectResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session

from core.database import get_db
from core.flash import clear_flash, get_flash, set_flash
from core.security import get_current_user
from models.user import User
from services.favorite_service import list_favorites
from services.recipe_service import get_user_recipes
from services.user_service import change_password, edit_profile

logger = logging.getLogger(__name__)

_TEMPLATES_DIR = Path(__file__).resolve().parent.parent / "templates"
templates = Jinja2Templates(directory=str(_TEMPLATES_DIR))

router = APIRouter(tags=["profile"])


# ---------------------------------------------------------------------------
# GET /profile
# ---------------------------------------------------------------------------
@router.get("/profile")
def profile_page(
    request: Request,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Display the authenticated user's profile with recipes and favorites."""
    recipes, recipe_count = get_user_recipes(db, user.id)
    favorites, _fav_total = list_favorites(db, user.id)
    review_count = len(user.reviews) if user.reviews else 0

    flash = get_flash(request)
    response = templates.TemplateResponse(
        request,
        "profile.html",
        context={
            "user": user,
            "flash": flash,
            "recipes": recipes,
            "favorites": favorites,
            "recipe_count": recipe_count,
            "review_count": review_count,
        },
    )
    if flash is not None:
        clear_flash(response)
    return response


# ---------------------------------------------------------------------------
# GET /profile/edit
# ---------------------------------------------------------------------------
@router.get("/profile/edit")
def profile_edit_page(
    request: Request,
    user: User = Depends(get_current_user),
):
    """Show the profile-edit form."""
    flash = get_flash(request)
    response = templates.TemplateResponse(
        request,
        "profile_edit.html",
        context={"user": user, "flash": flash, "errors": {}},
    )
    if flash is not None:
        clear_flash(response)
    return response


# ---------------------------------------------------------------------------
# POST /profile/edit
# ---------------------------------------------------------------------------
@router.post("/profile/edit")
def profile_edit_submit(
    request: Request,
    display_name: str = Form(""),
    email: str = Form(""),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Validate and update the user's display name and email."""
    updated_user, errors = edit_profile(
        db,
        user_id=user.id,
        display_name=display_name,
        email=email,
    )

    if errors:
        flash = get_flash(request)
        response = templates.TemplateResponse(
            request,
            "profile_edit.html",
            context={
                "user": user,
                "flash": flash,
                "errors": errors,
                "display_name": display_name,
                "email": email,
            },
        )
        if flash is not None:
            clear_flash(response)
        return response

    redirect = RedirectResponse(url="/profile", status_code=303)
    set_flash(redirect, "Profile updated successfully.", "success")
    return redirect


# ---------------------------------------------------------------------------
# GET /profile/change-password
# ---------------------------------------------------------------------------
@router.get("/profile/change-password")
def change_password_page(
    request: Request,
    user: User = Depends(get_current_user),
):
    """Show the change-password form."""
    flash = get_flash(request)
    response = templates.TemplateResponse(
        request,
        "change_password.html",
        context={"user": user, "flash": flash, "errors": {}},
    )
    if flash is not None:
        clear_flash(response)
    return response


# ---------------------------------------------------------------------------
# POST /profile/change-password
# ---------------------------------------------------------------------------
@router.post("/profile/change-password")
def change_password_submit(
    request: Request,
    old_password: str = Form(""),
    new_password: str = Form(""),
    confirm_password: str = Form(""),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Validate and change the user's password."""
    errors = change_password(
        db,
        user_id=user.id,
        old_password=old_password,
        new_password=new_password,
        confirm_password=confirm_password,
    )

    if errors is not None:
        flash = get_flash(request)
        response = templates.TemplateResponse(
            request,
            "change_password.html",
            context={
                "user": user,
                "flash": flash,
                "errors": errors,
            },
        )
        if flash is not None:
            clear_flash(response)
        return response

    redirect = RedirectResponse(url="/profile", status_code=303)
    set_flash(redirect, "Password changed successfully.", "success")
    return redirect
