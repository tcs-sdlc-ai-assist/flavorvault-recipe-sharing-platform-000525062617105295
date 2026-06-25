"""Authentication routes for FlavorVault — register, login, logout."""

import logging
from pathlib import Path
from typing import Optional

from fastapi import APIRouter, Depends, Form, Request
from fastapi.responses import RedirectResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session

from core.database import get_db
from core.flash import clear_flash, get_flash, set_flash
from core.security import optional_current_user
from models.user import User
from services.jwt_service import encode_jwt
from services.user_service import login_user, register_user

logger = logging.getLogger(__name__)

_TEMPLATES_DIR = Path(__file__).resolve().parent.parent / "templates"
templates = Jinja2Templates(directory=str(_TEMPLATES_DIR))

router = APIRouter(tags=["auth"])


# ---------------------------------------------------------------------------
# GET /register
# ---------------------------------------------------------------------------
@router.get("/register")
def register_page(
    request: Request,
    user: Optional[User] = Depends(optional_current_user),
):
    """Show the registration form, or redirect if already logged in."""
    if user is not None:
        return RedirectResponse(url="/recipes", status_code=303)

    flash = get_flash(request)
    response = templates.TemplateResponse(
        request,
        "register.html",
        context={"user": user, "flash": flash, "errors": {}},
    )
    if flash is not None:
        clear_flash(response)
    return response


# ---------------------------------------------------------------------------
# POST /register
# ---------------------------------------------------------------------------
@router.post("/register")
def register_submit(
    request: Request,
    display_name: str = Form(""),
    email: str = Form(""),
    username: str = Form(""),
    password: str = Form(""),
    confirm_password: str = Form(""),
    db: Session = Depends(get_db),
    user: Optional[User] = Depends(optional_current_user),
):
    """Validate and create a new user account."""
    if user is not None:
        return RedirectResponse(url="/recipes", status_code=303)

    new_user, errors = register_user(
        db,
        display_name=display_name,
        email=email,
        username=username,
        password=password,
        confirm_password=confirm_password,
    )

    if errors:
        flash = get_flash(request)
        response = templates.TemplateResponse(
            request,
            "register.html",
            context={
                "user": None,
                "flash": flash,
                "errors": errors,
                "display_name": display_name,
                "email": email,
                "username": username,
            },
        )
        if flash is not None:
            clear_flash(response)
        return response

    redirect = RedirectResponse(url="/login", status_code=303)
    set_flash(redirect, "Registration successful! Please log in.", "success")
    return redirect


# ---------------------------------------------------------------------------
# GET /login
# ---------------------------------------------------------------------------
@router.get("/login")
def login_page(
    request: Request,
    user: Optional[User] = Depends(optional_current_user),
):
    """Show the login form, or redirect if already logged in."""
    if user is not None:
        return RedirectResponse(url="/recipes", status_code=303)

    flash = get_flash(request)
    response = templates.TemplateResponse(
        request,
        "login.html",
        context={"user": user, "flash": flash, "errors": {}},
    )
    if flash is not None:
        clear_flash(response)
    return response


# ---------------------------------------------------------------------------
# POST /login
# ---------------------------------------------------------------------------
@router.post("/login")
def login_submit(
    request: Request,
    username: str = Form(""),
    password: str = Form(""),
    db: Session = Depends(get_db),
    user: Optional[User] = Depends(optional_current_user),
):
    """Authenticate the user and set the JWT cookie."""
    if user is not None:
        return RedirectResponse(url="/recipes", status_code=303)

    authenticated_user = login_user(db, username=username, password=password)

    if authenticated_user is None:
        flash = get_flash(request)
        response = templates.TemplateResponse(
            request,
            "login.html",
            context={
                "user": None,
                "flash": flash,
                "errors": {"login": "Invalid username or password."},
                "username": username,
            },
        )
        if flash is not None:
            clear_flash(response)
        return response

    token = encode_jwt(authenticated_user.id, authenticated_user.is_admin)

    redirect = RedirectResponse(url="/recipes", status_code=303)
    redirect.set_cookie(
        key="access_token",
        value=token,
        httponly=True,
        samesite="lax",
    )
    set_flash(redirect, "Welcome back!", "success")
    return redirect


# ---------------------------------------------------------------------------
# POST /logout
# ---------------------------------------------------------------------------
@router.post("/logout")
def logout(request: Request):
    """Clear the auth cookie and redirect to login."""
    redirect = RedirectResponse(url="/login", status_code=303)
    redirect.delete_cookie(key="access_token")
    set_flash(redirect, "You have been logged out.", "info")
    return redirect
