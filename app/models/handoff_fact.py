"""Structured clinical facts of a handoff."""

import enum
from datetime import datetime

from sqlalchemy import Column, DateTime, Enum as SQLEnum, ForeignKey, Integer, JSON, String

from app.db.base import Base


class FactKindEnum(str, enum.Enum):
    MEDICATION = "MEDICATION"
    ALLERGY = "ALLERGY"
    CONTINGENCY = "CONTINGENCY"


class HandoffFact(Base):
    __tablename__ = "handoff_facts"

    id = Column(String(36), primary_key=True)
    handoff_id = Column(String(36), ForeignKey("handoffs.id", ondelete="CASCADE"), nullable=False, index=True)
    kind = Column(SQLEnum(FactKindEnum), nullable=False)
    payload = Column(JSON, nullable=False)
    position = Column(Integer, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
