from sqlalchemy import Column, Integer, String
from sqlalchemy.orm import relationship

from core.database import Base
from models.recipe import recipe_tags


class Tag(Base):
    """A label that can be attached to many recipes."""

    __tablename__ = "tags"

    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String(32), unique=True, nullable=False)

    # ------------------------------------------------------------------
    # Relationships
    # ------------------------------------------------------------------
    recipes = relationship(
        "Recipe",
        secondary=recipe_tags,
        back_populates="tags",
        lazy="selectin",
    )

    def __repr__(self) -> str:
        return f"<Tag id={self.id} name={self.name!r}>"
