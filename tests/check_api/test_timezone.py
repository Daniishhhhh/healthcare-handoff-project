"""The check writes times in the zone the receiver's screen uses."""

import uuid
from datetime import datetime, timedelta, timezone
from random import Random
from types import SimpleNamespace
from zoneinfo import ZoneInfo

import pytest

from app.domain import receiver_check
from app.domain.types import HandoffView, TaskView
from app.models.handoff_item import HandoffItem, ItemStatusEnum, ItemTypeEnum
from app.models.receiver_check import ReceiverCheckQuestion

IST = ZoneInfo("Asia/Kolkata")
NOW = datetime(2026, 12, 25, 5, 11)


def view(deadline=NOW, **extra) -> HandoffView:
    fields = dict(
        id="h", summary="Synthetic summary.", priority="MEDIUM", illness_severity="UNSTABLE",
        allergy_status="NONE_KNOWN", follow_up_deadline=deadline, facts=(),
        tasks=(TaskView(id="t", title="Repeat CRP", item_type="LAB_TEST", due_date=NOW,
                        owner_id="u", owner_label="a@example.com"),))
    return HandoffView(**{**fields, **extra})


@pytest.mark.parametrize("zone,written", [
    (timezone.utc, "25 Dec 2026, 05:11 UTC"),
    (ZoneInfo("UTC"), "25 Dec 2026, 05:11 UTC"),
    (ZoneInfo("Europe/London"), "25 Dec 2026, 05:11 UTC"),  # offset zero in winter
    (IST, "25 Dec 2026, 10:41 UTC+05:30"),
    (ZoneInfo("America/New_York"), "25 Dec 2026, 00:11 UTC-05:00"),
])
def test_how_a_time_is_written(zone, written):
    assert receiver_check.format_datetime(NOW, zone) == written
    assert written in receiver_check.source_line(view(), "follow_up_deadline", zone=zone)
    assert written in receiver_check.source_line(view(), "items[t]", zone=zone)


@pytest.mark.parametrize("edge", [datetime.max, datetime.min])
def test_a_time_no_zone_can_hold_stays_in_utc(edge):
    for zone in (IST, ZoneInfo("America/New_York")):
        text = receiver_check.format_datetime(edge, zone)
        assert str(edge.year) in text


def questions(zone, seed, ref, field, **extra):
    fact = next(f for f in receiver_check.askable_facts(view(**extra)) if f.ref == ref)
    return receiver_check._build(view(**extra), fact, field, Random(1), "",
                                 lambda *_: Random(seed), zone=zone)


@pytest.mark.parametrize("seed", range(20))
@pytest.mark.parametrize("ref,field", [("follow_up_deadline", "due"), ("items[t]", "due_date")])
def test_the_same_instants_are_offered_in_every_zone(seed, ref, field):
    """Or a receiver could reopen in another zone and keep what both lists share."""
    def instants(zone):
        built = questions(zone, seed, ref, field)
        parsed = {}
        for option in built.options[:4]:
            text, _, offset = option.text.partition(" UTC")
            local = datetime.strptime(text, "%d %b %Y, %H:%M")
            hours, minutes = (offset[1:] or "00:00").split(":")
            delta = timedelta(hours=int(hours), minutes=int(minutes))
            parsed[option.id == built.correct_option_id, local - delta] = True
        return set(parsed)

    utc = instants(timezone.utc)
    assert instants(IST) == utc
    assert instants(ZoneInfo("Pacific/Kiritimati")) == utc
    assert (True, NOW) in utc


def test_the_date_question_uses_the_local_date_and_names_the_zone():
    late = datetime(2026, 12, 25, 20, 0)  # already the 26th in India
    built = questions(IST, 3, "follow_up_deadline", "date", deadline=late)
    correct = next(o.text for o in built.options if o.id == built.correct_option_id)
    assert correct == "26 Dec 2026"
    assert "(Asia/Kolkata time)" in built.prompt
    assert "(UTC)" in questions(timezone.utc, 3, "follow_up_deadline", "date").prompt


@pytest.mark.parametrize("seed", range(30))
def test_a_time_shown_in_one_zone_is_not_asked_again_in_another(seed):
    missed = SimpleNamespace(
        fact_ref="items[t]", kind="PENDING_TEST", field="due_date", prompt="When is it due?",
        is_correct=False, source_line=receiver_check.source_line(view(), "items[t]"))
    stable = view(illness_severity="STABLE")  # two questions, others to choose from
    seen = receiver_check.shown_text([missed], stable, IST)
    planned = receiver_check.build_check(stable, Random(seed), shown=seen, zone=IST)
    due = "25 Dec 2026, 10:41 UTC+05:30"
    assert not [q for q in planned if q.correct_text == due]


# ---------------------------------------------------------------- the API

def start(api, handoff_id, body=None):
    return api.client.post(f"/handoffs/{handoff_id}/checks", json=body, headers=api.receiver)


def with_a_pending_test(api) -> str:
    """Four kinds of high-risk fact and four questions, so the test is always asked
    about, and its source line holds its due time."""
    handoff_id = api.handoff(4)
    api.db.add(HandoffItem(
        id=str(uuid.uuid4()), handoff_id=handoff_id, title="Repeat CRP",
        item_type=ItemTypeEnum.LAB_TEST, status=ItemStatusEnum.OPEN, owner_id=api.sender_id,
        due_date=datetime.utcnow() + timedelta(days=1)))
    api.db.commit()
    return handoff_id


def texts(api, check_id):
    api.db.expire_all()
    rows = api.db.query(ReceiverCheckQuestion).filter_by(check_id=check_id).all()
    return " ".join([r.prompt + r.source_line + str(r.options) for r in rows])


@pytest.mark.parametrize("body", [None, {}, {"timezone": "UTC"}])
def test_the_default_zone_is_utc(api, body):
    response = start(api, with_a_pending_test(api), body)
    assert response.status_code == 200, response.text
    written = texts(api, response.json()["id"])
    assert " UTC" in written and "UTC+" not in written


@pytest.mark.parametrize("name", ["Asia/Kolkata", "Asia/Calcutta"])
def test_a_check_is_written_in_the_zone_it_was_started_in(api, name):
    handoff_id = with_a_pending_test(api)
    check = start(api, handoff_id, {"timezone": name}).json()
    written = texts(api, check["id"])
    assert "UTC+05:30" in written
    assert " UTC\"" not in written and " UTC'" not in written
    # the open check comes back as it was built
    again = start(api, handoff_id, {"timezone": "UTC"}).json()
    assert again == check


@pytest.mark.parametrize("body", [
    {"timezone": "Mars/Olympus"}, {"timezone": ""}, {"timezone": "America"},
    {"timezone": "../x"}, {"timezone": "a" * 500}, {"timezone": None}, {"zone": "UTC"},
])
def test_an_unknown_zone_is_refused(api, body):
    response = start(api, api.handoff(4), body)
    assert response.status_code == 422, response.text
    assert response.json()["error"] == "VALIDATION_ERROR"
