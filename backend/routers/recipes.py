"""Router for recipe CRUD, reviews, and favorites."""

import logging
import math
from pathlib import Path
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Request, status
from fastapi.concurrency import run_in_threadpool
from fastapi.responses import RedirectResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session

from core.database import get_db
from core.flash import clear_flash, get_flash, set_flash
from core.security import get_current_user, optional_current_user
from models.user import User
from services.admin_service import list_tags
from services.favorite_service import is_favorited, toggle_favorite
from services.recipe_service import (
    PAGE_SIZE as RECIPE_PAGE_SIZE,
    create_recipe,
    delete_recipe,
    edit_recipe,
    get_recipe_by_id,
    search_recipes,
)
from services.review_service import (
    PAGE_SIZE as REVIEW_PAGE_SIZE,
    delete_review,
    edit_review,
    get_reviews_for_recipe,
    get_user_review,
    submit_review,
)

logger = logging.getLogger(__name__)

router = APIRouter(tags=["recipes"])

_templates_dir = Path(__file__).resolve().parent.parent / "templates"
templates = Jinja2Templates(directory=str(_templates_dir))


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _build_context(
    request: Request,
    user: Optional[User],
    **extra: object,
) -> dict:
    """Build a base template context with flash support."""
    flash = get_flash(request)
    ctx: dict = {
        "request": request,
        "user": user,
        "flash": flash,
        **extra,
    }
    return ctx


def _make_response(
    request: Request,
    template_name: str,
    context: dict,
    status_code: int = 200,
):
    """Return a TemplateResponse and clear the flash cookie."""
    response = templates.TemplateResponse(
        request,
        template_name,
        context=context,
        status_code=status_code,
    )
    clear_flash(response)
    return response


# ---------------------------------------------------------------------------
# GET /recipes — list / search
# ---------------------------------------------------------------------------

@router.get("")
def recipe_list(
    request: Request,
    q: Optional[str] = None,
    tag: Optional[str] = None,
    sort: str = "newest",
    page: int = 1,
    db: Session = Depends(get_db),
    user: Optional[User] = Depends(optional_current_user),
):
    """Search / filter / sort recipes with pagination."""
    page = max(page, 1)
    recipes, total = search_recipes(db, query=q, tag=tag, sort=sort, page=page)
    total_pages = max(math.ceil(total / RECIPE_PAGE_SIZE), 1)
    tags = list_tags(db)

    ctx = _build_context(
        request,
        user,
        recipes=recipes,
        total=total,
        page=page,
        total_pages=total_pages,
        tags=tags,
        q=q or "",
        current_tag=tag or "",
        current_sort=sort,
    )
    return _make_response(request, "recipe_list.html", ctx)


# ---------------------------------------------------------------------------
# GET /recipes/new — create form  (MUST be registered BEFORE /{id})
# ---------------------------------------------------------------------------

@router.get("/new")
def recipe_new(
    request: Request,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    """Render an empty recipe form for creation."""
    tags = list_tags(db)
    ctx = _build_context(request, user, tags=tags, recipe=None)
    return _make_response(request, "recipe_form.html", ctx)


# ---------------------------------------------------------------------------
# POST /recipes — create recipe
# ---------------------------------------------------------------------------

@router.post("")
async def recipe_create(
    request: Request,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    """Parse multipart/form data and create a new recipe."""
    form = await request.form()

    title = form.get("title", "").strip()
    description = form.get("description", "").strip()
    ingredients = form.getlist("ingredients")
    steps = form.getlist("steps")
    tags_csv = form.get("tags", "").strip()
    prep_time = int(form.get("prep_time", 0) or 0)
    cook_time = int(form.get("cook_time", 0) or 0)
    servings = int(form.get("servings", 1) or 1)

    # Filter out empty entries
    ingredients = [i.strip() for i in ingredients if i and i.strip()]
    steps = [s.strip() for s in steps if s and s.strip()]

    try:
        recipe = await run_in_threadpool(
            create_recipe,
            db=db,
            author_id=user.id,
            title=title,
            description=description,
            ingredients=ingredients,
            steps=steps,
            tags=tags_csv,
            prep_time=prep_time,
            cook_time=cook_time,
            servings=servings,
        )
    except Exception as exc:
        logger.error("Failed to create recipe: %s", exc)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to create recipe",
        ) from exc

    redirect = RedirectResponse(
        url=f"/recipes/{recipe.id}",
        status_code=status.HTTP_303_SEE_OTHER,
    )
    set_flash(redirect, "Recipe created successfully!", "success")
    return redirect


# ---------------------------------------------------------------------------
# GET /recipes/{id} — detail
# ---------------------------------------------------------------------------

@router.get("/{recipe_id:int}")
def recipe_detail(
    request: Request,
    recipe_id: int,
    review_page: int = 1,
    db: Session = Depends(get_db),
    user: Optional[User] = Depends(optional_current_user),
):
    """Show a single recipe with reviews."""
    recipe = get_recipe_by_id(db, recipe_id)
    if recipe is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Recipe not found",
        )

    review_page = max(review_page, 1)
    reviews, review_total, avg_rating, review_count = get_reviews_for_recipe(
        db, recipe_id, page=review_page,
    )
    review_total_pages = max(math.ceil(review_total / REVIEW_PAGE_SIZE), 1)

    user_review = None
    favorited = False
    if user is not None:
        user_review = get_user_review(db, recipe_id, user.id)
        favorited = is_favorited(db, recipe_id, user.id)

    ctx = _build_context(
        request,
        user,
        recipe=recipe,
        reviews=reviews,
        review_total=review_total,
        avg_rating=avg_rating,
        review_count=review_count,
        review_page=review_page,
        review_total_pages=review_total_pages,
        user_review=user_review,
        favorited=favorited,
    )
    return _make_response(request, "recipe_detail.html", ctx)


# ---------------------------------------------------------------------------
# GET /recipes/{id}/edit — edit form
# ---------------------------------------------------------------------------

@router.get("/{recipe_id:int}/edit")
def recipe_edit_form(
    request: Request,
    recipe_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    """Render the recipe form pre-filled for editing."""
    recipe = get_recipe_by_id(db, recipe_id)
    if recipe is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Recipe not found",
        )

    if recipe.author_id != user.id and not user.is_admin:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Permission denied",
        )

    tags = list_tags(db)
    ctx = _build_context(request, user, recipe=recipe, tags=tags)
    return _make_response(request, "recipe_form.html", ctx)


# ---------------------------------------------------------------------------
# POST /recipes/{id}/edit — update recipe
# ---------------------------------------------------------------------------

@router.post("/{recipe_id:int}/edit")
async def recipe_update(
    request: Request,
    recipe_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    """Parse form data and update an existing recipe."""
    form = await request.form()

    title = form.get("title", "").strip()
    description = form.get("description", "").strip()
    ingredients = form.getlist("ingredients")
    steps = form.getlist("steps")
    tags_csv = form.get("tags", "").strip()
    prep_time = int(form.get("prep_time", 0) or 0)
    cook_time = int(form.get("cook_time", 0) or 0)
    servings = int(form.get("servings", 1) or 1)

    ingredients = [i.strip() for i in ingredients if i and i.strip()]
    steps = [s.strip() for s in steps if s and s.strip()]

    recipe, error = await run_in_threadpool(
        edit_recipe,
        db=db,
        recipe_id=recipe_id,
        user_id=user.id,
        is_admin=user.is_admin,
        title=title,
        description=description,
        ingredients=ingredients,
        steps=steps,
        tags=tags_csv,
        prep_time=prep_time,
        cook_time=cook_time,
        servings=servings,
    )

    if error is not None:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN
            if error == "Permission denied"
            else status.HTTP_404_NOT_FOUND,
            detail=error,
        )

    redirect = RedirectResponse(
        url=f"/recipes/{recipe_id}",
        status_code=status.HTTP_303_SEE_OTHER,
    )
    set_flash(redirect, "Recipe updated successfully!", "success")
    return redirect


# ---------------------------------------------------------------------------
# POST /recipes/{id}/delete — delete recipe
# ---------------------------------------------------------------------------

@router.post("/{recipe_id:int}/delete")
def recipe_delete(
    request: Request,
    recipe_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    """Delete a recipe and redirect to the list."""
    success = delete_recipe(
        db=db,
        recipe_id=recipe_id,
        user_id=user.id,
        is_admin=user.is_admin,
    )

    redirect = RedirectResponse(
        url="/recipes",
        status_code=status.HTTP_303_SEE_OTHER,
    )
    if success:
        set_flash(redirect, "Recipe deleted.", "success")
    else:
        set_flash(redirect, "Could not delete recipe.", "error")
    return redirect


# ---------------------------------------------------------------------------
# POST /recipes/{id}/favorite — toggle favorite
# ---------------------------------------------------------------------------

@router.post("/{recipe_id:int}/favorite")
def recipe_toggle_favorite(
    request: Request,
    recipe_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    """Toggle the favorite status and redirect back to the recipe."""
    toggle_favorite(db, recipe_id, user.id)

    return RedirectResponse(
        url=f"/recipes/{recipe_id}",
        status_code=status.HTTP_303_SEE_OTHER,
    )


# ---------------------------------------------------------------------------
# POST /recipes/{id}/review — submit review
# ---------------------------------------------------------------------------

@router.post("/{recipe_id:int}/review")
async def recipe_submit_review(
    request: Request,
    recipe_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    """Parse rating + text and create a review."""
    form = await request.form()
    rating = int(form.get("rating", 0) or 0)
    text = form.get("text", "").strip() or None

    review, error = await run_in_threadpool(
        submit_review,
        db=db,
        recipe_id=recipe_id,
        user_id=user.id,
        rating=rating,
        text=text,
    )

    redirect = RedirectResponse(
        url=f"/recipes/{recipe_id}",
        status_code=status.HTTP_303_SEE_OTHER,
    )
    if error is not None:
        set_flash(redirect, error, "error")
    else:
        set_flash(redirect, "Review submitted!", "success")
    return redirect


# ---------------------------------------------------------------------------
# POST /recipes/{id}/review/edit — edit review
# ---------------------------------------------------------------------------

@router.post("/{recipe_id:int}/review/edit")
async def recipe_edit_review(
    request: Request,
    recipe_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    """Parse rating + text and update the user's review."""
    form = await request.form()
    review_id = int(form.get("review_id", 0) or 0)
    rating = int(form.get("rating", 0) or 0)
    text = form.get("text", "").strip() or None

    review, error = await run_in_threadpool(
        edit_review,
        db=db,
        review_id=review_id,
        user_id=user.id,
        rating=rating,
        text=text,
    )

    redirect = RedirectResponse(
        url=f"/recipes/{recipe_id}",
        status_code=status.HTTP_303_SEE_OTHER,
    )
    if error is not None:
        set_flash(redirect, error, "error")
    else:
        set_flash(redirect, "Review updated!", "success")
    return redirect


# ---------------------------------------------------------------------------
# POST /recipes/{id}/review/delete — delete review
# ---------------------------------------------------------------------------

@router.post("/{recipe_id:int}/review/delete")
async def recipe_delete_review(
    request: Request,
    recipe_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    """Delete the user's review for a recipe."""
    form = await request.form()
    review_id = int(form.get("review_id", 0) or 0)

    success = await run_in_threadpool(
        delete_review,
        db=db,
        review_id=review_id,
        user_id=user.id,
        is_admin=user.is_admin,
    )

    redirect = RedirectResponse(
        url=f"/recipes/{recipe_id}",
        status_code=status.HTTP_303_SEE_OTHER,
    )
    if success:
        set_flash(redirect, "Review deleted.", "success")
    else:
        set_flash(redirect, "Could not delete review.", "error")
    return redirect
