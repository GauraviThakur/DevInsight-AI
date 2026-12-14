
"""HTTP endpoints for snippet and repository code analysis."""

import logging

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.models.entities import Analysis
from app.schemas.analysis import AnalyzeRequest
from app.services.analysis_service import run_analysis
from app.services.gemini_service import GeminiService


logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api", tags=["analysis"])


@router.post("/analyze")
def analyze_snippet(payload: AnalyzeRequest, db: Session = Depends(get_db)):
    """Analyze pasted Python code and return a persisted investigation report."""
    try:
        gemini = GeminiService()

        record, report = run_analysis(
            db,
            payload.code,
            payload.filename,
            payload.focus,
            gemini,
            payload.project_id,
        )
    except Exception as exc:
        logger.exception("Code analysis failed.")
        raise HTTPException(
            status_code=500,
            detail=f"Analysis failed: {type(exc).__name__}",
        ) from exc

    return {"analysis_id": record.id, **report}


@router.get("/analyses")
def list_analyses(
    limit: int = Query(default=20, ge=1, le=100),
    db: Session = Depends(get_db),
):
    """Return the latest analysis records."""
    records = db.scalars(
        select(Analysis)
        .order_by(Analysis.created_at.desc())
        .limit(limit)
    ).all()

    return [
        {
            "id": item.id,
            "source_name": item.source_name,
            "status": item.status,
            "created_at": item.created_at,
        }
        for item in records
    ]


@router.get("/analyses/{analysis_id}")
def get_analysis(analysis_id: int, db: Session = Depends(get_db)):
    """Return a previously persisted analysis report."""
    record = db.get(Analysis, analysis_id)

    if not record:
        raise HTTPException(
            status_code=404,
            detail="Analysis not found.",
        )

    return {
        "analysis_id": record.id,
        "source_name": record.source_name,
        "created_at": record.created_at,
        **record.report,
    }
