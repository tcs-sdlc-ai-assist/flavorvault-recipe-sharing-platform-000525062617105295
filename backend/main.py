"""FlavorVault — main application entry point."""

import logging
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.responses import RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from core.config import settings
from core.database import SessionLocal, create_tables
from core.flash import get_flash
from core.seed import seed_database
from routers import admin, auth, profile, recipes
from routers.admin import _AdminRedirectException, admin_redirect_handler

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Paths
# ---------------------------------------------------------------------------
BASE_DIR = Path(__file__).resolve().parent

# ---------------------------------------------------------------------------
# Lifespan
# ---------------------------------------------------------------------------


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Startup: create tables and optionally seed the database."""
    create_tables()
    if settings.SEED_ON_STARTUP:
        db = SessionLocal()
        try:
            seed_database(db)
        finally:
            db.close()
    yield


# ---------------------------------------------------------------------------
# Application
# ---------------------------------------------------------------------------
app = FastAPI(title="FlavorVault", lifespan=lifespan)

# Static files
app.mount("/static", StaticFiles(directory=str(BASE_DIR / "static")), name="static")

# Templates (used only for the 404 handler in this module)
templates = Jinja2Templates(directory=str(BASE_DIR / "templates"))

# ---------------------------------------------------------------------------
# Exception handlers
# ---------------------------------------------------------------------------
app.add_exception_handler(_AdminRedirectException, admin_redirect_handler)

# ---------------------------------------------------------------------------
# Routers
# ---------------------------------------------------------------------------
app.include_router(auth.router)
app.include_router(profile.router)
app.include_router(recipes.router, prefix="/recipes")
app.include_router(admin.router)


# ---------------------------------------------------------------------------
# Health check
# ---------------------------------------------------------------------------
@app.get("/health")
def health():
    """Liveness probe — returns 200 with no external dependency."""
    return {"status": "ok"}


# ---------------------------------------------------------------------------
# Root redirect
# ---------------------------------------------------------------------------
@app.get("/")
def root():
    """Redirect the bare root to the recipes listing."""
    return RedirectResponse(url="/recipes", status_code=302)


# ---------------------------------------------------------------------------
# Custom 404 handler
# ---------------------------------------------------------------------------
@app.exception_handler(404)
async def not_found(request: Request, exc):
    """Render a friendly 404 page."""
    flash = get_flash(request)
    return templates.TemplateResponse(
        request,
        "404.html",
        context={"user": None, "flash": flash},
        status_code=404,
    )


# ---------------------------------------------------------------------------
# Dev server
# ---------------------------------------------------------------------------
if __name__ == "__main__":
    import os

    import uvicorn

    port = int(os.environ.get("PORT", 80))
    uvicorn.run("main:app", host="0.0.0.0", port=port, reload=True)
