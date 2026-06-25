from datetime import datetime, timezone

from sqlalchemy import (
    Column,
    DateTime,
    ForeignKey,
    Integer,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import relationship

from core.database import Base


class Review(Base):
    """A user's rating and optional text review for a recipe."""

    __tablename__ = "reviews"
    __table_args__ = (
        UniqueConstraint("recipe_id", "user_id", name="uniq_review"),
    )

    id = Column(Integer, primary_key=True, autoincrement=True)
    recipe_id = Column(
        Integer,
        ForeignKey("recipes.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    user_id = Column(
        Integer,
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    rating = Column(Integer, nullable=False)
    text = Column(Text, nullable=True)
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
    recipe = relationship(
        "Recipe",
        back_populates="reviews",
        lazy="selectin",
    )
    user = relationship(
        "User",
        back_populates="reviews",
        lazy="selectin",
    )

    def __repr__(self) -> str:
        return f"<Review id={self.id} recipe_id={self.recipe_id} rating={self.rating}>"
