"""Receiver check requests and responses. No response names the correct option."""

from typing import List, Optional

from pydantic import BaseModel

from app.schemas.common import StrictModel, required_text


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
