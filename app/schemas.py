from typing import Literal

from pydantic import BaseModel, Field, HttpUrl


class IssueReport(BaseModel):
    repository_url: HttpUrl
    title: str = Field(min_length=4, max_length=200)
    report: str = Field(min_length=20, max_length=8000)
    steps_to_reproduce: str = Field(default="", max_length=4000)
    expected_behavior: str = Field(default="", max_length=2000)
    actual_behavior: str = Field(default="", max_length=2000)
    version: str = Field(default="", max_length=200)
    environment: str = Field(default="", max_length=1000)


class SearchReference(BaseModel):
    title: str
    url: HttpUrl
    snippet: str


class TriageResult(BaseModel):
    status: Literal[
        "possible_duplicate",
        "needs_reproduction",
        "potentially_actionable",
        "insufficient_information",
    ]
    confidence: Literal["low", "medium", "high"]
    analysis_source: Literal["nebius", "cloud_model", "local_model", "rules"] = "rules"
    summary: str
    evidence: list[str] = Field(default_factory=list)
    missing_information: list[str] = Field(default_factory=list)
    suggested_next_steps: list[str] = Field(default_factory=list)
    references: list[SearchReference] = Field(default_factory=list)
