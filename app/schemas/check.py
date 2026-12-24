"""Receiver check requests and responses. No response names the correct option."""

from functools import lru_cache
from typing import List, Optional
from zoneinfo import ZoneInfo, available_timezones

from pydantic import BaseModel, field_validator

from app.schemas.common import StrictModel, required_text


@lru_cache(maxsize=1)
def _zone_names() -> frozenset:
    return frozenset(available_timezones()) | {"UTC"}


class CheckStartRequest(StrictModel):
    """The zone in which the check writes its times."""

    timezone: str = "UTC"

    @field_validator("timezone")
    @classmethod
    def known_zone(cls, v):
        if v not in _zone_names():
            raise ValueError("Unknown time zone; send an IANA name such as Asia/Kolkata")
        return v

    def zone(self) -> ZoneInfo:
        return ZoneInfo(self.timezone)


class AnswerRequest(StrictModel):
    question_id: required_text(36)
    option_id: required_text(36)


class OptionResponse(BaseModel):
    id: str
    text: str


class QuestionResponse(BaseModel):
    id: str
    prompt: str
    is_follow_up: bool
    options: List[OptionResponse]


class CheckResponse(BaseModel):
    id: str
    handoff_id: str
    status: str
    asked: int
    budget: int
    question: Optional[QuestionResponse] = None


class AnswerResponse(BaseModel):
    correct: bool
    source_line: Optional[str] = None
    check: CheckResponse


class MissedFact(BaseModel):
    kind: str
    field: str
    asked: int
    missed: int


class MissedFactsResponse(BaseModel):
    total_checks: int
    by_kind: List[MissedFact]
