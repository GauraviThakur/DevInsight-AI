
"""Unit tests for deterministic Python source analysis."""

import pytest

from app.services.static_analyzer import analyze_python_source


def test_valid_source_extracts_function_and_missing_docstring():
    """Verify that valid source is parsed and undocumented functions are flagged."""
    result = analyze_python_source("def add(a, b):\n    return a + b\n")

    assert result["syntax_valid"] is True
    assert result["functions"][0]["name"] == "add"
    assert any(
        item["category"] == "documentation"
        for item in result["findings"]
    )


def test_syntax_error_is_reported_without_execution():
    """Verify malformed source returns a structured syntax finding."""
    result = analyze_python_source("def broken(:\n    pass")

    assert result["syntax_valid"] is False
    assert result["syntax_error"]["line"] == 1


def test_broad_exception_is_flagged():
    """Verify broad Exception handlers are identified."""
    source = (
        "def work():\n"
        "    try:\n"
        "        run()\n"
        "    except Exception:\n"
        "        pass\n"
    )

    result = analyze_python_source(source)

    assert any(
        item["category"] == "reliability"
        for item in result["findings"]
    )


@pytest.mark.parametrize(
    "exception_handler",
    [
        "except:",
        "except BaseException:",
        "except (ValueError, Exception):",
    ],
)
def test_additional_broad_exception_handlers_are_flagged(exception_handler):
    """Verify additional broad exception handler forms are detected."""
    source = (
        "def work():\n"
        "    try:\n"
        "        run()\n"
        f"    {exception_handler}\n"
        "        pass\n"
    )

    result = analyze_python_source(source)

    reliability_findings = [
        item
        for item in result["findings"]
        if item["category"] == "reliability"
    ]

    assert len(reliability_findings) == 1
    assert reliability_findings[0]["title"] == "Broad exception handler"
