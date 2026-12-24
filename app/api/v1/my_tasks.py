"""GET /me/tasks: the open tasks I own and those proposed to me."""

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app import policy
from app.api.check_lock import locked_stub
from app.api.v1.serializers import item_responses, patient_names
from app.db.database import get_db
from app.dependencies import CurrentUser, get_current_user
from app.models.handoff import Handoff, HandoffStatusEnum
from app.models.handoff_item import HandoffItem, ItemStatusEnum, TransferStateEnum
from app.schemas.me import MyTask, MyTasksResponse

router = APIRouter(prefix="/me", tags=["me"])


def _entries(db: Session, user_id: str, rows) -> list:
    """`rows` are (item, handoff). A locked handoff gives one entry, under its own id.

    Locked entries come first, by handoff id: their place among the others would show when
    the hidden task is due.
    """
    locks = policy.open_checks(db, user_id, [h.id for _, h in rows])
    names = patient_names(db, {h.patient_id for _, h in rows})
    full = iter(item_responses(db, [i for i, h in rows if h.id not in locks]))
    entries, stubbed = [], set()
    for _, handoff in rows:
        name = names.get(handoff.patient_id)
        if handoff.id not in locks:
            entries.append(MyTask(**next(full).model_dump(), patient_name=name))
        elif handoff.id not in stubbed:
            stubbed.add(handoff.id)
            entries.append(locked_stub(handoff, name, locks[handoff.id]))
    return sorted(entries, key=lambda e: (0, e.id) if getattr(e, "locked", False) else (1, ""))


@router.get("/tasks", response_model=MyTasksResponse)
async def my_tasks(
    db: Session = Depends(get_db),
    current_user: CurrentUser = Depends(get_current_user),
):
    """Soonest due first; tasks without a due date last."""
    me = current_user.user_id
    query = (
        db.query(HandoffItem, Handoff)
        .join(Handoff, Handoff.id == HandoffItem.handoff_id)
        .filter(HandoffItem.status != ItemStatusEnum.COMPLETED)
        .order_by(HandoffItem.due_date.is_(None), HandoffItem.due_date, HandoffItem.id)
    )
    owned = query.filter(HandoffItem.owner_id == me).all()
    # nothing is offered to anyone while the handoff is still being written
    proposed = query.filter(
        HandoffItem.proposed_to == me,
        HandoffItem.transfer_state == TransferStateEnum.PROPOSED,
        Handoff.status != HandoffStatusEnum.DRAFT,
    ).all()
    return MyTasksResponse(owned=_entries(db, me, owned), proposed=_entries(db, me, proposed))
