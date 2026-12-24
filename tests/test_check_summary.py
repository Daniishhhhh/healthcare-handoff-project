"""The list serializer works out "check" for a page at once; it must say what the service says."""

import uuid
from datetime import datetime

import pytest

from app.api.v1.serializers import handoff_responses
from app.models.handoff import Handoff
from app.models.receiver_check import CheckStatusEnum, ReceiverCheck
from app.services.check_service import CheckService
from tests import helpers

CASES = {
    "none": [],
    "open": [("OPEN", 0)],
    "passed": [("PASSED", 0)],
    "consumed": [("CONSUMED", 0)],
    "failed and void": [("FAILED", 0), ("VOID", 0), ("VOID", 0)],
    "all failed": [("FAILED", 0)] * 3,
    "older content": [("PASSED", -1), ("FAILED", -1), ("VOID", -1)],
    "open on older content": [("OPEN", -1)],
}


@pytest.mark.parametrize("rows", CASES.values(), ids=CASES)
@pytest.mark.parametrize("accepted", [False, True])
def test_the_page_summary_matches_the_service(client, db_session, rows, accepted):
    world = helpers.World(client)
    handoff = db_session.get(Handoff, world.handoff_id)
    handoff.accepted_at = datetime.utcnow() if accepted else None
    handoff.content_version = 2
    for status, age in rows:
        db_session.add(ReceiverCheck(
            id=str(uuid.uuid4()), handoff_id=handoff.id, receiver_id=handoff.assigned_to,
            content_version=2 + age, status=CheckStatusEnum(status), budget=2))
    db_session.commit()

    page = handoff_responses(db_session, [handoff])[0].check

    assert page == CheckService(db_session).summary(handoff)
