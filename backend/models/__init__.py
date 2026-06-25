"""FlavorVault SQLAlchemy models — import all so they register with Base.metadata."""

from models.user import User  # noqa: F401
from models.recipe import Ingredient, Recipe, Step, recipe_tags  # noqa: F401
from models.tag import Tag  # noqa: F401
from models.review import Review  # noqa: F401
from models.favorite import Favorite  # noqa: F401

__all__ = [
    "User",
    "Recipe",
    "Ingredient",
    "Step",
    "recipe_tags",
    "Tag",
    "Review",
    "Favorite",
]
