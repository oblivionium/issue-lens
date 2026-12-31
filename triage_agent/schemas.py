from typing import Literal

from pydantic import BaseModel, Field, HttpUrl


class IssueInput(BaseModel):
    repository_url: HttpUrl | None = None
    issue_url: HttpUrl | None = None
    title: str = Field(default="", max_length=200)
    report: str = Field(default="", max_length=8000)
    steps_to_reproduce: str = Field(default="", max_length=4000)
    expected_behavior: str = Field(default="", max_length=2000)
    actual_behavior: str = Field(default="", max_length=2000)
    version: str = Field(default="", max_length=200)
    environment: str = Field(default="", max_length=1000)


class ReportParts(BaseModel):
    observed_behavior: str | None = None
    expected_behavior: str | None = None
    steps_to_reproduce: str | None = None
    version: str | None = None
    environment: str | None = None


class MissingInformation(BaseModel):
    field: str
    status: Literal["missing", "present_but_vague", "not_structured"]
    explanation: str
    question: str


class CandidateAssessment(BaseModel):
    title: str
    url: HttpUrl
    snippet: str
    relationship: Literal["possible_duplicate", "related", "not_duplicate", "uncertain"] = "uncertain"
    rationale: str
    evidence_for: list[str] = Field(default_factory=list)
    evidence_against: list[str] = Field(default_factory=list)


class TriageResult(BaseModel):
    status: Literal[
        "possible_duplicate",
        "related_reports",
        "needs_reproduction",
        "potentially_actionable",
        "insufficient_information",
    ]
    confidence: Literal["low", "medium", "high"]
    analysis_source: str
    summary: str
    source_issue_url: str | None = None
    report_parts: ReportParts
    missing_information: list[MissingInformation] = Field(default_factory=list)
    candidates: list[CandidateAssessment] = Field(default_factory=list)
    evidence_groups: dict[str, list] = Field(default_factory=dict)
    reproducibility: dict[str, object] = Field(default_factory=dict)
    suggested_next_steps: list[str] = Field(default_factory=list)
    limitations: list[str] = Field(default_factory=list)
