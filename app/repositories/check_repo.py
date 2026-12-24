"""Receiver check repository."""

from typing import List, Optional

from sqlalchemy.orm import Session

from app.models.receiver_check import CheckStatusEnum, ReceiverCheck, ReceiverCheckQuestion
from app.repositories.base import BaseRepository


class ReceiverCheckRepository(BaseRepository[ReceiverCheck]):
    def __init__(self, db: Session):
        super().__init__(db, ReceiverCheck)

    def find_by_handoff(self, handoff_id: str) -> List[ReceiverCheck]:
        """Oldest first."""
        return self.db.query(ReceiverCheck).filter(
            ReceiverCheck.handoff_id == handoff_id
        ).order_by(ReceiverCheck.created_at, ReceiverCheck.id).all()

    def find_open(self, handoff_id: str) -> Optional[ReceiverCheck]:
        return self.db.query(ReceiverCheck).filter(
            ReceiverCheck.handoff_id == handoff_id,
            ReceiverCheck.status == CheckStatusEnum.OPEN,
        ).first()

    def questions(self, check_id: str) -> List[ReceiverCheckQuestion]:
        return self.db.query(ReceiverCheckQuestion).filter(
            ReceiverCheckQuestion.check_id == check_id
        ).order_by(ReceiverCheckQuestion.position).all()

    def add_questions(self, questions: List[ReceiverCheckQuestion]) -> None:
        self.db.add_all(questions)
        self.db.flush()
