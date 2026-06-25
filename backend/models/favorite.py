from datetime import datetime, timezone

from sqlalchemy import (
    Column,
    DateTime,
    ForeignKey,
    Integer,
    UniqueConstraint,
)
from sqlalchemy.orm import relationship

from core.database import Base


class Favorite(Base):
    """A user's bookmark / favorite for a recipe."""

    __tablename__ = "favorites"
    __table_args__ = (
        UniqueConstraint("recipe_id", "user_id", name="uniq_favorite"),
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
    created_at = Column(
        DateTime,
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
    )

    # ------------------------------------------------------------------
    # Relationships
    # ------------------------------------------------------------------
    recipe = relationship(
        "Recipe",
        back_populates="favorites",
        lazy="selectin",
    )
    user = relationship(
        "User",
        back_populates="favorites",
        lazy="selectin",
    )

    def __repr__(self) -> str:
        return f"<Favorite id={self.id} recipe_id={self.recipe_id} user_id={self.user_id}>"
