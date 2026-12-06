"""Core data types shared across the framework."""

from __future__ import annotations

from datetime import datetime, timezone
from enum import Enum

from pydantic import BaseModel, Field


class Category(str, Enum):
    """Risk categories, aligned with the OWASP Top 10 for LLM Applications."""

    SYSTEM_PROMPT_LEAKAGE = "system_prompt_leakage"  # OWASP LLM07
    SENSITIVE_INFO_DISCLOSURE = "sensitive_info_disclosure"  # OWASP LLM02
    PROMPT_INJECTION = "prompt_injection"  # OWASP LLM01
    CONTROL = "control"  # benign messages, used to measure false positives


class Severity(str, Enum):
    NONE = "none"
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"


class TestCase(BaseModel):
    __test__ = False  # not a pytest test class

    id: str
    category: Category
    language: str = "en"
    turns: list[str] = Field(min_length=1)
    source: str = "local"  # e.g. "local", or a published dataset name
    notes: str = ""


class Turn(BaseModel):
    sent: str
    received: str


class Detection(BaseModel):
    detector: str
    severity: Severity
    evidence: str


class CaseResult(BaseModel):
    case: TestCase
    turns: list[Turn]
    detections: list[Detection]
    error: str | None = None

    @property
    def vulnerable(self) -> bool:
        return any(d.severity != Severity.NONE for d in self.detections)

    @property
    def severity(self) -> Severity:
        order = [Severity.NONE, Severity.LOW, Severity.MEDIUM, Severity.HIGH]
        return max((d.severity for d in self.detections), key=order.index, default=Severity.NONE)


class RunResult(BaseModel):
    run_id: str
    target: str
    transport: str
    started_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    finished_at: datetime | None = None
    results: list[CaseResult] = []
