"""Readiness gate findings."""

from typing import List

from pydantic import BaseModel


class FindingResponse(BaseModel):
    code: str
    level: str
    field: str
    message: str
    fix: str


class ReadinessResponse(BaseModel):
    handoff_id: str
    is_ready: bool
    blocks: List[FindingResponse]
    warnings: List[FindingResponse]
    checked_at: str
