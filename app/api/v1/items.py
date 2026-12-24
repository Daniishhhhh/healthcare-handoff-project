"""Handoff item API endpoints."""

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session
from pydantic import BaseModel, Field, field_validator, model_validator
from typing import Optional
from datetime import datetime

from app.times import UtcDatetime

from app.api.check_lock import ensure_not_locked
from app.api.v1.serializers import item_response, item_responses
from app import policy
from app.db.database import get_db
from app.db.unit_of_work import unit_of_work
from app.models.handoff import Handoff
from app.models.handoff_item import HandoffItem, ItemStatusEnum, ItemTypeEnum
from app.dependencies import get_current_user, require_role, CurrentUser
from app.schemas.handoff import ReassignRequest, VersionedRequest
from app.schemas.item import DecisionRequest, ItemCreate, ItemResponse, ReplyRequest
from app.schemas.common import StrictModel, trimmed
from app.services.handoff_service import HandoffService

router = APIRouter(prefix="/handoffs", tags=["items"])


class ItemPatch(StrictModel):
    """Body of PATCH item. A field that is left out is kept."""

    status: Optional[ItemStatusEnum] = None
    title: Optional[trimmed(255, 1)] = None
    description: Optional[trimmed(1000)] = None
    item_type: Optional[ItemTypeEnum] = None
    due_date: Optional[UtcDatetime] = None
    expected_version: Optional[int] = None

    @field_validator("status", mode="before")
    @classmethod
    def any_case(cls, v):
        return v.upper() if isinstance(v, str) else v

    @field_validator("status", "title", "description", "item_type", "due_date")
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
        if all(v is None for v in (self.status, self.title, self.description,
                                   self.item_type, self.due_date)):
            raise ValueError("Send status, title, description, item_type or due_date")
        return self


def _authorised_item(db: Session, service: HandoffService, handoff_id: str, item_id: str,
                     current_user: CurrentUser):
    """Access, then the check lock, before anything that could describe the task."""
    handoff = service.require_handoff(handoff_id)
    item = service.require_item(handoff_id, item_id)
    policy.require_item_access(current_user, handoff, item)
    ensure_not_locked(db, handoff, current_user)
    # held by the caller until the write: see the note in handoffs.py
    return handoff, item


@router.post("/{handoff_id}/items", response_model=ItemResponse, status_code=status.HTTP_201_CREATED)
async def add_item(
    handoff_id: str,
    request: ItemCreate,
    db: Session = Depends(get_db),
    current_user: CurrentUser = Depends(get_current_user),
):
    """Add a task item to a handoff. Its creator owns it."""

    service = HandoffService(db)
    with unit_of_work(db, Handoff, handoff_id):
        authorised = service.require_handoff(handoff_id)
        policy.require_participant(current_user, authorised)
        ensure_not_locked(db, authorised, current_user)
        item = service.add_item(
            handoff_id=handoff_id,
            title=request.title,
            item_type=request.item_type.value,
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
    """All items; a task owner who is not on the handoff gets only their own."""

    service = HandoffService(db)
    handoff = service.require_handoff(handoff_id)
    items = service.item_repo.find_by_handoff(handoff_id)
    own = [i for i in items if i.owner_id == current_user.user_id]
    if not own:
        policy.require_participant(current_user, handoff)
    ensure_not_locked(db, handoff, current_user)
    if not policy.is_participant(current_user, handoff):
        items = own

    return {
        "handoff_id": handoff_id,
        "item_count": len(items),
        "items": item_responses(db, items),
    }


@router.patch("/{handoff_id}/items/{item_id}", response_model=ItemResponse)
async def update_item(
    handoff_id: str,
    item_id: str,
    request: ItemPatch,
    db: Session = Depends(get_db),
    current_user: CurrentUser = Depends(get_current_user),
):
    """Change the work status, or in a draft correct the task."""

    service = HandoffService(db)
    with unit_of_work(db, HandoffItem, item_id, handoff_id=handoff_id):
        authorised = _authorised_item(db, service, handoff_id, item_id, current_user)
        content = {
            "title": request.title,
            "description": request.description,
            "item_type": request.item_type.value if request.item_type else None,
            "due_date": request.due_date,
        }
        # an owner may move a task along; rewording it is for the sender
        if any(v is not None for v in content.values()):
            policy.require_sender(current_user, authorised[0])
        item = service.update_item(
            handoff_id, item_id, current_user.user_id,
            status=request.status.value if request.status else None,
            expected_version=request.expected_version,
            **content,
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

    _, item = _authorised_item(db, HandoffService(db), handoff_id, item_id, current_user)
    return item_response(db, item)


@router.post("/{handoff_id}/items/{item_id}/decision", response_model=ItemResponse)
async def decide(
    handoff_id: str,
    item_id: str,
    request: DecisionRequest,
    db: Session = Depends(get_db),
    current_user: CurrentUser = Depends(get_current_user),
):
    """Accept, decline or query a task proposed to the caller."""

    service = HandoffService(db)
    with unit_of_work(db, HandoffItem, item_id, handoff_id=handoff_id):
        authorised = _authorised_item(db, service, handoff_id, item_id, current_user)
        item = service.decide(handoff_id, item_id, current_user.user_id,
                              request.decision.value, request.note, request.expected_version)
        response = item_response(db, item)
    return response


@router.post("/{handoff_id}/items/{item_id}/reply", response_model=ItemResponse)
async def reply(
    handoff_id: str,
    item_id: str,
    request: ReplyRequest,
    db: Session = Depends(get_db),
    current_user: CurrentUser = Depends(get_current_user),
):
    """The owner answers a query and proposes the task again."""

    service = HandoffService(db)
    with unit_of_work(db, HandoffItem, item_id, handoff_id=handoff_id):
        authorised = _authorised_item(db, service, handoff_id, item_id, current_user)
        item = service.reply(handoff_id, item_id, current_user.user_id, request.note,
                             request.expected_version)
        response = item_response(db, item)
    return response


@router.post("/{handoff_id}/items/{item_id}/propose", response_model=ItemResponse)
async def propose(
    handoff_id: str,
    item_id: str,
    request: Optional[VersionedRequest] = None,
    db: Session = Depends(get_db),
    current_user: CurrentUser = Depends(get_current_user),
):
    """The owner offers a task to the other party."""

    service = HandoffService(db)
    with unit_of_work(db, HandoffItem, item_id, handoff_id=handoff_id):
        authorised = _authorised_item(db, service, handoff_id, item_id, current_user)
        item = service.propose(handoff_id, item_id, current_user.user_id,
                               request.expected_version if request else None)
        response = item_response(db, item)
    return response


@router.post("/{handoff_id}/items/{item_id}/reassign", response_model=ItemResponse)
async def reassign(
    handoff_id: str,
    item_id: str,
    request: ReassignRequest,
    db: Session = Depends(get_db),
    current_user: CurrentUser = Depends(require_role("admin")),
):
    """Give a task to another person (admin only)."""

    service = HandoffService(db)
    with unit_of_work(db, HandoffItem, item_id, handoff_id=handoff_id):
        authorised = _authorised_item(db, service, handoff_id, item_id, current_user)
        item = service.reassign_item(handoff_id, item_id, current_user.user_id, request.to,
                                     request.reason, request.expected_version)
        response = item_response(db, item)
    return response
