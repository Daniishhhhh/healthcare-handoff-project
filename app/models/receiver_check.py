"""Receiver checks and their questions (docs/PLAN.md section 4)."""

import enum
from datetime import datetime

from sqlalchemy import (
    Boolean, Column, DateTime, Enum as SQLEnum, ForeignKey, Index, Integer, JSON, String, Text, text,
)

from app.db.base import Base


class CheckStatusEnum(str, enum.Enum):
    OPEN = "OPEN"
    PASSED = "PASSED"
    FAILED = "FAILED"
    VOID = "VOID"
    CONSUMED = "CONSUMED"


class ReceiverCheck(Base):
    __tablename__ = "receiver_checks"

    id = Column(String(36), primary_key=True)
    handoff_id = Column(String(36), ForeignKey("handoffs.id", ondelete="CASCADE"), nullable=False, index=True)
    receiver_id = Column(String(36), ForeignKey("users.id"), nullable=False, index=True)
    content_version = Column(Integer, nullable=False)
    status = Column(SQLEnum(CheckStatusEnum), nullable=False, default=CheckStatusEnum.OPEN)
    budget = Column(Integer, nullable=False)
    first_correct = Column(Integer, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    finished_at = Column(DateTime, nullable=True)

    __table_args__ = (
        Index(
            "uq_receiver_checks_one_open", "handoff_id", unique=True,
            sqlite_where=text("status = 'OPEN'"), postgresql_where=text("status = 'OPEN'"),
        ),
    )


class ReceiverCheckQuestion(Base):
    __tablename__ = "receiver_check_questions"

    id = Column(String(36), primary_key=True)
    check_id = Column(String(36), ForeignKey("receiver_checks.id", ondelete="CASCADE"), nullable=False, index=True)
    # asking order: planned questions first, then their follow-ups
    position = Column(Integer, nullable=False)
    fact_ref = Column(String(80), nullable=False)
    kind = Column(String(40), nullable=False)
    field = Column(String(40), nullable=False)
    prompt = Column(Text, nullable=False)
    options = Column(JSON, nullable=False)  # [{id, text}]
    correct_option_id = Column(String(36), nullable=False)
    is_follow_up = Column(Boolean, nullable=False, default=False)
    selected_option_id = Column(String(36), nullable=True)
    is_correct = Column(Boolean, nullable=True)
    source_line = Column(Text, nullable=False)
    asked_at = Column(DateTime, nullable=True)
    answered_at = Column(DateTime, nullable=True)
