
"""Health and readiness endpoints."""

from fastapi import APIRouter
from fastapi.responses import JSONResponse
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

    response_data = {
        "status": "ok" if database_ok else "degraded",
        "database": "connected" if database_ok else "unavailable",
        "gemini_configured": GeminiService().is_configured,
    }

    status_code = 200 if database_ok else 503

    return JSONResponse(
        status_code=status_code,
        content=response_data,
    )
