"""Hypothesis strategies for synthetic handoff views."""

from datetime import datetime

from hypothesis import strategies as st

from app.domain import check_pools as pools
from app.domain.types import FactView, HandoffView, TaskView

FIXED = ("Penicillin", "Metformin", "Warfarin", "Zorblax", "Vexamab 2", "potassium repeat",
         "hold Metformin", "if unstable call", "Stable", "High", "Start", "Rash", "watcher",
         "temperature above 38.5 C", "No known allergies", "oral", "5 mg", "dr.a@example.test",
         "Full blood count", "", "  ", "---")
words = st.one_of(
    st.sampled_from(FIXED + pools.DRUGS[:8] + pools.TESTS[:5] + pools.ACTIONS[:4]),
    st.text(alphabet="abcxyz ABC019.-", max_size=14))
# a view that mentions most of a pool
crowded = st.sampled_from([", ".join(p[:-2]) for p in (
    pools.DRUGS, pools.TESTS, pools.CONDITIONS, pools.ACTIONS, pools.REACTIONS)])
maybe = st.one_of(st.none(), words)
doses = st.one_of(st.none(), words, st.sampled_from(
    ["5 mg", "25 mg", "500mg", "0.5 g", "1 g", "1,000 mg", "1000 mcg", "1 mg", "10 units",
     "0.001 mg", "99999 mg", "2 puffs", "5-10 mg"]))
times = st.one_of(
    st.none(),
    st.datetimes(min_value=datetime(2026, 1, 1), max_value=datetime(2027, 12, 31)),
    st.sampled_from([datetime.min, datetime.max, datetime(2026, 12, 25, 14)]))
staff = st.lists(st.one_of(
    st.sampled_from(["dr.a@example.test", "dr.b@example.test", "DR.B@example.test",
                     "nurse.c@example.test", "nurse.d@example.test", "dr.e@example.test"]),
    words), max_size=7).map(tuple)


def _payload(**parts):
    return st.fixed_dictionaries(parts).map(lambda d: {k: v for k, v in d.items() if v is not None})


fact_bodies = st.one_of(
    st.tuples(st.just("MEDICATION"), _payload(
        drug=words,
        action=st.sampled_from(["START", "STOP", "INCREASE", "DECREASE", "HOLD", "BOGUS"]),
        dose=doses,
        route=st.sampled_from([None, "oral", "PO", "IV", "by mouth", "via tube"]),
        frequency=st.sampled_from([None, "BD", "q12h", "twice daily", "q8h", "PRN", "with food"]),
        reason=maybe)),
    st.tuples(st.just("ALLERGY"), _payload(
        substance=words, reaction=maybe,
        severity=st.sampled_from([None, "MILD", "MODERATE", "SEVERE"]))),
    st.tuples(st.just("CONTINGENCY"), _payload(condition=words, action=words)))

task_bodies = st.fixed_dictionaries(dict(
    title=words, item_type=st.sampled_from(["LAB_TEST", "LAB_TEST", "FOLLOW_UP"]),
    due_date=times, owner_label=st.one_of(st.none(), st.just("dr.a@example.test"), words),
    done=st.sampled_from([False, False, True])))


@st.composite
def views(draw):
    facts = draw(st.lists(fact_bodies, max_size=7))
    tasks = draw(st.lists(task_bodies, max_size=4))
    return HandoffView(
        id="h1",
        summary=draw(st.one_of(words, words, crowded)),
        additional_notes=draw(maybe),
        priority=draw(st.sampled_from(["LOW", "MEDIUM", "HIGH", "CRITICAL"])),
        illness_severity=draw(st.sampled_from([None, "STABLE", "WATCHER", "UNSTABLE"])),
        allergy_status=draw(st.sampled_from(["UNKNOWN", "NONE_KNOWN", "HAS_ALLERGIES"])),
        follow_up_deadline=draw(times),
        facts=tuple(FactView(f"f{i}", kind, body) for i, (kind, body) in enumerate(facts)),
        tasks=tuple(TaskView(id=f"t{i}", **body) for i, body in enumerate(tasks)),
        staff_labels=draw(staff))
