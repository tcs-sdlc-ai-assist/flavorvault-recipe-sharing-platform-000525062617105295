"""Service layer for recipe favorites (bookmarks)."""

import logging

from sqlalchemy import func
from sqlalchemy.orm import Session

from models.favorite import Favorite
from models.recipe import Recipe

PAGE_SIZE = 12

logger = logging.getLogger(__name__)


def toggle_favorite(db: Session, recipe_id: int, user_id: int) -> bool:
    """Toggle a favorite for a recipe.

    If the user already favorited the recipe the favorite is removed and
    ``False`` is returned.  Otherwise a new favorite is created and ``True``
    is returned.
    """
    existing = (
        db.query(Favorite)
        .filter(Favorite.recipe_id == recipe_id, Favorite.user_id == user_id)
        .first()
    )

    if existing is not None:
        try:
            db.delete(existing)
            db.commit()
        except Exception as exc:
            db.rollback()
            logger.error("Failed to remove favorite: %s", exc)
            raise
        return False

    favorite = Favorite(recipe_id=recipe_id, user_id=user_id)
    try:
        db.add(favorite)
        db.commit()
    except Exception as exc:
        db.rollback()
        logger.error("Failed to add favorite: %s", exc)
        raise

    return True


def is_favorited(db: Session, recipe_id: int, user_id: int) -> bool:
    """Return ``True`` if the user has favorited the given recipe."""
    return (
        db.query(Favorite)
        .filter(Favorite.recipe_id == recipe_id, Favorite.user_id == user_id)
        .first()
        is not None
    )


def list_favorites(db: Session, user_id: int, page: int = 1) -> tuple[list[Recipe], int]:
    """Return :class:`Recipe` objects favorited by the user, with pagination.

    Returns ``(recipes, total_count)``.
    """
    # Total count of favorites for this user
    total_count: int = (
        db.query(func.count(Favorite.id))
        .filter(Favorite.user_id == user_id)
        .scalar()
    ) or 0

    if total_count == 0:
        return [], 0

    # Paginated favorite ids
    offset = (max(page, 1) - 1) * PAGE_SIZE
    favorites = (
        db.query(Favorite)
        .filter(Favorite.user_id == user_id)
        .order_by(Favorite.created_at.desc())
        .offset(offset)
        .limit(PAGE_SIZE)
        .all()
    )

    recipe_ids = [fav.recipe_id for fav in favorites]
    if not recipe_ids:
        return [], total_count

    recipes: list[Recipe] = (
        db.query(Recipe)
        .filter(Recipe.id.in_(recipe_ids))
        .all()
    )
    return recipes, total_count
