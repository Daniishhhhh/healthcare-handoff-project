"""Handoff item API endpoints."""

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session
from pydantic import BaseModel, field_validator
from typing import Optional
from datetime import datetime

from app.api.v1.serializers import item_response
from app import policy
from app.db.database import get_db
from app.db.unit_of_work import unit_of_work
from app.models.handoff import Handoff
from app.models.handoff_item import HandoffItem, ItemStatusEnum
from app.dependencies import get_current_user, CurrentUser
from app.schemas.item import ItemCreate, ItemResponse
from app.services.handoff_service import HandoffService

router = APIRouter(prefix="/handoffs", tags=["items"])


class ItemStatusUpdate(BaseModel):
    """Request to update item status."""
    status: ItemStatusEnum
    expected_version: Optional[int] = None

    @field_validator("status", mode="before")
    @classmethod
    def any_case(cls, v):
        return v.upper() if isinstance(v, str) else v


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
        policy.require_participant(current_user, service.require_handoff(handoff_id))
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
    
    return item_response(item)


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
        "items": [
            item_response(item)
            for item in items
        ],
    }


@router.patch("/{handoff_id}/items/{item_id}", response_model=ItemResponse)
async def update_item_status(
    handoff_id: str,
    item_id: str,
    request: ItemStatusUpdate,
    db: Session = Depends(get_db),
    current_user: CurrentUser = Depends(get_current_user),
):
    """Update item status (OPEN -> IN_PROGRESS -> COMPLETED)."""
    
    service = HandoffService(db)
    
    with unit_of_work(db, HandoffItem, item_id, handoff_id=handoff_id):
        handoff = service.require_handoff(handoff_id)
        item = service.require_item(handoff_id, item_id)
        policy.require_item_access(current_user, handoff, item)
    
        # Update item status
        item = service.update_item_status(
            item_id=item_id,
            new_status=request.status.value,
            user_id=current_user.user_id,
            reason=f"Status updated to {request.status.value}",
            expected_version=request.expected_version,
        )
    
    return item_response(item)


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
    
    return item_response(item)