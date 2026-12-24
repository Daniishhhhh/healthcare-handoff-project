"""Endpoints about the caller."""

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.db.database import get_db
from app.dependencies import CurrentUser, get_current_user
from app.schemas.check import MissedFactsResponse
from app.services.check_service import CheckService

router = APIRouter(prefix="/me", tags=["me"])


@router.get("/missed-facts", response_model=MissedFactsResponse)
async def missed_facts(
    db: Session = Depends(get_db),
    current_user: CurrentUser = Depends(get_current_user),
):
    """What receivers of the caller's handoffs got wrong, by kind and field."""
    return CheckService(db).missed_facts(current_user.user_id)
