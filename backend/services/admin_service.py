"""Admin-panel service layer for FlavorVault."""

from datetime import datetime, timedelta, timezone

from sqlalchemy import func
from sqlalchemy.orm import Session

from models.recipe import Recipe
from models.review import Review
from models.tag import Tag
from models.user import User


# ---------------------------------------------------------------------------
# Dashboard
# ---------------------------------------------------------------------------

def get_dashboard_stats(db: Session) -> dict:
    """Return aggregate statistics for the admin dashboard."""
    total_recipes: int = db.query(func.count(Recipe.id)).scalar() or 0
    total_users: int = db.query(func.count(User.id)).scalar() or 0
    total_reviews: int = db.query(func.count(Review.id)).scalar() or 0

    one_week_ago = datetime.now(timezone.utc) - timedelta(days=7)
    recipes_this_week: int = (
        db.query(func.count(Recipe.id))
        .filter(Recipe.created_at >= one_week_ago)
        .scalar()
        or 0
    )

    return {
        "total_recipes": total_recipes,
        "total_users": total_users,
        "total_reviews": total_reviews,
        "recipes_this_week": recipes_this_week,
    }


# ---------------------------------------------------------------------------
# Reviews
# ---------------------------------------------------------------------------

def get_recent_reviews(db: Session, limit: int = 10) -> list[Review]:
    """Return the most recent reviews with eager-loaded user and recipe."""
    return (
        db.query(Review)
        .order_by(Review.created_at.desc())
        .limit(limit)
        .all()
    )


# ---------------------------------------------------------------------------
# Tags
# ---------------------------------------------------------------------------

def list_tags(db: Session) -> list[Tag]:
    """Return tags ordered alphabetically by name, capped at 200."""
    return db.query(Tag).order_by(Tag.name).limit(200).all()


def create_tag(db: Session, name: str) -> tuple[Tag | None, str | None]:
    """Create a new tag after checking uniqueness.

    Returns ``(tag, None)`` on success or ``(None, error_message)`` on failure.
    """
    existing = db.query(Tag).filter(func.lower(Tag.name) == name.lower().strip()).first()
    if existing is not None:
        return None, f"Tag '{name}' already exists"

    tag = Tag(name=name.strip())
    db.add(tag)
    db.commit()
    db.refresh(tag)
    return tag, None


def edit_tag(db: Session, tag_id: int, name: str) -> tuple[Tag | None, str | None]:
    """Rename an existing tag, checking uniqueness (excluding itself).

    Returns ``(tag, None)`` on success or ``(None, error_message)`` on failure.
    """
    tag = db.query(Tag).filter(Tag.id == tag_id).first()
    if tag is None:
        return None, "Tag not found"

    conflict = (
        db.query(Tag)
        .filter(func.lower(Tag.name) == name.lower().strip(), Tag.id != tag_id)
        .first()
    )
    if conflict is not None:
        return None, f"Tag '{name}' already exists"

    tag.name = name.strip()
    db.commit()
    db.refresh(tag)
    return tag, None


def delete_tag(db: Session, tag_id: int) -> bool:
    """Delete a tag by id. Returns ``True`` if deleted, ``False`` if not found."""
    tag = db.query(Tag).filter(Tag.id == tag_id).first()
    if tag is None:
        return False

    db.delete(tag)
    db.commit()
    return True


# ---------------------------------------------------------------------------
# Users
# ---------------------------------------------------------------------------

USERS_PAGE_SIZE = 20


def list_users(db: Session, page: int = 1) -> tuple[list[User], int]:
    """Return users ordered by newest first, with pagination.

    Returns ``(users, total_count)``.
    """
    total_count: int = db.query(func.count(User.id)).scalar() or 0

    offset = (max(page, 1) - 1) * USERS_PAGE_SIZE
    users = (
        db.query(User)
        .order_by(User.created_at.desc())
        .offset(offset)
        .limit(USERS_PAGE_SIZE)
        .all()
    )
    return users, total_count


def delete_user(
    db: Session,
    user_id: int,
    acting_admin_id: int,
) -> tuple[bool, str | None]:
    """Delete a user account with safety checks.

    * An admin cannot delete themselves.
    * The seeded admin (``id == 1``) cannot be deleted.

    Returns ``(True, None)`` on success or ``(False, error_message)`` on failure.
    """
    if user_id == acting_admin_id:
        return False, "Cannot delete your own account"

    if user_id == 1:
        return False, "Cannot delete the seeded admin account"

    user = db.query(User).filter(User.id == user_id).first()
    if user is None:
        return False, "User not found"

    db.delete(user)
    db.commit()
    return True, None
