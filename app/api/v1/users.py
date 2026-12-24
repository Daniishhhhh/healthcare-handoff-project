"""User endpoints."""

from fastapi import APIRouter, Depends, Query
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.api.v1.serializers import user_response
from app.auth.schemas import UserResponse
from app.db.database import get_db
from app.db.unit_of_work import unit_of_work
from app.dependencies import CurrentUser, get_current_user, require_role
from app.models.user import User
from app.schemas.common import MAX_OFFSET
from app.schemas.user import UserList, UserPatch, UserSummary
from app.services.user_service import UserService

router = APIRouter(prefix="/users", tags=["users"])


@router.get("", response_model=UserList)
async def list_users(
    q: str = Query("", max_length=255),
    limit: int = Query(50, ge=1, le=100),
    offset: int = Query(0, ge=0, le=MAX_OFFSET),
    db: Session = Depends(get_db),
    current_user: CurrentUser = Depends(get_current_user),
):
    """Active users, for the assignee picker."""
    query = db.query(User).filter(User.is_active.is_(True))
    if q:
        query = query.filter(func.lower(User.email).contains(q.lower(), autoescape=True))
    users = query.order_by(User.email).offset(offset).limit(limit).all()
    return UserList(
        total=query.count(),
        limit=limit,
        offset=offset,
        items=[UserSummary(id=u.id, email=u.email, role=u.role.value) for u in users],
    )


@router.patch("/{user_id}", response_model=UserResponse)
async def update_user(
    user_id: str,
    request: UserPatch,
    db: Session = Depends(get_db),
    current_user: CurrentUser = Depends(require_role("admin")),
):
    """Change a user's role or active flag (admin only)."""
    with unit_of_work(db):
        user = UserService(db).update_user(
            user_id, current_user.user_id, role=request.role, is_active=request.is_active
        )
        response = user_response(user)
    return response
