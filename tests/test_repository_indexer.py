
"""Unit tests for secure repository ZIP indexing."""

import io
import stat
import struct
import zipfile
from unittest.mock import MagicMock, patch

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from app.db.session import Base
from app.models.entities import Project, CodeChunk
from app.services.repository_indexer import (
    MAX_COMPRESSION_RATIO,
    _safe_zip_path,
    index_zip_project,
)


def _create_database():
    """Create an isolated in-memory database for a test."""

    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)

    return engine, sessionmaker(bind=engine)


def _create_gemini():
    """Create a Gemini mock with embedding generation disabled."""

    gemini = MagicMock()
    gemini.is_configured = False

    return gemini


def _create_unix_zip_entry(
    archive: zipfile.ZipFile,
    filename: str,
    content: str,
    file_type: int,
) -> None:
    """Write a ZIP entry with Unix file-type metadata."""

    info = zipfile.ZipInfo(filename)
    info.create_system = 3
    info.external_attr = (file_type | 0o644) << 16

    archive.writestr(info, content)


def test_index_zip_project_rejects_invalid_zip():
    """Verify that an invalid ZIP archive raises a ValueError."""

    db = MagicMock(spec=Session)
    gemini = _create_gemini()

    with pytest.raises(ValueError, match="not a valid ZIP archive"):
        index_zip_project(
            db=db,
            archive_bytes=b"This is not a ZIP file",
            project_name="Test Project",
            gemini=gemini,
        )

    db.add.assert_not_called()
    db.commit.assert_not_called()


def test_index_zip_project_stores_python_chunks():
    """Verify that Python files are indexed and stored in the database."""

    engine, SessionLocal = _create_database()
    archive_buffer = io.BytesIO()

    with zipfile.ZipFile(archive_buffer, "w") as archive:
        archive.writestr(
            "src/calculator.py",
            "def add(a, b):\n"
            "    return a + b\n",
        )

    gemini = _create_gemini()

    try:
        with SessionLocal() as db:
            project = index_zip_project(
                db=db,
                archive_bytes=archive_buffer.getvalue(),
                project_name="Calculator Project",
                gemini=gemini,
            )

            assert project.id is not None
            assert project.name == "Calculator Project"

            chunks = (
                db.query(CodeChunk)
                .filter(CodeChunk.project_id == project.id)
                .all()
            )

            assert len(chunks) == 1
            assert chunks[0].file_path == "src/calculator.py"
            assert chunks[0].symbol == "add"
            assert "return a + b" in chunks[0].content
            assert chunks[0].embedding is None

    finally:
        Base.metadata.drop_all(engine)
        engine.dispose()


def test_index_zip_project_normalizes_windows_style_paths():
    """Verify Windows-style ZIP paths are stored using POSIX separators."""

    engine, SessionLocal = _create_database()
    archive_buffer = io.BytesIO()

    with zipfile.ZipFile(archive_buffer, "w") as archive:
        archive.writestr(
            r"src\calculator.py",
            "def add(a, b):\n    return a + b\n",
        )

    try:
        with SessionLocal() as db:
            project = index_zip_project(
                db=db,
                archive_bytes=archive_buffer.getvalue(),
                project_name="Windows Path Test",
                gemini=_create_gemini(),
            )

            chunks = (
                db.query(CodeChunk)
                .filter(CodeChunk.project_id == project.id)
                .all()
            )

            assert len(chunks) == 1
            assert chunks[0].file_path == "src/calculator.py"
            assert chunks[0].symbol == "add"

    finally:
        Base.metadata.drop_all(engine)
        engine.dispose()


def test_index_zip_project_rejects_archive_without_python_files():
    """Verify that an archive without Python files is rejected."""

    engine, SessionLocal = _create_database()
    archive_buffer = io.BytesIO()

    with zipfile.ZipFile(archive_buffer, "w") as archive:
        archive.writestr("README.txt", "Project documentation")
        archive.writestr("index.html", "<html></html>")
        archive.writestr("config.json", '{"name": "test"}')

    try:
        with SessionLocal() as db:
            with pytest.raises(ValueError, match="No eligible Python"):
                index_zip_project(
                    db=db,
                    archive_bytes=archive_buffer.getvalue(),
                    project_name="No Python Project",
                    gemini=_create_gemini(),
                )

            assert db.query(Project).count() == 0
            assert db.query(CodeChunk).count() == 0

    finally:
        Base.metadata.drop_all(engine)
        engine.dispose()


def test_index_zip_project_ignores_unwanted_directories():
    """Verify that Python files inside ignored directories are skipped."""

    engine, SessionLocal = _create_database()
    archive_buffer = io.BytesIO()

    with zipfile.ZipFile(archive_buffer, "w") as archive:
        archive.writestr("src/main.py", "def main():\n    return 'Hello'")
        archive.writestr(".venv/lib/fake.py", "def fake(): pass")
        archive.writestr(".git/hooks/fake.py", "def fake(): pass")
        archive.writestr("node_modules/package/fake.py", "def fake(): pass")
        archive.writestr("dist/fake.py", "def fake(): pass")
        archive.writestr("build/fake.py", "def fake(): pass")
        archive.writestr("__pycache__/fake.py", "def fake(): pass")

    try:
        with SessionLocal() as db:
            project = index_zip_project(
                db=db,
                archive_bytes=archive_buffer.getvalue(),
                project_name="Ignore Directory Test",
                gemini=_create_gemini(),
            )

            chunks = (
                db.query(CodeChunk)
                .filter(CodeChunk.project_id == project.id)
                .all()
            )

            assert len(chunks) == 1
            assert chunks[0].file_path == "src/main.py"
            assert chunks[0].symbol == "main"

    finally:
        Base.metadata.drop_all(engine)
        engine.dispose()


def test_index_zip_project_rejects_unsafe_paths():
    """Verify that files with unsafe paths are not indexed."""

    engine, SessionLocal = _create_database()
    archive_buffer = io.BytesIO()

    with zipfile.ZipFile(archive_buffer, "w") as archive:
        archive.writestr("src/main.py", "def main():\n    return 'Hello'")
        archive.writestr("../../outside.py", "def outside(): pass")
        archive.writestr("/absolute/path.py", "def absolute(): pass")

    try:
        with SessionLocal() as db:
            project = index_zip_project(
                db=db,
                archive_bytes=archive_buffer.getvalue(),
                project_name="Path Security Test",
                gemini=_create_gemini(),
            )

            chunks = (
                db.query(CodeChunk)
                .filter(CodeChunk.project_id == project.id)
                .all()
            )

            assert len(chunks) == 1
            assert chunks[0].file_path == "src/main.py"

    finally:
        Base.metadata.drop_all(engine)
        engine.dispose()


def test_index_zip_project_rejects_oversized_upload():
    """Verify that uploads exceeding the configured size limit are rejected."""

    db = MagicMock(spec=Session)
    mock_settings = MagicMock()
    mock_settings.max_upload_mb = 1

    with patch(
        "app.services.repository_indexer.get_settings",
        return_value=mock_settings,
    ):
        with pytest.raises(ValueError, match="Upload exceeds the 1 MB limit"):
            index_zip_project(
                db=db,
                archive_bytes=b"x" * (1024 * 1024 + 1),
                project_name="Oversized Project",
                gemini=_create_gemini(),
            )

    db.add.assert_not_called()
    db.commit.assert_not_called()


def test_index_zip_project_respects_maximum_file_limit():
    """Verify that indexing stops at the configured Python file limit."""

    engine, SessionLocal = _create_database()
    archive_buffer = io.BytesIO()

    with zipfile.ZipFile(archive_buffer, "w") as archive:
        archive.writestr("file1.py", "def first():\n    return 1")
        archive.writestr("file2.py", "def second():\n    return 2")
        archive.writestr("file3.py", "def third():\n    return 3")

    mock_settings = MagicMock()
    mock_settings.max_upload_mb = 20
    mock_settings.max_files_per_project = 2

    try:
        with patch(
            "app.services.repository_indexer.get_settings",
            return_value=mock_settings,
        ):
            with SessionLocal() as db:
                project = index_zip_project(
                    db=db,
                    archive_bytes=archive_buffer.getvalue(),
                    project_name="File Limit Test",
                    gemini=_create_gemini(),
                )

                chunks = (
                    db.query(CodeChunk)
                    .filter(CodeChunk.project_id == project.id)
                    .all()
                )

                indexed_files = {chunk.file_path for chunk in chunks}

                assert len(indexed_files) == 2
                assert indexed_files == {"file1.py", "file2.py"}

    finally:
        Base.metadata.drop_all(engine)
        engine.dispose()


def test_index_zip_project_handles_python_syntax_errors():
    """Verify that Python files with syntax errors are stored as fallback chunks."""

    engine, SessionLocal = _create_database()

    invalid_source = "def broken(:\n    return 'invalid syntax'\n"
    archive_buffer = io.BytesIO()

    with zipfile.ZipFile(archive_buffer, "w") as archive:
        archive.writestr("src/broken.py", invalid_source)

    try:
        with SessionLocal() as db:
            project = index_zip_project(
                db=db,
                archive_bytes=archive_buffer.getvalue(),
                project_name="Syntax Error Test",
                gemini=_create_gemini(),
            )

            chunks = (
                db.query(CodeChunk)
                .filter(CodeChunk.project_id == project.id)
                .all()
            )

            assert len(chunks) == 1
            assert chunks[0].file_path == "src/broken.py"
            assert chunks[0].symbol == "module (syntax error)"
            assert chunks[0].content == invalid_source

    finally:
        Base.metadata.drop_all(engine)
        engine.dispose()


def test_index_zip_project_continues_when_embedding_fails():
    """Verify that indexing succeeds when Gemini embedding generation fails."""

    engine, SessionLocal = _create_database()
    archive_buffer = io.BytesIO()

    with zipfile.ZipFile(archive_buffer, "w") as archive:
        archive.writestr(
            "src/calculator.py",
            "def multiply(a, b):\n    return a * b\n",
        )

    gemini = MagicMock()
    gemini.is_configured = True
    gemini.embed.side_effect = RuntimeError("Gemini API unavailable")

    try:
        with SessionLocal() as db:
            project = index_zip_project(
                db=db,
                archive_bytes=archive_buffer.getvalue(),
                project_name="Embedding Failure Test",
                gemini=gemini,
            )

            chunks = (
                db.query(CodeChunk)
                .filter(CodeChunk.project_id == project.id)
                .all()
            )

            assert project.id is not None
            assert len(chunks) == 1
            assert chunks[0].symbol == "multiply"
            assert "return a * b" in chunks[0].content
            assert chunks[0].embedding is None

            gemini.embed.assert_called_once()

    finally:
        Base.metadata.drop_all(engine)
        engine.dispose()


def test_index_zip_project_rejects_excessive_uncompressed_size():
    """Verify that ZIP archives exceeding the total uncompressed size limit are rejected."""

    engine, SessionLocal = _create_database()
    archive_buffer = io.BytesIO()

    with zipfile.ZipFile(
        archive_buffer,
        "w",
        compression=zipfile.ZIP_DEFLATED,
    ) as archive:
        archive.writestr("large_file.py", "A" * (51 * 1024 * 1024))

    try:
        with SessionLocal() as db:
            with pytest.raises(ValueError, match="uncompressed"):
                index_zip_project(
                    db=db,
                    archive_bytes=archive_buffer.getvalue(),
                    project_name="Large Archive Test",
                    gemini=_create_gemini(),
                )

    finally:
        Base.metadata.drop_all(engine)
        engine.dispose()


def test_index_zip_project_rejects_too_many_archive_entries():
    """Verify that ZIP archives exceeding the entry limit are rejected."""

    engine, SessionLocal = _create_database()
    archive_buffer = io.BytesIO()

    with zipfile.ZipFile(archive_buffer, "w") as archive:
        for index in range(1001):
            archive.writestr(f"src/file_{index}.txt", "sample content")

    try:
        with SessionLocal() as db:
            with pytest.raises(ValueError, match="entries"):
                index_zip_project(
                    db=db,
                    archive_bytes=archive_buffer.getvalue(),
                    project_name="Too Many Entries Test",
                    gemini=_create_gemini(),
                )

    finally:
        Base.metadata.drop_all(engine)
        engine.dispose()


def test_index_zip_project_rejects_corrupted_entry_and_rolls_back():
    """Verify corrupted ZIP entries cause indexing to fail without partial data."""

    engine, SessionLocal = _create_database()
    archive_buffer = io.BytesIO()

    with zipfile.ZipFile(
        archive_buffer,
        "w",
        compression=zipfile.ZIP_STORED,
    ) as archive:
        archive.writestr("src/good.py", "def good():\n    return True\n")
        archive.writestr(
            "src/corrupted.py",
            "def corrupted():\n    return False\n",
        )
        corrupted_info = archive.getinfo("src/corrupted.py")

    archive_bytes = bytearray(archive_buffer.getvalue())

    filename_length, extra_length = struct.unpack_from(
        "<HH",
        archive_bytes,
        corrupted_info.header_offset + 26,
    )

    data_offset = (
        corrupted_info.header_offset
        + 30
        + filename_length
        + extra_length
    )

    archive_bytes[data_offset] ^= 0xFF

    try:
        with SessionLocal() as db:
            with pytest.raises(ValueError, match="corrupt"):
                index_zip_project(
                    db=db,
                    archive_bytes=bytes(archive_bytes),
                    project_name="Corrupted ZIP Test",
                    gemini=_create_gemini(),
                )

            assert db.query(Project).count() == 0
            assert db.query(CodeChunk).count() == 0

    finally:
        Base.metadata.drop_all(engine)
        engine.dispose()


def test_index_zip_project_skips_empty_files_when_applying_file_limit():
    """Verify empty Python files do not consume the indexing file limit."""

    engine, SessionLocal = _create_database()
    archive_buffer = io.BytesIO()

    with zipfile.ZipFile(archive_buffer, "w") as archive:
        archive.writestr("empty1.py", "")
        archive.writestr("empty2.py", "   \n  ")
        archive.writestr(
            "calculator.py",
            "def add(a, b):\n    return a + b\n",
        )

    mock_settings = MagicMock()
    mock_settings.max_upload_mb = 20
    mock_settings.max_files_per_project = 1

    try:
        with patch(
            "app.services.repository_indexer.get_settings",
            return_value=mock_settings,
        ):
            with SessionLocal() as db:
                project = index_zip_project(
                    db=db,
                    archive_bytes=archive_buffer.getvalue(),
                    project_name="Empty Files Test",
                    gemini=_create_gemini(),
                )

                chunks = (
                    db.query(CodeChunk)
                    .filter(CodeChunk.project_id == project.id)
                    .all()
                )

                assert len(chunks) == 1
                assert chunks[0].file_path == "calculator.py"
                assert chunks[0].symbol == "add"

    finally:
        Base.metadata.drop_all(engine)
        engine.dispose()


def test_index_zip_project_rejects_archive_containing_only_empty_python_files():
    """Verify archives containing only empty Python files are rejected."""

    engine, SessionLocal = _create_database()
    archive_buffer = io.BytesIO()

    with zipfile.ZipFile(archive_buffer, "w") as archive:
        archive.writestr("empty1.py", "")
        archive.writestr("empty2.py", "   \n  ")

    try:
        with SessionLocal() as db:
            with pytest.raises(ValueError, match="No eligible Python"):
                index_zip_project(
                    db=db,
                    archive_bytes=archive_buffer.getvalue(),
                    project_name="Empty Python Project",
                    gemini=_create_gemini(),
                )

            assert db.query(Project).count() == 0
            assert db.query(CodeChunk).count() == 0

    finally:
        Base.metadata.drop_all(engine)
        engine.dispose()


def test_index_zip_project_skips_duplicate_file_paths():
    """Verify duplicate Python paths in a ZIP archive are indexed only once."""

    engine, SessionLocal = _create_database()
    archive_buffer = io.BytesIO()

    with zipfile.ZipFile(archive_buffer, "w") as archive:
        archive.writestr(
            "src/calculator.py",
            "def add(a, b):\n    return a + b\n",
        )
        archive.writestr(
            "src/calculator.py",
            "def subtract(a, b):\n    return a - b\n",
        )

    try:
        with SessionLocal() as db:
            project = index_zip_project(
                db=db,
                archive_bytes=archive_buffer.getvalue(),
                project_name="Duplicate File Test",
                gemini=_create_gemini(),
            )

            chunks = (
                db.query(CodeChunk)
                .filter(CodeChunk.project_id == project.id)
                .all()
            )

            assert len(chunks) == 1
            assert chunks[0].file_path == "src/calculator.py"
            assert chunks[0].symbol == "add"
            assert "return a + b" in chunks[0].content

    finally:
        Base.metadata.drop_all(engine)
        engine.dispose()


def test_index_zip_project_rejects_excessive_compression_ratio():
    """Verify ZIP entries exceeding the compression ratio limit are rejected."""

    engine, SessionLocal = _create_database()
    archive_buffer = io.BytesIO()

    with zipfile.ZipFile(
        archive_buffer,
        "w",
        compression=zipfile.ZIP_DEFLATED,
    ) as archive:
        archive.writestr("src/compressed.py", "A" * 200_000)
        info = archive.getinfo("src/compressed.py")

    assert info.file_size / info.compress_size > MAX_COMPRESSION_RATIO

    try:
        with SessionLocal() as db:
            with pytest.raises(
                ValueError,
                match="maximum compression ratio",
            ):
                index_zip_project(
                    db=db,
                    archive_bytes=archive_buffer.getvalue(),
                    project_name="Compression Ratio Test",
                    gemini=_create_gemini(),
                )

            assert db.query(Project).count() == 0
            assert db.query(CodeChunk).count() == 0

    finally:
        Base.metadata.drop_all(engine)
        engine.dispose()


def test_index_zip_project_rejects_symbolic_links():
    """Verify symbolic links in Unix ZIP archives are rejected."""

    engine, SessionLocal = _create_database()
    archive_buffer = io.BytesIO()

    with zipfile.ZipFile(archive_buffer, "w") as archive:
        _create_unix_zip_entry(
            archive,
            "src/link.py",
            "src/real.py",
            stat.S_IFLNK,
        )
        archive.writestr("src/real.py", "def real():\n    return True")

    try:
        with SessionLocal() as db:
            with pytest.raises(ValueError, match="special file"):
                index_zip_project(
                    db=db,
                    archive_bytes=archive_buffer.getvalue(),
                    project_name="Symbolic Link Test",
                    gemini=_create_gemini(),
                )

            assert db.query(Project).count() == 0
            assert db.query(CodeChunk).count() == 0

    finally:
        Base.metadata.drop_all(engine)
        engine.dispose()


def test_index_zip_project_rejects_fifo_entries():
    """Verify FIFO entries in Unix ZIP archives are rejected."""

    engine, SessionLocal = _create_database()
    archive_buffer = io.BytesIO()

    with zipfile.ZipFile(archive_buffer, "w") as archive:
        _create_unix_zip_entry(
            archive,
            "src/pipe.py",
            "not a regular file",
            stat.S_IFIFO,
        )

    try:
        with SessionLocal() as db:
            with pytest.raises(ValueError, match="special file"):
                index_zip_project(
                    db=db,
                    archive_bytes=archive_buffer.getvalue(),
                    project_name="FIFO Test",
                    gemini=_create_gemini(),
                )

            assert db.query(Project).count() == 0
            assert db.query(CodeChunk).count() == 0

    finally:
        Base.metadata.drop_all(engine)
        engine.dispose()


def test_index_zip_project_accepts_regular_unix_python_files():
    """Verify regular Unix ZIP file entries remain supported."""

    engine, SessionLocal = _create_database()
    archive_buffer = io.BytesIO()

    with zipfile.ZipFile(archive_buffer, "w") as archive:
        _create_unix_zip_entry(
            archive,
            "src/main.py",
            "def main():\n    return True",
            stat.S_IFREG,
        )

    try:
        with SessionLocal() as db:
            project = index_zip_project(
                db=db,
                archive_bytes=archive_buffer.getvalue(),
                project_name="Regular Unix File Test",
                gemini=_create_gemini(),
            )

            chunks = (
                db.query(CodeChunk)
                .filter(CodeChunk.project_id == project.id)
                .all()
            )

            assert len(chunks) == 1
            assert chunks[0].file_path == "src/main.py"
            assert chunks[0].symbol == "main"

    finally:
        Base.metadata.drop_all(engine)
        engine.dispose()


@pytest.mark.parametrize(
    "filename",
    [
        "",
        "../outside.py",
        "src/../outside.py",
        "/absolute/path.py",
        r"C:\project\main.py",
        "C:/project/main.py",
        r"\\server\share\main.py",
        "//server/share/main.py",
        "src//main.py",
        "src/./main.py",
        "src/\x00main.py",
    ],
)
def test_safe_zip_path_rejects_unsafe_filenames(filename):
    """Verify unsafe ZIP filenames are rejected."""

    assert _safe_zip_path(filename) is False


@pytest.mark.parametrize(
    "filename",
    [
        "main.py",
        "src/main.py",
        r"src\main.py",
        "package/utils/helper.py",
    ],
)
def test_safe_zip_path_accepts_safe_filenames(filename):
    """Verify valid relative ZIP filenames are accepted."""

    assert _safe_zip_path(filename) is True
