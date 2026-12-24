"""HandoffItem model for task items linked to handoffs."""

from sqlalchemy import Column, String, DateTime, ForeignKey, Integer, Text, Enum as SQLEnum
from sqlalchemy.orm import synonym
from datetime import datetime
import enum
from app.db.base import Base
from app.times import utc_iso


class ItemTypeEnum(str, enum.Enum):
    """Type of handoff item."""
    LAB_TEST = "LAB_TEST"
    MEDICATION = "MEDICATION"
    FOLLOW_UP = "FOLLOW_UP"
    MONITORING = "MONITORING"
    CONSULTATION = "CONSULTATION"
    OTHER = "OTHER"


class ItemStatusEnum(str, enum.Enum):
    """Item completion status."""
    OPEN = "OPEN"
    IN_PROGRESS = "IN_PROGRESS"
    COMPLETED = "COMPLETED"


class TransferStateEnum(str, enum.Enum):
    NONE = "NONE"
    PROPOSED = "PROPOSED"
    ACCEPTED = "ACCEPTED"
    DECLINED = "DECLINED"
    QUERIED = "QUERIED"


class DecisionEnum(str, enum.Enum):
    ACCEPT = "ACCEPT"
    DECLINE = "DECLINE"
    QUERY = "QUERY"


class HandoffItem(Base):
    """HandoffItem table for action items."""

    __tablename__ = "handoff_items"

    id = Column(String(36), primary_key=True)
    handoff_id = Column(String(36), ForeignKey("handoffs.id", ondelete="CASCADE"), nullable=False, index=True)
    title = Column(String(255), nullable=False)
    description = Column(Text, nullable=True)
    item_type = Column(SQLEnum(ItemTypeEnum), nullable=False)
    owner_id = Column(String(36), ForeignKey("users.id"), nullable=False, index=True)
    assigned_to = synonym("owner_id")  # old name, until the custody service replaces its users
    proposed_to = Column(
        String(36), ForeignKey("users.id", name="fk_handoff_items_proposed_to_users"),
        nullable=True, index=True,
    )
    transfer_state = Column(
        SQLEnum(TransferStateEnum), nullable=False,
        default=TransferStateEnum.NONE, server_default="NONE",
    )
    pending_decision = Column(SQLEnum(DecisionEnum), nullable=True)
    transfer_note = Column(Text, nullable=True)
    reply_note = Column(Text, nullable=True)
    due_date = Column(DateTime, nullable=True, index=True)
    status = Column(SQLEnum(ItemStatusEnum), default=ItemStatusEnum.OPEN, nullable=False, index=True)
    # Bumped by SQLAlchemy on every UPDATE, which only matches the version it read.
    version = Column(Integer, nullable=False, server_default="1")
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False, index=True)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    completed_at = Column(DateTime, nullable=True)

    __mapper_args__ = {"version_id_col": version}

    def __repr__(self):
        return f"<HandoffItem(id={self.id}, handoff_id={self.handoff_id}, title={self.title})>"

    def to_dict(self):
        return {
            "id": self.id,
            "handoff_id": self.handoff_id,
            "title": self.title,
            "description": self.description,
            "item_type": self.item_type.value,
            "assigned_to": self.owner_id,
            "owner_id": self.owner_id,
            "proposed_to": self.proposed_to,
            "transfer_state": self.transfer_state.value if self.transfer_state else None,
            "due_date": utc_iso(self.due_date),
            "status": self.status.value,
            "version": self.version,
            "created_at": utc_iso(self.created_at),
            "updated_at": utc_iso(self.updated_at),
            "completed_at": utc_iso(self.completed_at),
        }
