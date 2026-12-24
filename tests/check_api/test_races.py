"""Two requests at once, each on its own connection."""

from threading import Barrier, Thread

import pytest
from sqlalchemy.orm import sessionmaker

from app.db.base import Base
from app.db.database import make_engine
from app.db.unit_of_work import unit_of_work
from app.exceptions import NotCurrentQuestion
from app.models.handoff import Handoff
from app.models.receiver_check import ReceiverCheck, ReceiverCheckQuestion
from app.models.user import RoleEnum, User
from app.services.check_service import CheckService
from tests.check_api.conftest import make_handoff

SENDER, RECEIVER = "sender-id", "receiver-id"


@pytest.fixture
def sessions(tmp_path):
    engine = make_engine(f"sqlite:///{(tmp_path / 'race.db').as_posix()}")
    Base.metadata.create_all(bind=engine)
    factory = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    with factory() as db:
        db.add_all(User(id=i, email=f"{i}@example.com", hashed_password="x",
                        role=RoleEnum("doctor"), is_active=True) for i in (SENDER, RECEIVER))
        db.commit()
    yield factory
    engine.dispose()


def new_handoff(sessions):
    with sessions() as db:
        return make_handoff(db, SENDER, RECEIVER)


def start(db, handoff_id):
    with unit_of_work(db):
        return CheckService(db).start(db.get(Handoff, handoff_id), RECEIVER)


def both_at_once(*calls):
    """Run each call on its own thread; returns what each returned or raised."""
    barrier, out = Barrier(len(calls)), [None] * len(calls)

    def run(n, call):
        barrier.wait()
        try:
            out[n] = call()
        except Exception as error:
            out[n] = error

    threads = [Thread(target=run, args=(n, call)) for n, call in enumerate(calls)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join(30)
    return out


def options(sessions, question_id):
    with sessions() as db:
        row = db.get(ReceiverCheckQuestion, question_id)
        wrong = next(o["id"] for o in row.options if o["id"] != row.correct_option_id)
        return row.correct_option_id, wrong


def answer(sessions, check_id, question_id, option_id):
    with sessions() as db:
        with unit_of_work(db):
            return CheckService(db).answer(check_id, RECEIVER, question_id, option_id)


def test_second_answer_with_stale_objects_is_refused(sessions):
    handoff_id = new_handoff(sessions)
    with sessions() as db:
        check = start(db, handoff_id)
    right, wrong = options(sessions, check.question.id)
    with sessions() as late:
        # loaded before the other request answered, and kept in this session
        held = (late.get(ReceiverCheck, check.id),
                late.get(ReceiverCheckQuestion, check.question.id))
        answer(sessions, check.id, check.question.id, wrong)
        with pytest.raises(NotCurrentQuestion):
            with unit_of_work(late):
                CheckService(late).answer(check.id, RECEIVER, check.question.id, right)
        assert held
    with sessions() as db:
        assert db.get(ReceiverCheckQuestion, check.question.id).selected_option_id == wrong


def test_same_question_answered_at_the_same_moment(sessions):
    for _ in range(10):
        handoff_id = new_handoff(sessions)
        with sessions() as db:
            check = start(db, handoff_id)
        picks = options(sessions, check.question.id)
        out = both_at_once(*(
            lambda pick=pick: answer(sessions, check.id, check.question.id, pick)
            for pick in picks))
        refused = [r for r in out if isinstance(r, Exception)]
        assert len(refused) == 1 and isinstance(refused[0], NotCurrentQuestion), out
        won = next(n for n, r in enumerate(out) if not isinstance(r, Exception))
        with sessions() as db:
            row = db.get(ReceiverCheckQuestion, check.question.id)
            assert row.selected_option_id == picks[won]


def test_two_starts_at_the_same_moment_give_one_check(sessions):
    def one(handoff_id):
        with sessions() as db:
            return start(db, handoff_id)

    for _ in range(10):
        handoff_id = new_handoff(sessions)
        first, second = both_at_once(*(lambda: one(handoff_id) for _ in range(2)))
        assert not isinstance(first, Exception), first
        assert not isinstance(second, Exception), second
        assert first.id == second.id
        with sessions() as db:
            assert db.query(ReceiverCheck).filter_by(handoff_id=handoff_id).count() == 1


def test_no_pass_survives_voiding_during_the_final_answer(sessions):
    def void(handoff_id):
        with sessions() as db:
            with unit_of_work(db):
                CheckService(db).void_open(db.get(Handoff, handoff_id), "Returned")

    for _ in range(20):
        handoff_id = new_handoff(sessions)
        with sessions() as db:
            check = start(db, handoff_id)
        for _ in range(check.budget - 1):
            right, _wrong = options(sessions, check.question.id)
            check = answer(sessions, check.id, check.question.id, right).check
        right, _wrong = options(sessions, check.question.id)

        answered, voided = both_at_once(
            lambda: answer(sessions, check.id, check.question.id, right),
            lambda: void(handoff_id))

        assert voided is None, voided
        assert not isinstance(answered, Exception) or isinstance(answered, NotCurrentQuestion), (
            answered)
        with sessions() as db:
            assert db.get(ReceiverCheck, check.id).status.value == "VOID"
