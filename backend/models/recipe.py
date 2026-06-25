from datetime import datetime, timezone

from sqlalchemy import (
    Column,
    DateTime,
    ForeignKey,
    Integer,
    String,
    Table,
    Text,
)
from sqlalchemy.orm import relationship

from core.database import Base

# --------------------------------------------------------------------------
# Many-to-many association table: recipes <-> tags
# --------------------------------------------------------------------------
recipe_tags = Table(
    "recipe_tags",
    Base.metadata,
    Column(
        "recipe_id",
        Integer,
        ForeignKey("recipes.id", ondelete="CASCADE"),
        primary_key=True,
    ),
    Column(
        "tag_id",
        Integer,
        ForeignKey("tags.id", ondelete="CASCADE"),
        primary_key=True,
    ),
)


class Recipe(Base):
    """A cooking recipe authored by a user."""

    __tablename__ = "recipes"

    id = Column(Integer, primary_key=True, autoincrement=True)
    title = Column(String(128), nullable=False, index=True)
    description = Column(Text, nullable=False)
    prep_time = Column(Integer, nullable=False)
    cook_time = Column(Integer, nullable=False)
    servings = Column(Integer, nullable=False)
    author_id = Column(
        Integer,
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    created_at = Column(
        DateTime,
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
    )
    updated_at = Column(
        DateTime,
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
    )

    # ------------------------------------------------------------------
    # Relationships
    # ------------------------------------------------------------------
    author = relationship(
        "User",
        back_populates="recipes",
        lazy="selectin",
    )
    ingredients = relationship(
        "Ingredient",
        back_populates="recipe",
        cascade="all, delete-orphan",
        lazy="selectin",
        order_by="Ingredient.order",
    )
    steps = relationship(
        "Step",
        back_populates="recipe",
        cascade="all, delete-orphan",
        lazy="selectin",
        order_by="Step.order",
    )
    tags = relationship(
        "Tag",
        secondary=recipe_tags,
        back_populates="recipes",
        lazy="selectin",
    )
    reviews = relationship(
        "Review",
        back_populates="recipe",
        cascade="all, delete-orphan",
        lazy="selectin",
    )
    favorites = relationship(
        "Favorite",
        back_populates="recipe",
        cascade="all, delete-orphan",
        lazy="selectin",
    )

    def __repr__(self) -> str:
        return f"<Recipe id={self.id} title={self.title!r}>"


class Ingredient(Base):
    """A single ingredient line within a recipe."""

    __tablename__ = "ingredients"

    id = Column(Integer, primary_key=True, autoincrement=True)
    recipe_id = Column(
        Integer,
        ForeignKey("recipes.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    name = Column(String(128), nullable=False)
    order = Column(Integer, nullable=False)

    # ------------------------------------------------------------------
    recipe = relationship(
        "Recipe",
        back_populates="ingredients",
        lazy="selectin",
    )

    def __repr__(self) -> str:
        return f"<Ingredient id={self.id} name={self.name!r}>"


class Step(Base):
    """An ordered preparation step within a recipe."""

    __tablename__ = "steps"

    id = Column(Integer, primary_key=True, autoincrement=True)
    recipe_id = Column(
        Integer,
        ForeignKey("recipes.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    description = Column(Text, nullable=False)
    order = Column(Integer, nullable=False)

    # ------------------------------------------------------------------
    recipe = relationship(
        "Recipe",
        back_populates="steps",
        lazy="selectin",
    )

    def __repr__(self) -> str:
        return f"<Step id={self.id} order={self.order}>"
