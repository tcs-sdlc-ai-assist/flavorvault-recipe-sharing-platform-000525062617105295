"""User-related business-logic helpers for FlavorVault."""

import logging
import re

from sqlalchemy.orm import Session

from core.security import hash_password, verify_password
from models.user import User

logger = logging.getLogger(__name__)

# Simple email regex — intentionally lenient; real validation happens at the
# mail-server level.
_EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def register_user(
    db: Session,
    display_name: str,
    email: str,
    username: str,
    password: str,
    confirm_password: str,
) -> tuple[User | None, dict[str, str]]:
    """Validate inputs, create a new :class:`User`, and return ``(user, {})``.

    On validation failure returns ``(None, errors_dict)`` where keys are field
    names and values are human-readable messages.
    """
    errors: dict[str, str] = {}

    # --- field-level validation -------------------------------------------
    if not display_name or not display_name.strip():
        errors["display_name"] = "Display name is required."

    if not email or not email.strip():
        errors["email"] = "Email is required."
    elif not _EMAIL_RE.match(email.strip()):
        errors["email"] = "Invalid email address."

    if not username or not username.strip():
        errors["username"] = "Username is required."

    if not password:
        errors["password"] = "Password is required."
    elif len(password) < 6:
        errors["password"] = "Password must be at least 6 characters."

    if password != confirm_password:
        errors["confirm_password"] = "Passwords do not match."

    # Early return so we don't hit the DB when basic validation already failed.
    if errors:
        return None, errors

    # --- uniqueness checks ------------------------------------------------
    email_clean = email.strip().lower()
    username_clean = username.strip()

    if db.query(User).filter(User.email == email_clean).first() is not None:
        errors["email"] = "Email is already registered."

    if db.query(User).filter(User.username == username_clean).first() is not None:
        errors["username"] = "Username is already taken."

    if errors:
        return None, errors

    # --- persist ----------------------------------------------------------
    user = User(
        display_name=display_name.strip(),
        email=email_clean,
        username=username_clean,
        password_hash=hash_password(password),
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user, {}


def login_user(db: Session, username: str, password: str) -> User | None:
    """Return the :class:`User` if *username* and *password* are valid, else ``None``."""
    user = db.query(User).filter(User.username == username).first()
    if user is None:
        return None
    if not verify_password(password, user.password_hash):
        return None
    return user


def get_user_by_id(db: Session, user_id: int) -> User | None:
    """Look up a user by primary key."""
    return db.query(User).filter(User.id == user_id).first()


def edit_profile(
    db: Session,
    user_id: int,
    display_name: str,
    email: str,
) -> tuple[User | None, dict[str, str]]:
    """Update display name and email for the given user.

    Returns ``(updated_user, {})`` on success or ``(None, errors_dict)`` on
    validation failure.
    """
    errors: dict[str, str] = {}

    if not display_name or not display_name.strip():
        errors["display_name"] = "Display name is required."

    if not email or not email.strip():
        errors["email"] = "Email is required."
    elif not _EMAIL_RE.match(email.strip()):
        errors["email"] = "Invalid email address."

    if errors:
        return None, errors

    user = db.query(User).filter(User.id == user_id).first()
    if user is None:
        errors["user"] = "User not found."
        return None, errors

    email_clean = email.strip().lower()

    # Check email uniqueness excluding the current user.
    existing = (
        db.query(User)
        .filter(User.email == email_clean, User.id != user_id)
        .first()
    )
    if existing is not None:
        errors["email"] = "Email is already registered."
        return None, errors

    user.display_name = display_name.strip()
    user.email = email_clean
    db.commit()
    db.refresh(user)
    return user, {}


def change_password(
    db: Session,
    user_id: int,
    old_password: str,
    new_password: str,
    confirm_password: str,
) -> dict[str, str] | None:
    """Change the password for *user_id*.

    Returns ``None`` on success or a ``dict`` of field-keyed error messages on
    failure.
    """
    errors: dict[str, str] = {}

    user = db.query(User).filter(User.id == user_id).first()
    if user is None:
        return {"user": "User not found."}

    if not verify_password(old_password, user.password_hash):
        errors["old_password"] = "Current password is incorrect."

    if not new_password:
        errors["new_password"] = "New password is required."
    elif len(new_password) < 6:
        errors["new_password"] = "New password must be at least 6 characters."

    if new_password != confirm_password:
        errors["confirm_password"] = "Passwords do not match."

    if errors:
        return errors

    user.password_hash = hash_password(new_password)
    db.commit()
    return None
