"""Pydantic schemas for handoff operations."""

from pydantic import BaseModel, Field, StringConstraints, field_validator, model_validator
from typing import Annotated, Optional, List, Union
from datetime import datetime
from app.schemas.common import Id
from app.times import UtcDatetime
from app.models.handoff import (
    AllergyStatusEnum, HandoffStatusEnum, HandoffPriorityEnum, IllnessSeverityEnum,
)
from app.schemas.common import StrictModel, optional_text, required_text
from app.schemas.fact import FactList, FactResponse


class HandoffCreate(BaseModel):
    """Request body for creating a handoff."""

    patient_id: Id = Field(..., description="Patient ID")
    assigned_to: Id = Field(..., description="User ID to assign responsibility to")
    priority: HandoffPriorityEnum = Field(HandoffPriorityEnum.MEDIUM, description="Handoff priority")
    diagnosis_summary: str = Field(..., min_length=1, max_length=500, description="Diagnosis summary")
    pending_tests: Optional[str] = Field(None, max_length=1000, description="Pending tests/investigations")
    medication_changes: Optional[str] = Field(None, max_length=1000, description="Medication changes and rationale")
    follow_up_deadline: UtcDatetime = Field(..., description="When follow-up must occur")
    additional_notes: Optional[str] = Field(None, max_length=2000, description="Additional clinical notes")

    illness_severity: Optional[IllnessSeverityEnum] = None
    allergy_status: AllergyStatusEnum = AllergyStatusEnum.UNKNOWN
    facts: FactList = Field(default_factory=list)

    @field_validator("follow_up_deadline")
    @classmethod
    def follow_up_must_be_future(cls, v):
        if v <= datetime.utcnow():
            raise ValueError("Follow-up deadline must be in the future")
        return v

    class Config:
        json_schema_extra = {
            "example": {
                "patient_id": "uuid-123",
                "assigned_to": "uuid-456",
                "priority": "HIGH",
                "diagnosis_summary": "Acute bronchitis, treated with antibiotics",
                "pending_tests": "Chest X-ray, sputum culture",
                "medication_changes": "Started Amoxicillin 500mg q8h, D/C Ibuprofen",
                "follow_up_deadline": "2025-01-22T17:00:00",
                "additional_notes": "Patient reports SOB improving"
            }
        }


class HandoffPatch(BaseModel):
    """Request body of PATCH /handoffs/{id}.

    A field that is left out is kept. An explicit null clears an optional field
    and is refused for a required one.
    """

    assigned_to: Optional[Id] = None
    priority: Optional[HandoffPriorityEnum] = None
    diagnosis_summary: Optional[str] = Field(None, min_length=1, max_length=500)
    pending_tests: Optional[str] = Field(None, max_length=1000)
    medication_changes: Optional[str] = Field(None, max_length=1000)
    follow_up_deadline: Optional[UtcDatetime] = None
    additional_notes: Optional[str] = Field(None, max_length=2000)
    illness_severity: Optional[IllnessSeverityEnum] = None
    allergy_status: Optional[AllergyStatusEnum] = None
    facts: Optional[FactList] = None
    expected_version: Optional[int] = None

    @field_validator("assigned_to", "priority", "diagnosis_summary", "follow_up_deadline",
                     "allergy_status", "facts")
    @classmethod
    def not_null(cls, v):
        # only runs for fields that were sent
        if v is None:
            raise ValueError("This field is required; leave it out to keep it")
        return v

    @field_validator("follow_up_deadline")
    @classmethod
    def follow_up_must_be_future(cls, v):
        if v and v <= datetime.utcnow():
            raise ValueError("Follow-up deadline must be in the future")
        return v


class VersionedRequest(BaseModel):
    """Optional body of mutating calls that carry no other data."""

    expected_version: Optional[int] = None


# Stored in 255-character columns; spaces alone are not an explanation
ShortText = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=255)]


class EscalateRequest(VersionedRequest):
    """Request body for escalating a handoff."""

    reason: ShortText


class ResolveEscalationRequest(VersionedRequest):
    """Request body for resolving an escalation."""

    action_taken: ShortText


class Acknowledgement(StrictModel):
    code: required_text(80)
    field: required_text(100)
    reason: required_text(500, min_length=5)


class SubmitRequest(VersionedRequest):
    acknowledgements: List[Acknowledgement] = Field(default_factory=list, max_length=200)


class ReturnRequest(VersionedRequest):
    reason: required_text(500)


class AcceptRequest(VersionedRequest):
    override: bool = False
    reason: optional_text(500) = None

    @model_validator(mode="after")
    def override_needs_a_reason(self):
        if self.override and len(self.reason or "") < 10:
            raise ValueError("An override needs a reason of at least 10 characters")
        return self


class ReassignRequest(StrictModel):
    to: required_text(36)
    reason: required_text(500)
    expected_version: Optional[int] = None


class AcknowledgedWarning(BaseModel):
    code: str
    field: str
    reason: str
    user_id: str
    at: str


class CheckSummary(BaseModel):
    """Checks on the current content."""

    open_check_id: Optional[str] = None
    passed: bool = False
    failed_count: int = 0
    void_count: int = 0
    attempts_left: int = 3


class Override(BaseModel):
    reason: str
    at: str
    skipped: list


class ReturnRecord(BaseModel):
    """Why a draft came back."""

    reason: str
    at: str
    by_email: Optional[str] = None


class EscalationRecord(BaseModel):
    """Why an escalated handoff was escalated. No email: the system did it."""

    reason: str
    action_taken: Optional[str] = None
    at: str
    by_email: Optional[str] = None


class LockedHandoff(BaseModel):
    """All a list may show of a handoff while the caller's check is open."""

    id: str
    patient_name: Optional[str] = None
    status: str
    locked: bool = True
    check_id: str


class HandoffResponse(BaseModel):
    """A handoff, as listed in docs/API_CONTRACT.md."""

    id: str
    patient_id: str
    patient_name: Optional[str] = None
    created_by: str
    created_by_email: Optional[str] = None
    assigned_to: str
    assigned_to_email: Optional[str] = None
    status: str
    priority: str
    is_ready: bool
    diagnosis_summary: str
    pending_tests: Optional[str]
    medication_changes: Optional[str]
    follow_up_deadline: Optional[str]
    additional_notes: Optional[str]
    version: int
    created_at: str
    updated_at: str
    accepted_at: Optional[str]
    completed_at: Optional[str]
    illness_severity: Optional[str] = None
    allergy_status: str = "UNKNOWN"
    facts: List[FactResponse] = Field(default_factory=list)
    responsible_id: Optional[str] = None
    responsible_email: Optional[str] = None
    content_version: int = 1
    acknowledged_warnings: List[AcknowledgedWarning] = Field(default_factory=list)
    check: CheckSummary = Field(default_factory=CheckSummary)
    override: Optional[Override] = None
    returned: Optional[ReturnRecord] = None
    escalation: Optional[EscalationRecord] = None


class HandoffList(BaseModel):
    total: int
    limit: int
    offset: int
    items: List[Union[HandoffResponse, LockedHandoff]]
