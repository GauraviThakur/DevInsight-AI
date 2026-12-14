
"""Tests for validating and limiting Gemini workflow responses."""

import json

from app.agents.workflow import _extract_json


def make_finding(line: int | None = 1) -> dict:
    """Create a valid AI-generated finding for testing."""
    return {
        "title": "Potential reliability issue",
        "severity": "medium",
        "category": "reliability",
        "explanation": "A possible runtime issue.",
        "recommendation": "Add input validation.",
        "line": line,
    }


def make_response(**overrides) -> str:
    """Create a valid Gemini response with optional field overrides."""
    response = {
        "summary": "Review completed.",
        "findings": [make_finding()],
        "suggested_code": "",
        "tests": [],
        "limitations": [],
    }
    response.update(overrides)
    return json.dumps(response)


def test_extract_json_rejects_finding_with_line_beyond_source():
    """Verify findings referencing nonexistent source lines are discarded."""
    response = make_response(
        findings=[
            make_finding(1),
            make_finding(3),
            make_finding(None),
        ]
    )

    report = _extract_json(response, source_line_count=2)

    assert len(report["findings"]) == 2
    assert [item["line"] for item in report["findings"]] == [1, None]
    assert any(
        "finding entries" in item
        for item in report["limitations"]
    )


def test_extract_json_limits_number_of_findings():
    """Verify excessive finding entries are limited to 100."""
    response = make_response(
        findings=[make_finding() for _ in range(105)]
    )

    report = _extract_json(response, source_line_count=2)

    assert len(report["findings"]) == 100
    assert any(
        "finding entries" in item
        for item in report["limitations"]
    )


def test_extract_json_limits_summary_and_suggested_code():
    """Verify long summary and suggested code are truncated."""
    response = make_response(
        summary="S" * 4000,
        suggested_code="C" * 30000,
    )

    report = _extract_json(response, source_line_count=2)

    assert len(report["summary"]) == 3000
    assert len(report["suggested_code"]) == 25000


def test_extract_json_limits_tests_and_limitations():
    """Verify test ideas and limitations have count and length limits."""
    response = make_response(
        tests=[
            "T" * 2500,
            "   ",
            *[f"Test idea {index}" for index in range(25)],
        ],
        limitations=[
            "L" * 1500,
            "   ",
            *[f"Limitation {index}" for index in range(25)],
        ],
    )

    report = _extract_json(response, source_line_count=2)

    assert len(report["tests"]) == 20
    assert len(report["tests"][0]) == 2000
    assert all(item.strip() for item in report["tests"])

    assert len(report["limitations"]) == 20
    assert len(report["limitations"][0]) == 1000
    assert all(item.strip() for item in report["limitations"])
