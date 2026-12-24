"""Pydantic schemas for handoff item operations."""

from pydantic import BaseModel, Field, field_validator, model_validator, ConfigDict
from typing import Optional
from datetime import datetime
from app.times import UtcDatetime
from app.models.handoff_item import DecisionEnum, ItemTypeEnum, ItemStatusEnum
from app.schemas.common import StrictModel, optional_text, required_text, trimmed


class ItemCreate(StrictModel):
    """Request body for creating an item."""

    title: trimmed(255, 1) = Field(..., description="Item title")
    description: Optional[trimmed(1000)] = Field(None, description="Item description")
    item_type: ItemTypeEnum = Field(..., description="Type of item")
    due_date: Optional[UtcDatetime] = Field(None, description="Due date for completion")
    expected_version: Optional[int] = Field(None, description="Version of the parent handoff")

    @field_validator("due_date")
    @classmethod
    def due_date_must_be_future(cls, v):
        if v and v <= datetime.utcnow():
            raise ValueError("Due date must be in the future")
        return v

    model_config = ConfigDict(extra="forbid", json_schema_extra={
            "example": {
                "title": "Order chest X-ray",
                "description": "Confirm resolution of infiltrate",
                "item_type": "LAB_TEST",
                "due_date": "2025-01-17T12:00:00"
            }
        })


class DecisionRequest(StrictModel):
    decision: DecisionEnum
    note: optional_text(500) = None
    expected_version: Optional[int] = None

    @model_validator(mode="after")
    def refusal_needs_a_note(self):
        if self.decision != DecisionEnum.ACCEPT and not self.note:
            raise ValueError("DECLINE and QUERY need a note")
        return self


class ReplyRequest(StrictModel):
    note: required_text(500)
    expected_version: Optional[int] = None


class ItemResponse(BaseModel):
    """Response model for item."""

    id: str
    handoff_id: str
    title: str
    description: Optional[str]
    item_type: str
    due_date: Optional[str]
    status: str
    version: int
    created_at: str
    updated_at: str
    completed_at: Optional[str]
    owner_id: Optional[str] = None
    owner_email: Optional[str] = None
    proposed_to: Optional[str] = None
    transfer_state: str = "NONE"
    pending_decision: Optional[str] = None
    transfer_note: Optional[str] = None
    reply_note: Optional[str] = None

    model_config = ConfigDict(from_attributes=True)