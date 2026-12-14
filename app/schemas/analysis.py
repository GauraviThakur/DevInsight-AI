
"""Pydantic request and response contracts for analysis endpoints."""

from pydantic import BaseModel, Field, field_validator


class AnalyzeRequest(BaseModel):
    """Request body for analyzing a pasted Python snippet."""

    code: str = Field(min_length=1, max_length=50000)
    filename: str = Field(default="snippet.py", max_length=250)
    project_id: int | None = Field(default=None, gt=0)
    focus: str = Field(default="general", max_length=80)

    @field_validator("code")
    @classmethod
    def validate_code(cls, value: str) -> str:
        """Reject code containing only whitespace."""
        if not value.strip():
            raise ValueError("Code must contain non-whitespace characters.")
        return value


class Finding(BaseModel):
    """A single code-review finding."""

    title: str
    severity: str
    category: str
    explanation: str
    recommendation: str
    line: int | None = None


class AnalysisResponse(BaseModel):
    """Structured analysis response returned by the API."""

    analysis_id: int
    summary: str
    findings: list[dict] = []
    suggested_code: str = ""
    tests: list[str] = []
    references: list[dict] = []
    limitations: list[str] = []
