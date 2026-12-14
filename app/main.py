
"""FastAPI application entry point."""

from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from app.api.routes import analysis, health, projects
from app.core.config import get_settings
from app.core.logging import configure_logging
from app.db.session import Base, engine
from app.models import entities  # noqa: F401 - registers ORM models


BASE_DIR = Path(__file__).resolve().parent
settings = get_settings()

configure_logging()


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Initialize database resources and clean them up on shutdown."""
    try:
        with engine.begin() as connection:
            connection.exec_driver_sql(
                "CREATE EXTENSION IF NOT EXISTS vector"
            )

        Base.metadata.create_all(bind=engine)

        yield

    finally:
        engine.dispose()


app = FastAPI(
    title=settings.app_name,
    description="AI-assisted Python code review and repository investigation platform.",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.allowed_origins,
    allow_credentials=True,
    allow_methods=["GET", "POST"],
    allow_headers=["*"],
)

app.mount(
    "/static",
    StaticFiles(directory=BASE_DIR / "static"),
    name="static",
)

templates = Jinja2Templates(directory=BASE_DIR / "templates")

app.include_router(analysis.router)
app.include_router(projects.router)
app.include_router(health.router)


@app.get("/", include_in_schema=False)
def home(request: Request):
    """Render the DevInsight AI dashboard."""
    return templates.TemplateResponse(request, "index.html")
