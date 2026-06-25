import logging

from sqlalchemy.orm import Session

from core.security import hash_password
from models.tag import Tag
from models.user import User

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Tags to seed on first run
# ---------------------------------------------------------------------------
_DEFAULT_TAGS: list[str] = [
    "Italian",
    "Mexican",
    "Asian",
    "American",
    "Vegetarian",
    "Vegan",
    "Dessert",
    "Breakfast",
    "Lunch",
    "Dinner",
    "Quick",
    "Healthy",
]


def seed_database(db: Session) -> None:
    """Idempotent database seeder — safe to call on every startup.

    Creates the default admin user and a set of starter tags when they do
    not already exist.  All inserts happen inside a single transaction that
    is committed at the end; any error is logged but never propagated so
    the application can still start.
    """
    try:
        # ------------------------------------------------------------------
        # 1. Admin user
        # ------------------------------------------------------------------
        existing_admin = db.query(User).filter(User.username == "admin").first()
        if existing_admin is None:
            admin = User(
                display_name="Admin",
                email="admin@example.com",
                username="admin",
                password_hash=hash_password("admin123"),
                is_admin=True,
            )
            db.add(admin)
            logger.info("Seeded admin user (username='admin').")
        else:
            logger.debug("Admin user already exists — skipping.")

        # ------------------------------------------------------------------
        # 2. Default tags
        # ------------------------------------------------------------------
        created_tags: list[str] = []
        for tag_name in _DEFAULT_TAGS:
            existing_tag = db.query(Tag).filter(Tag.name == tag_name).first()
            if existing_tag is None:
                db.add(Tag(name=tag_name))
                created_tags.append(tag_name)

        if created_tags:
            logger.info("Seeded %d tag(s): %s", len(created_tags), ", ".join(created_tags))
        else:
            logger.debug("All default tags already exist — skipping.")

        # ------------------------------------------------------------------
        # 3. Commit all inserts in one transaction
        # ------------------------------------------------------------------
        db.commit()
        logger.info("Database seed completed successfully.")

    except Exception as exc:
        db.rollback()
        logger.error("Database seed failed: %s", exc, exc_info=True)
