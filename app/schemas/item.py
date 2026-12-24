"""Pydantic schemas for handoff item operations."""

from pydantic import BaseModel, Field, field_validator, model_validator, ConfigDict
from typing import Optional
from datetime import datetime
from app.schemas.common import Id
from app.times import UtcDatetime
from app.models.handoff_item import DecisionEnum, ItemTypeEnum, ItemStatusEnum
from app.schemas.common import StrictModel, optional_text, required_text


class ItemCreate(BaseModel):
    """Request body for creating an item."""

    title: str = Field(..., min_length=1, max_length=255, description="Item title")
    description: Optional[str] = Field(None, max_length=1000, description="Item description")
    item_type: ItemTypeEnum = Field(..., description="Type of item")
    assigned_to: Id = Field(..., description="User ID to assign item to")
    due_date: Optional[UtcDatetime] = Field(None, description="Due date for completion")
    expected_version: Optional[int] = Field(None, description="Version of the parent handoff")

    @field_validator("due_date")
    @classmethod
    def due_date_must_be_future(cls, v):
        if v and v <= datetime.utcnow():
            raise ValueError("Due date must be in the future")
        return v

    class Config:
        json_schema_extra = {
            "example": {
                "title": "Order chest X-ray",
                "description": "Confirm resolution of infiltrate",
                "item_type": "LAB_TEST",
                "assigned_to": "uuid-456",
                "due_date": "2025-01-17T12:00:00"
            }
        }


class ItemUpdate(BaseModel):
    """Request body for updating an item."""

    status: Optional[ItemStatusEnum] = None
    title: Optional[str] = Field(None, min_length=1, max_length=255)
    description: Optional[str] = Field(None, max_length=1000)
    assigned_to: Optional[str] = None
    due_date: Optional[UtcDatetime] = None
    expected_version: Optional[int] = None

    @field_validator("due_date")
    @classmethod
    def due_date_must_be_future(cls, v):
        if v and v <= datetime.utcnow():
            raise ValueError("Due date must be in the future")
        return v


class DecisionRequest(StrictModel):
    decision: DecisionEnum
    note: optional_text(500) = None

    @model_validator(mode="after")
    def refusal_needs_a_note(self):
        if self.decision != DecisionEnum.ACCEPT and not self.note:
            raise ValueError("DECLINE and QUERY need a note")
        return self


class ReplyRequest(StrictModel):
    note: required_text(500)


class ItemResponse(BaseModel):
    """Response model for item."""

    id: str
    handoff_id: str
    title: str
    description: Optional[str]
    item_type: str
    assigned_to: str
    assigned_to_email: Optional[str] = None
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