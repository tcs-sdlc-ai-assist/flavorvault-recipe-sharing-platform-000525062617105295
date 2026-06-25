from pathlib import Path
from typing import Generator

from sqlalchemy import create_engine
from sqlalchemy.engine import make_url
from sqlalchemy.orm import Session, declarative_base, sessionmaker

from core.config import settings

# ---------------------------------------------------------------------------
# Ensure the parent directory for a file-based SQLite database exists.
# SQLite creates the DB *file* automatically but never its parent directory,
# so a missing parent (e.g. ``data/``) causes
# ``sqlite3.OperationalError: unable to open database file`` on first connect.
# ---------------------------------------------------------------------------
_url = make_url(settings.DATABASE_URL)
if (
    _url.get_backend_name() == "sqlite"
    and _url.database is not None
    and _url.database != ":memory:"
    and _url.database != ""
):
    Path(_url.database).parent.mkdir(parents=True, exist_ok=True)

# ---------------------------------------------------------------------------
# Engine & session factory
# ---------------------------------------------------------------------------
engine = create_engine(
    settings.DATABASE_URL,
    connect_args={"check_same_thread": False},
)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base = declarative_base()


# ---------------------------------------------------------------------------
# Request-scoped session dependency
# ---------------------------------------------------------------------------
def get_db() -> Generator[Session, None, None]:
    """Yield a SQLAlchemy session and guarantee it is closed after use."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


# ---------------------------------------------------------------------------
# Table creation helper (called from lifespan / startup)
# ---------------------------------------------------------------------------
def create_tables() -> None:
    """Create all tables that are registered on ``Base.metadata``."""
    Base.metadata.create_all(bind=engine)
