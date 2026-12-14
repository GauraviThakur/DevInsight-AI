
"""Unit tests for the LangGraph workflow using a fake model adapter."""

import pytest

from app.agents.workflow import (
    _deduplicate_findings,
    investigate_code,
)


class FakeGemini:
    """Minimal fake Gemini adapter for deterministic workflow tests."""

    is_configured = False


class ConfiguredFakeGemini:
    """Fake Gemini adapter that returns a predefined review."""

    is_configured = True

    def generate(self, prompt: str) -> str:
        """Return a predictable Gemini response."""
        return """
        {
            "summary": "AI code review completed.",
            "findings": [
                {
                    "title": "Missing function docstring",
                    "severity": "low",
                    "category": "documentation",
                    "explanation": "Function has no docstring.",
                    "recommendation": "Add a docstring.",
                    "line": 1
                },
                {
                    "title": "Potential ZeroDivisionError",
                    "severity": "medium",
                    "category": "reliability",
                    "explanation": "Division by zero is possible.",
                    "recommendation": "Handle empty input.",
                    "line": 2
                }
            ],
            "suggested_code": "",
            "tests": [],
            "limitations": []
        }
        """


class MalformedFindingsGemini:
    """Fake Gemini adapter that returns malformed finding entries."""

    is_configured = True

    def generate(self, prompt: str) -> str:
        """Return a review containing both valid and invalid findings."""
        return """
        {
            "summary": "Review completed.",
            "findings": [
                null,
                "Invalid finding",
                {
                    "title": "Potential reliability issue",
                    "severity": "medium",
                    "category": "reliability",
                    "explanation": "A possible runtime issue.",
                    "recommendation": "Add validation.",
                    "line": 2
                }
            ],
            "suggested_code": "",
            "tests": [],
            "limitations": []
        }
        """


def test_workflow_returns_static_report_without_api_key():
    """Verify the graph completes when Gemini is not configured."""
    report = investigate_code(
        "def hello():\n    return 'hi'\n",
        "demo.py",
        "general",
        FakeGemini(),
    )

    assert "summary" in report
    assert any(
        "Gemini is not configured" in item
        for item in report["limitations"]
    )
    assert isinstance(report["findings"], list)


def test_workflow_removes_duplicate_findings():
    """Verify identical static and AI findings are not repeated."""
    report = investigate_code(
        "def calculate_average(numbers):\n"
        "    return sum(numbers) / len(numbers)\n",
        "demo.py",
        "general",
        ConfiguredFakeGemini(),
    )

    docstring_findings = [
        finding
        for finding in report["findings"]
        if finding["title"] == "Missing function docstring"
    ]

    assert len(docstring_findings) == 1


def test_workflow_preserves_different_findings():
    """Verify different issues are retained in the final report."""
    report = investigate_code(
        "def calculate_average(numbers):\n"
        "    return sum(numbers) / len(numbers)\n",
        "demo.py",
        "general",
        ConfiguredFakeGemini(),
    )

    titles = [finding["title"] for finding in report["findings"]]

    assert "Missing function docstring" in titles
    assert "Potential ZeroDivisionError" in titles


def test_workflow_preserves_same_issue_on_different_lines():
    """Verify identical issue types at different lines are retained."""
    report = investigate_code(
        "def first():\n"
        "    return 1\n"
        "\n"
        "def second():\n"
        "    return 2\n",
        "demo.py",
        "general",
        FakeGemini(),
    )

    docstring_findings = [
        finding
        for finding in report["findings"]
        if finding["title"] == "Missing function docstring"
    ]

    assert len(docstring_findings) == 2
    assert {finding["line"] for finding in docstring_findings} == {1, 4}


def test_workflow_ignores_malformed_ai_findings():
    """Verify malformed AI findings do not crash the workflow."""
    report = investigate_code(
        "def hello():\n    return 'hi'\n",
        "demo.py",
        "general",
        MalformedFindingsGemini(),
    )

    ai_finding = [
        finding
        for finding in report["findings"]
        if finding["title"] == "Potential reliability issue"
    ]

    assert len(ai_finding) == 1
    assert all(
        isinstance(finding, dict)
        for finding in report["findings"]
    )


@pytest.mark.parametrize(
    ("static_finding", "ai_finding"),
    [
        (
            {
                "title": "Missing Function Docstring",
                "category": "Documentation",
                "line": 5,
                "file_path": "src/calculator.py",
            },
            {
                "title": "missing function docstring",
                "category": "documentation",
                "line": 5,
                "file_path": "src/calculator.py",
            },
        ),
        (
            {
                "title": "Missing type annotation",
                "category": "Type Safety",
                "line": 8,
                "file_path": "src/calculator.py",
            },
            {
                "title": "Missing type annotation",
                "category": "type safety",
                "line": 8,
                "file_path": "src/calculator.py",
            },
        ),
        (
            {
                "title": "Missing function docstring",
                "category": "documentation",
                "line": 5,
                "file_path": "src\\calculator.py",
            },
            {
                "title": "Missing function docstring",
                "category": "documentation",
                "line": 5,
                "file_path": "src/calculator.py",
            },
        ),
    ],
)
def test_deduplicate_findings_normalizes_identifying_fields(
    static_finding,
    ai_finding,
):
    """Verify capitalization and path separator differences are normalized."""
    findings = _deduplicate_findings(
        [static_finding],
        [ai_finding],
        "demo.py",
    )

    assert len(findings) == 1
    assert findings[0] is static_finding


@pytest.mark.parametrize(
    "finding",
    [
        {
            "title": "Missing function docstring",
            "category": "documentation",
            "file_path": "src/calculator.py",
        },
        {
            "title": "Missing function docstring",
            "category": "documentation",
            "line": None,
            "file_path": "src/calculator.py",
        },
    ],
)
def test_deduplicate_findings_preserves_findings_without_line_numbers(
    finding,
):
    """Verify findings without valid line numbers are preserved."""
    findings = _deduplicate_findings(
        [finding],
        [finding.copy()],
        "demo.py",
    )

    assert len(findings) == 2


class InvalidStructureGemini:
    """Fake Gemini adapter returning valid JSON with invalid field types."""

    is_configured = True

    def generate(self, prompt: str) -> str:
        """Return structurally invalid review data."""
        return """
        {
            "summary": 123,
            "findings": "No findings",
            "suggested_code": null,
            "tests": "Add tests",
            "limitations": null
        }
        """


def test_workflow_handles_invalid_ai_response_field_types():
    """Verify invalid AI response fields are replaced with safe defaults."""
    report = investigate_code(
        "def hello():\n    return 'hi'\n",
        "demo.py",
        "general",
        InvalidStructureGemini(),
    )

    assert isinstance(report["summary"], str)
    assert isinstance(report["findings"], list)
    assert isinstance(report["suggested_code"], str)
    assert isinstance(report["tests"], list)
    assert isinstance(report["limitations"], list)


class InvalidFindingStructureGemini:
    """Fake Gemini adapter returning findings with invalid field types."""

    is_configured = True

    def generate(self, prompt: str) -> str:
        """Return a review containing malformed and valid findings."""
        return """
        {
            "summary": "Review completed.",
            "findings": [
                {
                    "title": 123,
                    "severity": "unknown",
                    "category": "reliability",
                    "explanation": "Invalid title and severity.",
                    "recommendation": "Fix the issue.",
                    "line": "five"
                },
                {
                    "title": "Potential reliability issue",
                    "severity": "medium",
                    "category": "reliability",
                    "explanation": "A possible runtime issue.",
                    "recommendation": "Add validation.",
                    "line": 2
                }
            ],
            "suggested_code": "",
            "tests": [],
            "limitations": []
        }
        """


def test_workflow_discards_ai_findings_with_invalid_structure():
    """Verify malformed AI findings are discarded."""
    report = investigate_code(
        "def hello():\n    return 'hi'\n",
        "demo.py",
        "general",
        InvalidFindingStructureGemini(),
    )

    ai_findings = [
        finding
        for finding in report["findings"]
        if finding.get("title") == "Potential reliability issue"
    ]

    assert len(ai_findings) == 1
    assert all(
        isinstance(finding.get("title"), str)
        and isinstance(finding.get("severity"), str)
        and isinstance(finding.get("category"), str)
        and isinstance(finding.get("explanation"), str)
        and isinstance(finding.get("recommendation"), str)
        and (
            finding.get("line") is None
            or (
                isinstance(finding.get("line"), int)
                and not isinstance(finding.get("line"), bool)
            )
        )
        for finding in report["findings"]
    )
