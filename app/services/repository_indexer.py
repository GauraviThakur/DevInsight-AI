
"""Secure ZIP ingestion and Python code chunk extraction."""

import ast
import io
import ntpath
import stat
import zipfile
import zlib
from pathlib import PurePosixPath

from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.models.entities import Project, CodeChunk
from app.services.gemini_service import GeminiService


ALLOWED_SUFFIXES = {".py"}

IGNORED_PARTS = {
    ".git",
    ".venv",
    "venv",
    "__pycache__",
    "node_modules",
    "dist",
    "build",
}

MAX_UNCOMPRESSED_ARCHIVE_SIZE = 50 * 1024 * 1024
MAX_ARCHIVE_ENTRIES = 1000
MAX_COMPRESSION_RATIO = 100


def _safe_zip_path(name: str) -> bool:
    """Return true only for safe relative paths inside the project root."""

    if not name or "\x00" in name:
        return False

    normalized_name = name.replace("\\", "/")

    if normalized_name.startswith("/"):
        return False

    windows_path = ntpath.splitdrive(name)

    if windows_path[0]:
        return False

    path_parts = normalized_name.split("/")

    if any(part in {"", ".", ".."} for part in path_parts):
        return False

    path = PurePosixPath(normalized_name)

    return (
        not path.is_absolute()
        and not any(part in IGNORED_PARTS for part in path.parts)
    )


def _get_zip_entry_type(info: zipfile.ZipInfo) -> int:
    """Return the Unix file type stored in ZIP metadata, if available."""

    if info.create_system != 3:
        return 0

    mode = info.external_attr >> 16
    return stat.S_IFMT(mode)


def _is_safe_zip_entry(info: zipfile.ZipInfo) -> bool:
    """Allow regular files and directories, rejecting special file types."""

    entry_type = _get_zip_entry_type(info)

    return entry_type in {
        0,
        stat.S_IFREG,
        stat.S_IFDIR,
    }


def _is_zip_directory(info: zipfile.ZipInfo) -> bool:
    """Identify directory entries using ZIP names or Unix metadata."""

    return (
        info.is_dir()
        or _get_zip_entry_type(info) == stat.S_IFDIR
    )


def _extract_chunks(source: str, file_path: str) -> list[dict]:
    """Split Python source into class/function chunks, falling back to file chunks."""

    try:
        tree = ast.parse(source)

    except SyntaxError:
        return (
            [{"symbol": "module (syntax error)", "content": source[:12000]}]
            if source.strip()
            else []
        )

    chunks = []

    for node in tree.body:
        if isinstance(
            node,
            (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef),
        ):
            start = node.lineno
            end = getattr(node, "end_lineno", start)

            lines = source.splitlines()
            snippet = "\n".join(lines[start - 1:end])

            chunks.append(
                {
                    "symbol": getattr(node, "name", "symbol"),
                    "content": snippet[:12000],
                }
            )

    if not chunks and source.strip():
        chunks.append(
            {
                "symbol": "module",
                "content": source[:12000],
            }
        )

    return chunks


def index_zip_project(
    db: Session,
    archive_bytes: bytes,
    project_name: str,
    gemini: GeminiService,
) -> Project:
    """Validate a ZIP archive, parse Python files and store chunks and embeddings.

    Uploaded source is never extracted to disk or executed.
    """

    settings = get_settings()

    if len(archive_bytes) > settings.max_upload_mb * 1024 * 1024:
        raise ValueError(
            f"Upload exceeds the {settings.max_upload_mb} MB limit."
        )

    try:
        archive = zipfile.ZipFile(io.BytesIO(archive_bytes))

    except zipfile.BadZipFile as exc:
        raise ValueError(
            "The uploaded file is not a valid ZIP archive."
        ) from exc

    with archive:
        archive_entries = archive.infolist()

        if len(archive_entries) > MAX_ARCHIVE_ENTRIES:
            raise ValueError(
                f"ZIP archive exceeds the maximum limit of "
                f"{MAX_ARCHIVE_ENTRIES} entries."
            )

        total_uncompressed_size = sum(
            info.file_size for info in archive_entries
        )

        if total_uncompressed_size > MAX_UNCOMPRESSED_ARCHIVE_SIZE:
            raise ValueError(
                "ZIP archive exceeds the maximum total uncompressed size of 50 MB."
            )

        for info in archive_entries:
            if not _is_safe_zip_entry(info):
                raise ValueError(
                    "ZIP archive contains an unsupported special file entry."
                )

            if info.file_size == 0:
                continue

            if info.compress_size == 0:
                raise ValueError(
                    "ZIP archive contains an entry with an invalid compression ratio."
                )

            compression_ratio = info.file_size / info.compress_size

            if compression_ratio > MAX_COMPRESSION_RATIO:
                raise ValueError(
                    "ZIP archive exceeds the maximum compression ratio of "
                    f"{MAX_COMPRESSION_RATIO}:1."
                )

        project = Project(
            name=project_name[:160],
            description="Indexed Python source repository",
        )

        db.add(project)
        db.flush()

        accepted = 0
        processed_paths = set()

        for info in archive_entries:
            if _is_zip_directory(info) or not _safe_zip_path(info.filename):
                continue

            # Normalize Windows-style separators before processing the path.
            normalized_name = info.filename.replace("\\", "/")
            path = PurePosixPath(normalized_name)

            if path.suffix.lower() not in ALLOWED_SUFFIXES:
                continue

            normalized_path = path.as_posix()

            if normalized_path in processed_paths:
                continue

            processed_paths.add(normalized_path)

            if info.file_size > 1_000_000:
                continue

            if accepted >= settings.max_files_per_project:
                break

            try:
                raw = archive.read(info)

            except (
                zipfile.BadZipFile,
                RuntimeError,
                NotImplementedError,
                EOFError,
                zlib.error,
            ) as exc:
                db.rollback()

                raise ValueError(
                    "ZIP archive contains a corrupt or unreadable entry."
                ) from exc

            source = raw.decode("utf-8", errors="replace")

            chunks = _extract_chunks(source, normalized_path)

            if not chunks:
                continue

            for chunk in chunks:
                vector = None

                if gemini.is_configured:
                    try:
                        vector = gemini.embed(chunk["content"][:8000])

                    except Exception:
                        vector = None

                db.add(
                    CodeChunk(
                        project_id=project.id,
                        file_path=normalized_path,
                        symbol=chunk["symbol"],
                        content=chunk["content"],
                        embedding=vector,
                    )
                )

            accepted += 1

        if accepted == 0:
            db.rollback()

            raise ValueError(
                "No eligible Python (.py) source files were found in the ZIP."
            )

        db.commit()
        db.refresh(project)

        return project
