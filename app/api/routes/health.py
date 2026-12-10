"""Health and readiness endpoints."""

from fastapi import APIRouter
from sqlalchemy import text
from app.db.session import engine
from app.services.gemini_service import GeminiService

router = APIRouter(prefix="/api", tags=["system"])


@router.get("/health")
def health():
    """Report application, database and Gemini configuration status."""
    database_ok = False
    try:
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))
        database_ok = True
    except Exception:
        pass
    return {
        "status": "ok" if database_ok else "degraded",
        "database": "connected" if database_ok else "unavailable",
        "gemini_configured": GeminiService().is_configured,
    }
