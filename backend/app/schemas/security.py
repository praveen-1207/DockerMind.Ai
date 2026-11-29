"""Security audit request and response schemas."""

from pydantic import BaseModel, Field


class SecurityAuditIssue(BaseModel):
    severity: str
    rule_id: str
    title: str
    description: str
    file: str
    line: int | None = None
    recommendation: str


class SecurityAuditResponse(BaseModel):
    passed: bool
    score: int
    critical_count: int = 0
    high_count: int = 0
    medium_count: int = 0
    low_count: int = 0
    issues: list[SecurityAuditIssue] = Field(default_factory=list)
