"""Receiver check endpoints (paths under /handoffs and /checks)."""

from typing import Optional

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.db.database import get_db
from app.db.unit_of_work import unit_of_work
from app.dependencies import CurrentUser, get_current_user
from app.schemas.check import (
    AnswerRequest, AnswerResponse, CheckResponse, CheckStartRequest,
)
from app.services.check_service import CheckService
from app.services.handoff_service import HandoffService

router = APIRouter(tags=["checks"])


@router.post("/handoffs/{handoff_id}/checks", response_model=CheckResponse)
async def start_check(
    handoff_id: str,
    request: Optional[CheckStartRequest] = None,
    db: Session = Depends(get_db),
    current_user: CurrentUser = Depends(get_current_user),
):
    """Start a check, or return the one already open (receiver only)."""
    with unit_of_work(db):
        handoff = HandoffService(db).require_handoff(handoff_id)
        check = CheckService(db).start(handoff, current_user.user_id,
                                       (request or CheckStartRequest()).zone())
    return check


@router.get("/checks/{check_id}", response_model=CheckResponse)
async def get_check(
    check_id: str,
    db: Session = Depends(get_db),
    current_user: CurrentUser = Depends(get_current_user),
):
    return CheckService(db).get(check_id, current_user.user_id)


@router.post("/checks/{check_id}/answers", response_model=AnswerResponse)
async def answer_check(
    check_id: str,
    request: AnswerRequest,
    db: Session = Depends(get_db),
    current_user: CurrentUser = Depends(get_current_user),
):
    # a wrong answer is a normal response, so it is committed like any other
    with unit_of_work(db):
        outcome = CheckService(db).answer(
            check_id, current_user.user_id, request.question_id, request.option_id)
    return outcome


@router.post("/checks/{check_id}/reopen", response_model=CheckResponse)
async def reopen_check(
    check_id: str,
    db: Session = Depends(get_db),
    current_user: CurrentUser = Depends(get_current_user),
):
    """Void the open check so the handoff can be read again."""
    with unit_of_work(db):
        check = CheckService(db).reopen(check_id, current_user.user_id)
    return check
