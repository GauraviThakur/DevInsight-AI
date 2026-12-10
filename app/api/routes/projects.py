"""HTTP endpoints for repository upload, indexing and contextual analysis."""

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.db.session import get_db
from app.models.entities import Project, CodeChunk
from app.services.repository_indexer import index_zip_project
from app.services.gemini_service import GeminiService
from app.services.analysis_service import run_analysis
from app.core.config import get_settings

router = APIRouter(prefix="/api/projects", tags=["projects"])


@router.post("/upload")
async def upload_project(
    file: UploadFile = File(...),
    name: str = Form(...),
    db: Session = Depends(get_db),
):
    """Upload a ZIP repository and index eligible Python source files."""
    if not file.filename or not file.filename.lower().endswith(".zip"):
        raise HTTPException(status_code=400, detail="Upload a .zip archive.")
    content = await file.read(get_settings().max_upload_mb * 1024 * 1024 + 1)
    try:
        project = index_zip_project(db, content, name, GeminiService())
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return {"project_id": project.id, "name": project.name, "indexed_files": db.scalar(
        select(CodeChunk.id).where(CodeChunk.project_id == project.id).limit(1)
    ) is not None}


@router.get("")
def list_projects(db: Session = Depends(get_db)):
    """List indexed projects with their source-chunk counts."""
    projects = db.scalars(select(Project).order_by(Project.created_at.desc())).all()
    return [{"id": p.id, "name": p.name, "created_at": p.created_at, "chunk_count": len(p.files)} for p in projects]


@router.get("/{project_id}/files")
def list_project_files(project_id: int, db: Session = Depends(get_db)):
    """List unique source paths indexed for a project."""
    project = db.get(Project, project_id)
    if not project:
        raise HTTPException(status_code=404, detail="Project not found.")
    rows = db.scalars(select(CodeChunk.file_path).where(CodeChunk.project_id == project_id).distinct()).all()
    return {"project_id": project_id, "files": rows}


@router.post("/{project_id}/analyze")
def analyze_project_file(project_id: int, payload: dict, db: Session = Depends(get_db)):
    """Analyze supplied source code with relevant indexed repository context."""
    project = db.get(Project, project_id)
    if not project:
        raise HTTPException(status_code=404, detail="Project not found.")
    code = payload.get("code", "")
    if not isinstance(code, str) or not code.strip() or len(code) > 50000:
        raise HTTPException(status_code=400, detail="Provide non-empty code up to 50,000 characters.")
    filename = str(payload.get("filename", "repository-snippet.py"))[:250]
    focus = str(payload.get("focus", "general"))[:80]
    try:
        record, report = run_analysis(db, code, filename, focus, GeminiService(), project_id)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Analysis failed: {type(exc).__name__}") from exc
    return {"analysis_id": record.id, **report}
