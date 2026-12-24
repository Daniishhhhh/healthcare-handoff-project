"""Handoff item API endpoints."""

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session
from pydantic import BaseModel, Field, field_validator, model_validator
from typing import Optional
from datetime import datetime

from app.times import UtcDatetime

from app.api.v1.serializers import item_response, item_responses
from app import policy
from app.db.database import get_db
from app.db.unit_of_work import unit_of_work
from app.models.handoff import Handoff
from app.models.handoff_item import HandoffItem, ItemStatusEnum
from app.dependencies import get_current_user, CurrentUser
from app.schemas.item import ItemCreate, ItemResponse
from app.services.handoff_service import HandoffService

router = APIRouter(prefix="/handoffs", tags=["items"])


class ItemPatch(BaseModel):
    """Body of PATCH item. A field that is left out is kept."""

    status: Optional[ItemStatusEnum] = None
    description: Optional[str] = Field(None, max_length=1000)
    due_date: Optional[UtcDatetime] = None
    expected_version: Optional[int] = None

    @field_validator("status", mode="before")
    @classmethod
    def any_case(cls, v):
        return v.upper() if isinstance(v, str) else v

    @field_validator("status", "description", "due_date")
    @classmethod
    def not_null(cls, v):
        # only runs for fields that were sent
        if v is None:
            raise ValueError("Leave the field out instead of sending null")
        return v

    @field_validator("due_date")
    @classmethod
    def due_date_must_be_future(cls, v):
        if v <= datetime.utcnow():
            raise ValueError("Due date must be in the future")
        return v

    @model_validator(mode="after")
    def something_to_change(self):
        if self.status is None and self.description is None and self.due_date is None:
            raise ValueError("Send status, description or due_date")
        return self


@router.post("/{handoff_id}/items", response_model=ItemResponse, status_code=status.HTTP_201_CREATED)
async def add_item(
    handoff_id: str,
    request: ItemCreate,
    db: Session = Depends(get_db),
    current_user: CurrentUser = Depends(get_current_user),
):
    """Add a task item to a handoff."""
    
    service = HandoffService(db)
    
    with unit_of_work(db, Handoff, handoff_id):
        # held until the write: see the note in handoffs.py
        authorised = service.require_handoff(handoff_id)
        policy.require_participant(current_user, authorised)
        item = service.add_item(
            handoff_id=handoff_id,
            title=request.title,
            item_type=request.item_type.value,
            assigned_to=request.assigned_to,
            user_id=current_user.user_id,
            description=request.description,
            due_date=request.due_date,
            expected_version=request.expected_version,
        )
        response = item_response(db, item)

    return response


@router.get("/{handoff_id}/items")
async def list_items(
    handoff_id: str,
    db: Session = Depends(get_db),
    current_user: CurrentUser = Depends(get_current_user),
):
    """List all items in a handoff."""
    
    service = HandoffService(db)
    policy.require_participant(current_user, service.require_handoff(handoff_id))
    items = service.item_repo.find_by_handoff(handoff_id)
    
    return {
        "handoff_id": handoff_id,
        "item_count": len(items),
        "items": item_responses(db, items),
    }


@router.patch("/{handoff_id}/items/{item_id}", response_model=ItemResponse)
async def update_item_status(
    handoff_id: str,
    item_id: str,
    request: ItemPatch,
    db: Session = Depends(get_db),
    current_user: CurrentUser = Depends(get_current_user),
):
    """Change an item's status, or correct its description or due date."""
    
    service = HandoffService(db)
    
    with unit_of_work(db, HandoffItem, item_id, handoff_id=handoff_id):
        handoff = service.require_handoff(handoff_id)
        item = service.require_item(handoff_id, item_id)
        policy.require_item_access(current_user, handoff, item)
    
        # the assignee may move the task along; rewording it is for participants
        if request.description is not None or request.due_date is not None:
            policy.require_participant(current_user, handoff)

        item = service.update_item_status(
            item_id=item_id,
            new_status=request.status.value if request.status else None,
            user_id=current_user.user_id,
            expected_version=request.expected_version,
            description=request.description,
            due_date=request.due_date,
        )
        response = item_response(db, item)

    return response


@router.get("/{handoff_id}/items/{item_id}", response_model=ItemResponse)
async def get_item(
    handoff_id: str,
    item_id: str,
    db: Session = Depends(get_db),
    current_user: CurrentUser = Depends(get_current_user),
):
    """Get a specific item."""
    
    service = HandoffService(db)
    
    handoff = service.require_handoff(handoff_id)
    item = service.require_item(handoff_id, item_id)
    policy.require_item_access(current_user, handoff, item)
    
    return item_response(db, item)