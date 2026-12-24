"""Handoff fact repository."""

import uuid
from typing import Iterable, List, Tuple

from sqlalchemy.orm import Session

from app.models.handoff_fact import FactKindEnum, HandoffFact
from app.repositories.base import BaseRepository


class HandoffFactRepository(BaseRepository[HandoffFact]):
    def __init__(self, db: Session):
        super().__init__(db, HandoffFact)

    def find_by_handoff(self, handoff_id: str) -> List[HandoffFact]:
        return self.db.query(HandoffFact).filter(
            HandoffFact.handoff_id == handoff_id
        ).order_by(HandoffFact.position, HandoffFact.id).all()

    def replace(self, handoff_id: str, facts: Iterable[Tuple[str, dict]]) -> List[HandoffFact]:
        """Swap the whole list for (kind, payload) pairs, in the given order."""
        for old in self.find_by_handoff(handoff_id):
            self.db.delete(old)
        new = [
            HandoffFact(id=str(uuid.uuid4()), handoff_id=handoff_id, kind=FactKindEnum(kind),
                        payload=payload, position=position)
            for position, (kind, payload) in enumerate(facts)
        ]
        self.db.add_all(new)
        self.db.flush()
        return new
