
"""Application service coordinating code analysis and persistence."""

from sqlalchemy.orm import Session

from app.agents.workflow import investigate_code
from app.models.entities import Analysis
from app.services.gemini_service import GeminiService
from app.services.rag_service import retrieve_project_context


def run_analysis(
    db: Session,
    code: str,
    filename: str,
    focus: str,
    gemini: GeminiService,
    project_id: int | None = None,
) -> tuple[Analysis, dict]:
    """Run code investigation, persist its report and return both objects."""
    context = (
        retrieve_project_context(db, project_id, code[:2000], gemini)
        if project_id
        else []
    )

    report = investigate_code(code, filename, focus, gemini, context)

    record = Analysis(
        project_id=project_id,
        source_name=filename,
        report=report,
        status="completed",
    )

    try:
        db.add(record)
        db.commit()
        db.refresh(record)

    except Exception:
        db.rollback()
        raise

    return record, report
