"""Service layer for recipe reviews (ratings + optional text)."""

import logging
from datetime import datetime, timezone

from sqlalchemy import func
from sqlalchemy.orm import Session

from models.review import Review

logger = logging.getLogger(__name__)

PAGE_SIZE = 10


def submit_review(
    db: Session,
    recipe_id: int,
    user_id: int,
    rating: int,
    text: str | None = None,
) -> tuple[Review | None, str | None]:
    """Create a new review for a recipe.

    Returns ``(review, None)`` on success or ``(None, error_message)`` on
    validation / uniqueness failure.
    """
    # --- validation ---
    if rating < 1 or rating > 5:
        return None, "Rating must be between 1 and 5."

    if text is not None and len(text) > 1000:
        return None, "Review text must not exceed 1000 characters."

    # --- one review per user per recipe ---
    existing = (
        db.query(Review)
        .filter(Review.recipe_id == recipe_id, Review.user_id == user_id)
        .first()
    )
    if existing is not None:
        return None, "You have already reviewed this recipe."

    review = Review(
        recipe_id=recipe_id,
        user_id=user_id,
        rating=rating,
        text=text,
    )
    try:
        db.add(review)
        db.commit()
        db.refresh(review)
    except Exception as exc:
        db.rollback()
        logger.error("Failed to submit review: %s", exc)
        return None, "An unexpected error occurred while saving the review."

    return review, None


def edit_review(
    db: Session,
    review_id: int,
    user_id: int,
    rating: int,
    text: str | None = None,
) -> tuple[Review | None, str | None]:
    """Update an existing review.

    Only the review owner may edit.  Returns ``(review, None)`` on success or
    ``(None, error_message)`` on failure.
    """
    review = db.query(Review).filter(Review.id == review_id).first()
    if review is None:
        return None, "Review not found."

    if review.user_id != user_id:
        return None, "You can only edit your own reviews."

    # --- validation ---
    if rating < 1 or rating > 5:
        return None, "Rating must be between 1 and 5."

    if text is not None and len(text) > 1000:
        return None, "Review text must not exceed 1000 characters."

    review.rating = rating
    review.text = text
    review.updated_at = datetime.now(timezone.utc)

    try:
        db.commit()
        db.refresh(review)
    except Exception as exc:
        db.rollback()
        logger.error("Failed to edit review %s: %s", review_id, exc)
        return None, "An unexpected error occurred while updating the review."

    return review, None


def delete_review(
    db: Session,
    review_id: int,
    user_id: int,
    is_admin: bool = False,
) -> bool:
    """Delete a review.  Allowed for the owner or an admin.

    Returns ``True`` if the review was deleted, ``False`` otherwise.
    """
    review = db.query(Review).filter(Review.id == review_id).first()
    if review is None:
        return False

    if review.user_id != user_id and not is_admin:
        return False

    try:
        db.delete(review)
        db.commit()
    except Exception as exc:
        db.rollback()
        logger.error("Failed to delete review %s: %s", review_id, exc)
        return False

    return True


def get_reviews_for_recipe(
    db: Session,
    recipe_id: int,
    page: int = 1,
) -> tuple[list[Review], int, float, int]:
    """Return paginated reviews for a recipe, newest first.

    Returns ``(reviews, total_count, avg_rating, review_count)``.
    ``avg_rating`` is rounded to 1 decimal place.  When there are no reviews
    the average is ``0.0``.
    """
    base_query = db.query(Review).filter(Review.recipe_id == recipe_id)

    total_count: int = base_query.count()

    # Aggregate rating stats
    stats = (
        db.query(
            func.avg(Review.rating),
            func.count(Review.id),
        )
        .filter(Review.recipe_id == recipe_id)
        .first()
    )

    raw_avg = stats[0] if stats and stats[0] is not None else 0.0
    review_count: int = stats[1] if stats else 0
    avg_rating: float = round(float(raw_avg), 1)

    # Paginate – newest first
    offset = (max(page, 1) - 1) * PAGE_SIZE
    reviews: list[Review] = (
        base_query.order_by(Review.created_at.desc())
        .offset(offset)
        .limit(PAGE_SIZE)
        .all()
    )

    return reviews, total_count, avg_rating, review_count


def get_user_review(
    db: Session,
    recipe_id: int,
    user_id: int,
) -> Review | None:
    """Return the user's review for a specific recipe, or ``None``."""
    return (
        db.query(Review)
        .filter(Review.recipe_id == recipe_id, Review.user_id == user_id)
        .first()
    )
