"""Read-only views shared by the gate and the receiver check.

Services build these from database rows and experiments build them from JSON, so the
same rules run in both. Values are plain strings equal to the API's enum values.
All datetimes are naive UTC.
"""

from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Mapping, Optional, Tuple

# handoff status
DRAFT, PENDING_REVIEW, ACCEPTED, COMPLETED, ESCALATED = (
    "DRAFT", "PENDING_REVIEW", "ACCEPTED", "COMPLETED", "ESCALATED")
# illness severity
STABLE, WATCHER, UNSTABLE = "STABLE", "WATCHER", "UNSTABLE"
# allergy status
UNKNOWN, NONE_KNOWN, HAS_ALLERGIES = "UNKNOWN", "NONE_KNOWN", "HAS_ALLERGIES"
# fact kinds
MEDICATION, ALLERGY, CONTINGENCY = "MEDICATION", "ALLERGY", "CONTINGENCY"
# finding levels
BLOCK, WARN = "BLOCK", "WARN"


@dataclass(frozen=True)
class FactView:
    """One structured fact. See docs/API_CONTRACT.md for the payload of each kind."""
    id: str
    kind: str
    payload: Mapping[str, Any]


@dataclass(frozen=True)
class TaskView:
    id: str
    title: str
    item_type: str  # LAB_TEST, MEDICATION, FOLLOW_UP, MONITORING, CONSULTATION, OTHER
    description: Optional[str] = None
    due_date: Optional[datetime] = None
    owner_id: Optional[str] = None
    owner_label: Optional[str] = None  # what a person sees, e.g. an email address
    owner_active: bool = True
    proposed_to: Optional[str] = None
    done: bool = False


@dataclass(frozen=True)
class HandoffView:
    id: str
    summary: str
    priority: str = "MEDIUM"  # LOW, MEDIUM, HIGH, CRITICAL
    illness_severity: Optional[str] = None
    allergy_status: str = UNKNOWN
    follow_up_deadline: Optional[datetime] = None
    facts: Tuple[FactView, ...] = ()
    tasks: Tuple[TaskView, ...] = ()
    medication_notes: Optional[str] = None
    pending_test_notes: Optional[str] = None
    additional_notes: Optional[str] = None
    sender_id: str = ""
    receiver_id: str = ""
    sender_active: bool = True
    receiver_active: bool = True
    # labels of other active staff, usable as wrong options for "who owns this?"
    staff_labels: Tuple[str, ...] = ()


@dataclass(frozen=True)
class Finding:
    code: str
    level: str  # BLOCK or WARN
    field: str  # e.g. "summary", "facts[<id>].dose", "items[<id>].due_date"
    message: str
    fix: str = ""
    details: Mapping[str, Any] = field(default_factory=dict)
