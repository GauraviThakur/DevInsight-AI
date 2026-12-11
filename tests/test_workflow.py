
"""Unit tests for the LangGraph workflow using a fake model adapter."""

from app.agents.workflow import investigate_code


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
