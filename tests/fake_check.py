"""Stands in for app.services.check_service while that module is not there.

It works on real receiver_checks rows, so a test sets a check up the same way either way.
"""

from app.models.receiver_check import CheckStatusEnum, ReceiverCheck
from app.schemas.handoff import CheckSummary


class CheckService:
    def __init__(self, db):
        self.db = db

    def _rows(self, handoff_id, receiver_id, status):
        return self.db.query(ReceiverCheck).filter(
            ReceiverCheck.handoff_id == handoff_id,
            ReceiverCheck.receiver_id == receiver_id,
            ReceiverCheck.status == status)

    def open_check_id(self, handoff_id, user_id):
        row = self._rows(handoff_id, user_id, CheckStatusEnum.OPEN).first()
        return row.id if row else None

    def has_passed(self, handoff, receiver_id):
        return self._rows(handoff.id, receiver_id, CheckStatusEnum.PASSED).filter(
            ReceiverCheck.content_version == handoff.content_version).first() is not None

    def consume_passed(self, handoff, receiver_id):
        if not self.has_passed(handoff, receiver_id):
            return False
        self._rows(handoff.id, receiver_id, CheckStatusEnum.PASSED).update(
            {"status": CheckStatusEnum.CONSUMED})
        return True

    def void_open(self, handoff, reason):
        for status in (CheckStatusEnum.OPEN, CheckStatusEnum.PASSED):
            self._rows(handoff.id, handoff.assigned_to, status).update(
                {"status": CheckStatusEnum.VOID})

    def summary(self, handoff):
        return CheckSummary(
            open_check_id=self.open_check_id(handoff.id, handoff.assigned_to),
            passed=self.has_passed(handoff, handoff.assigned_to))
