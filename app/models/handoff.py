"""Handoff model for patient responsibility transfers."""

from sqlalchemy import Column, String, DateTime, ForeignKey, Boolean, Integer, Text, JSON, Enum as SQLEnum, text
from datetime import datetime
import enum
from app.db.base import Base
from app.times import utc_iso


class HandoffStatusEnum(str, enum.Enum):
    """Handoff status values."""
    DRAFT = "DRAFT"
    PENDING_REVIEW = "PENDING_REVIEW"
    ACCEPTED = "ACCEPTED"
    COMPLETED = "COMPLETED"
    ESCALATED = "ESCALATED"


class HandoffPriorityEnum(str, enum.Enum):
    """Handoff priority levels."""
    LOW = "LOW"
    MEDIUM = "MEDIUM"
    HIGH = "HIGH"
    CRITICAL = "CRITICAL"


class IllnessSeverityEnum(str, enum.Enum):
    STABLE = "STABLE"
    WATCHER = "WATCHER"
    UNSTABLE = "UNSTABLE"


class AllergyStatusEnum(str, enum.Enum):
    UNKNOWN = "UNKNOWN"
    NONE_KNOWN = "NONE_KNOWN"
    HAS_ALLERGIES = "HAS_ALLERGIES"


def _sender(context) -> str:
    """The sender is accountable until somebody else accepts."""
    return context.get_current_parameters()["created_by"]


class Handoff(Base):
    """Handoff table for tracking patient transfers."""

    __tablename__ = "handoffs"

    id = Column(String(36), primary_key=True)
    patient_id = Column(String(36), ForeignKey("patients.id", ondelete="CASCADE"), nullable=False, index=True)
    created_by = Column(String(36), ForeignKey("users.id"), nullable=False, index=True)
    assigned_to = Column(String(36), ForeignKey("users.id"), nullable=False, index=True)
    status = Column(SQLEnum(HandoffStatusEnum), default=HandoffStatusEnum.DRAFT, nullable=False, index=True)
    priority = Column(SQLEnum(HandoffPriorityEnum), default=HandoffPriorityEnum.MEDIUM, nullable=False, index=True)

    diagnosis_summary = Column(Text, nullable=True)
    pending_tests = Column(Text, nullable=True)
    medication_changes = Column(Text, nullable=True)
    follow_up_deadline = Column(DateTime, nullable=True, index=True)
    additional_notes = Column(Text, nullable=True)

    illness_severity = Column(SQLEnum(IllnessSeverityEnum), nullable=True)
    allergy_status = Column(
        SQLEnum(AllergyStatusEnum), nullable=False,
        default=AllergyStatusEnum.UNKNOWN, server_default="UNKNOWN",
    )
    responsible_id = Column(
        String(36), ForeignKey("users.id", name="fk_handoffs_responsible_id_users"),
        nullable=False, index=True, default=_sender,
    )
    # bumped only when clinical content changes; version changes on every write
    content_version = Column(Integer, nullable=False, default=1, server_default="1")
    # replace the list, do not mutate it: JSON columns do not track changes
    acknowledged_warnings = Column(JSON, nullable=False, default=list, server_default=text("'[]'"))
    # {reason, at, skipped} of an override acceptance
    override = Column(JSON(none_as_null=True), nullable=True)

    is_ready = Column(Boolean, default=False)
    last_readiness_check_at = Column(DateTime, nullable=True)
    readiness_check_result = Column(JSON, nullable=True)

    # Bumped by SQLAlchemy on every UPDATE, which only matches the version it read.
    version = Column(Integer, nullable=False, server_default="1")
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False, index=True)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    accepted_at = Column(DateTime, nullable=True)
    completed_at = Column(DateTime, nullable=True)

    __mapper_args__ = {"version_id_col": version}

    def __repr__(self):
        return f"<Handoff(id={self.id}, patient_id={self.patient_id}, status={self.status})>"

    def to_dict(self):
        return {
            "id": self.id,
            "patient_id": self.patient_id,
            "created_by": self.created_by,
            "assigned_to": self.assigned_to,
            "status": self.status.value,
            "illness_severity": self.illness_severity.value if self.illness_severity else None,
            "allergy_status": self.allergy_status.value if self.allergy_status else None,
            "responsible_id": self.responsible_id,
            "content_version": self.content_version,
            "version": self.version,
            "priority": self.priority.value,
            "diagnosis_summary": self.diagnosis_summary,
            "pending_tests": self.pending_tests,
            "medication_changes": self.medication_changes,
            "follow_up_deadline": utc_iso(self.follow_up_deadline),
            "additional_notes": self.additional_notes,
            "is_ready": self.is_ready,
            "last_readiness_check_at": utc_iso(self.last_readiness_check_at),
            "readiness_check_result": self.readiness_check_result,
            "created_at": utc_iso(self.created_at),
            "updated_at": utc_iso(self.updated_at),
            "accepted_at": utc_iso(self.accepted_at),
            "completed_at": utc_iso(self.completed_at),
        }
