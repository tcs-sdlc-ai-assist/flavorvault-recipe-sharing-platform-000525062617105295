"""Service layer for recipe CRUD, search, and tag management."""

from datetime import datetime, timezone

from sqlalchemy import delete, func, or_, select
from sqlalchemy.orm import Session, selectinload

from models.recipe import Ingredient, Recipe, Step, recipe_tags
from models.review import Review
from models.tag import Tag

PAGE_SIZE = 12


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _get_or_create_tag(db: Session, tag_name: str) -> Tag:
    """Return an existing Tag or create a new one (flushed, not committed)."""
    tag_name = tag_name.strip().lower()
    stmt = select(Tag).where(Tag.name == tag_name)
    tag = db.execute(stmt).scalar_one_or_none()
    if tag is None:
        tag = Tag(name=tag_name)
        db.add(tag)
        db.flush()
    return tag


def _parse_tags(db: Session, tags_csv: str) -> list[Tag]:
    """Parse a comma-separated tag string and return a list of Tag objects."""
    if not tags_csv or not tags_csv.strip():
        return []
    tag_names = [t.strip() for t in tags_csv.split(",") if t.strip()]
    seen: set[str] = set()
    tags: list[Tag] = []
    for name in tag_names:
        lower_name = name.lower()
        if lower_name not in seen:
            seen.add(lower_name)
            tags.append(_get_or_create_tag(db, lower_name))
    return tags


def _create_ingredients(db: Session, recipe_id: int, ingredients: list[str]) -> None:
    """Create Ingredient rows for a recipe, preserving order."""
    for idx, name in enumerate(ingredients, start=1):
        ingredient = Ingredient(recipe_id=recipe_id, name=name, order=idx)
        db.add(ingredient)


def _create_steps(db: Session, recipe_id: int, steps: list[str]) -> None:
    """Create Step rows for a recipe, preserving order."""
    for idx, description in enumerate(steps, start=1):
        step = Step(recipe_id=recipe_id, description=description, order=idx)
        db.add(step)


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def create_recipe(
    db: Session,
    author_id: int,
    title: str,
    description: str,
    ingredients: list[str],
    steps: list[str],
    tags: str,
    prep_time: int,
    cook_time: int,
    servings: int,
) -> Recipe:
    """Create a new recipe with its ingredients, steps, and tags."""
    recipe = Recipe(
        title=title,
        description=description,
        prep_time=prep_time,
        cook_time=cook_time,
        servings=servings,
        author_id=author_id,
    )
    db.add(recipe)
    db.flush()  # populate recipe.id

    _create_ingredients(db, recipe.id, ingredients)
    _create_steps(db, recipe.id, steps)

    tag_objects = _parse_tags(db, tags)
    recipe.tags = tag_objects

    db.commit()
    db.refresh(recipe)
    return recipe


def get_recipe_by_id(db: Session, recipe_id: int) -> Recipe | None:
    """Fetch a single recipe with all relationships eagerly loaded."""
    stmt = (
        select(Recipe)
        .where(Recipe.id == recipe_id)
        .options(
            selectinload(Recipe.ingredients),
            selectinload(Recipe.steps),
            selectinload(Recipe.tags),
            selectinload(Recipe.reviews),
            selectinload(Recipe.author),
            selectinload(Recipe.favorites),
        )
    )
    return db.execute(stmt).scalar_one_or_none()


def edit_recipe(
    db: Session,
    recipe_id: int,
    user_id: int,
    is_admin: bool,
    title: str | None = None,
    description: str | None = None,
    ingredients: list[str] | None = None,
    steps: list[str] | None = None,
    tags: str | None = None,
    prep_time: int | None = None,
    cook_time: int | None = None,
    servings: int | None = None,
) -> tuple[Recipe | None, str | None]:
    """Edit an existing recipe.

    Returns ``(recipe, None)`` on success or ``(None, error_message)`` on
    failure (recipe not found or permission denied).
    """
    recipe = get_recipe_by_id(db, recipe_id)
    if recipe is None:
        return None, "Recipe not found"

    if recipe.author_id != user_id and not is_admin:
        return None, "Permission denied"

    # Scalar fields
    if title is not None:
        recipe.title = title
    if description is not None:
        recipe.description = description
    if prep_time is not None:
        recipe.prep_time = prep_time
    if cook_time is not None:
        recipe.cook_time = cook_time
    if servings is not None:
        recipe.servings = servings

    # Ingredients – delete old, recreate
    if ingredients is not None:
        db.execute(
            delete(Ingredient).where(Ingredient.recipe_id == recipe_id)
        )
        db.flush()
        _create_ingredients(db, recipe_id, ingredients)

    # Steps – delete old, recreate
    if steps is not None:
        db.execute(
            delete(Step).where(Step.recipe_id == recipe_id)
        )
        db.flush()
        _create_steps(db, recipe_id, steps)

    # Tags – replace association
    if tags is not None:
        tag_objects = _parse_tags(db, tags)
        recipe.tags = tag_objects

    recipe.updated_at = datetime.now(timezone.utc)

    db.commit()
    db.refresh(recipe)
    return recipe, None


def delete_recipe(
    db: Session,
    recipe_id: int,
    user_id: int,
    is_admin: bool,
) -> bool:
    """Delete a recipe if the caller owns it or is an admin.

    Returns ``True`` on success, ``False`` if not found or not authorised.
    """
    recipe = get_recipe_by_id(db, recipe_id)
    if recipe is None:
        return False

    if recipe.author_id != user_id and not is_admin:
        return False

    db.delete(recipe)
    db.commit()
    return True


def search_recipes(
    db: Session,
    query: str | None = None,
    tag: str | None = None,
    sort: str = "newest",
    page: int = 1,
) -> tuple[list[Recipe], int]:
    """Search / filter / sort recipes with pagination.

    Returns ``(recipes, total_count)``.
    """
    stmt = select(Recipe)

    # ---- Filters ----
    filters = []

    if query and query.strip():
        pattern = f"%{query.strip()}%"
        # Match title OR any ingredient name
        ingredient_subq = (
            select(Ingredient.recipe_id)
            .where(Ingredient.name.ilike(pattern))
            .distinct()
            .subquery()
        )
        filters.append(
            or_(
                Recipe.title.ilike(pattern),
                Recipe.id.in_(select(ingredient_subq.c.recipe_id)),
            )
        )

    if tag and tag.strip():
        tag_name = tag.strip().lower()
        tag_subq = (
            select(recipe_tags.c.recipe_id)
            .join(Tag, Tag.id == recipe_tags.c.tag_id)
            .where(Tag.name == tag_name)
            .distinct()
            .subquery()
        )
        filters.append(Recipe.id.in_(select(tag_subq.c.recipe_id)))

    if filters:
        stmt = stmt.where(*filters)

    # ---- Total count (before pagination) ----
    count_stmt = select(func.count()).select_from(
        stmt.with_only_columns(Recipe.id).subquery()
    )
    total_count: int = db.execute(count_stmt).scalar_one()

    # ---- Sorting ----
    if sort == "highest_rated":
        avg_rating_subq = (
            select(
                Review.recipe_id,
                func.coalesce(func.avg(Review.rating), 0).label("avg_rating"),
            )
            .group_by(Review.recipe_id)
            .subquery()
        )
        stmt = stmt.outerjoin(
            avg_rating_subq, Recipe.id == avg_rating_subq.c.recipe_id
        ).order_by(avg_rating_subq.c.avg_rating.desc())
    elif sort == "most_reviewed":
        review_count_subq = (
            select(
                Review.recipe_id,
                func.count(Review.id).label("review_count"),
            )
            .group_by(Review.recipe_id)
            .subquery()
        )
        stmt = stmt.outerjoin(
            review_count_subq, Recipe.id == review_count_subq.c.recipe_id
        ).order_by(review_count_subq.c.review_count.desc())
    elif sort == "quickest":
        stmt = stmt.order_by(Recipe.cook_time.asc())
    else:
        # Default: newest
        stmt = stmt.order_by(Recipe.created_at.desc())

    # ---- Pagination ----
    offset = (max(page, 1) - 1) * PAGE_SIZE
    stmt = stmt.offset(offset).limit(PAGE_SIZE)

    # ---- Eager-load relationships ----
    stmt = stmt.options(
        selectinload(Recipe.ingredients),
        selectinload(Recipe.steps),
        selectinload(Recipe.tags),
        selectinload(Recipe.reviews),
        selectinload(Recipe.author),
    )

    recipes = list(db.execute(stmt).scalars().unique().all())
    return recipes, total_count


def get_user_recipes(db: Session, user_id: int, page: int = 1) -> tuple[list[Recipe], int]:
    """Return recipes authored by a given user, newest first, with pagination.

    Returns ``(recipes, total_count)``.
    """
    base_stmt = select(Recipe).where(Recipe.author_id == user_id)

    # Total count before pagination
    count_stmt = select(func.count()).select_from(
        base_stmt.with_only_columns(Recipe.id).subquery()
    )
    total_count: int = db.execute(count_stmt).scalar_one()

    # Pagination
    offset = (max(page, 1) - 1) * PAGE_SIZE
    stmt = (
        base_stmt
        .order_by(Recipe.created_at.desc())
        .offset(offset)
        .limit(PAGE_SIZE)
        .options(
            selectinload(Recipe.ingredients),
            selectinload(Recipe.steps),
            selectinload(Recipe.tags),
            selectinload(Recipe.reviews),
            selectinload(Recipe.author),
        )
    )
    recipes = list(db.execute(stmt).scalars().unique().all())
    return recipes, total_count
