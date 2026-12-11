
"""SQLAlchemy entities for projects, source chunks and analysis history."""

from datetime import datetime, timezone
from typing import Any

from pgvector.sqlalchemy import Vector
from sqlalchemy import DateTime, ForeignKey, Integer, JSON, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.config import get_settings
from app.db.session import Base


class Project(Base):
    """An uploaded source-code project."""

    __tablename__ = "projects"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(160), nullable=False)
    description: Mapped[str] = mapped_column(Text, default="")

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
    )

    files: Mapped[list["CodeChunk"]] = relationship(
        back_populates="project",
        cascade="all, delete-orphan",
    )


class CodeChunk(Base):
    """A source-code chunk and its optional embedding vector."""

    __tablename__ = "code_chunks"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)

    project_id: Mapped[int] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"),
        index=True,
    )

    file_path: Mapped[str] = mapped_column(String(500), nullable=False)
    symbol: Mapped[str] = mapped_column(String(250), default="")
    content: Mapped[str] = mapped_column(Text, nullable=False)

    embedding: Mapped[list[float] | None] = mapped_column(
        Vector(get_settings().embedding_dimensions),
        nullable=True,
    )

    project: Mapped[Project] = relationship(back_populates="files")


class Analysis(Base):
    """Persisted result of a code analysis request."""

    __tablename__ = "analyses"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)

    project_id: Mapped[int | None] = mapped_column(
        ForeignKey("projects.id", ondelete="SET NULL"),
        nullable=True,
    )

    source_name: Mapped[str] = mapped_column(
        String(250),
        default="Pasted snippet",
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
    )

    status: Mapped[str] = mapped_column(String(30), default="completed")
    report: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False)
