"""Properties of the planned questions over generated handoffs.

The assertions use their own small text comparison, not the module's helpers.
"""

import random
import re
from datetime import datetime

from hypothesis import HealthCheck, given, settings, strategies as st

from app.domain import receiver_check as rc

from .strategies import views

SETTINGS = settings(max_examples=200, deadline=None,
                    suppress_health_check=[HealthCheck.too_slow])
seeds = st.integers(min_value=0, max_value=2**32)


def words(text):
    text = re.sub(r"(?<=\d),(?=\d{3}\b)", "", text.casefold())
    return " " + " ".join(re.findall(r"\d+(?:\.\d+)?|[^\W\d_]+|[%<>+&]", text)) + " "


def has(haystack, needle):
    return bool(words(needle).strip()) and words(needle) in words(haystack)


def grams(text):
    """Dose in mg, or None."""
    m = re.fullmatch(r"\s*([\d.,]+)\s*(mg|mcg|g)\s*", text)
    return None if not m else round(
        float(m[1].replace(",", "")) * {"g": 1000, "mg": 1, "mcg": 0.001}[m[2]], 6)


def every(questions):
    return [q for p in questions for q in (p, p.follow_up) if q]


@SETTINGS
@given(views(), seeds)
def test_shape_and_counts(view, seed):
    planned = rc.build_check(view, random.Random(seed))
    askable = rc.askable_facts(view)
    assert {"illness_severity", "allergy_status", "follow_up_deadline"} <= {f.ref for f in askable}
    assert 2 <= len(planned) <= rc.budget(view)
    assert len({q.fact_ref for q in planned}) == len(planned)
    assert {q.fact_ref for q in planned} <= {f.ref for f in askable}
    all_questions = every(planned)
    ids = [q.id for q in all_questions] + [o.id for q in all_questions for o in q.options]
    assert len(set(ids)) == len(ids)
    for q in all_questions:
        texts = [o.text for o in q.options]
        assert len(texts) == 5 and texts[-1] == "I am not sure"
        assert [o.id for o in q.options].count(q.correct_option_id) == 1
        assert q.correct_option_id != q.options[-1].id
        keys = [words(t) for t in texts]
        assert len(set(keys)) == 5 and "  " not in keys
        doses = [grams(t) for t in texts if grams(t) is not None]
        assert len(set(doses)) == len(doses)
        assert q.source_line == rc.source_line(view, q.fact_ref, q.field)
        assert "\n" not in q.source_line
    for q in planned:
        if q.follow_up:
            assert q.follow_up.is_follow_up and not q.is_follow_up
            assert q.follow_up.fact_ref == q.fact_ref and q.follow_up.field != q.field


@SETTINGS
@given(views(), seeds)
def test_high_risk_facts_come_first(view, seed):
    planned = rc.build_check(view, random.Random(seed))
    high = [q.kind in rc.HIGH_RISK_KINDS for q in planned]
    assert high == sorted(high, reverse=True)


@SETTINGS
@given(views(), seeds)
def test_no_wrong_option_is_true_for_the_handoff(view, seed):
    free = [view.summary, view.additional_notes or ""]
    free += [str(v) for f in view.facts for v in f.payload.values()]
    free += [t.title for t in view.tasks]
    for q in every(rc.build_check(view, random.Random(seed))):
        wrong = [o.text for o in q.options[:4] if o.id != q.correct_option_id]
        fact = next((f for f in view.facts if q.fact_ref == f"facts[{f.id}]"), None)
        task = next((t for t in view.tasks if q.fact_ref == f"items[{t.id}]"), None)
        pooled = q.field in ("drug", "substance", "reaction", "condition", "title") or (
            q.field == "action" and q.kind == "CONTINGENCY")
        for text in wrong:
            if pooled:
                assert not any(has(source, text) for source in free), (q.field, text)
        if fact is not None and q.kind == "MEDICATION":
            drug = words(str(fact.payload["drug"]))
            same = [f.payload for f in view.facts if f.kind == "MEDICATION"
                    and words(str(f.payload.get("drug", ""))) == drug]
            for text in wrong:
                if q.field == "action":
                    assert text not in [rc.ACTION_LABELS.get(p.get("action")) for p in same]
                if q.field in ("dose", "route", "frequency"):
                    values = [p.get(q.field, "") for p in same]
                    assert words(text) not in [words(v) for v in values]
                if q.field == "dose" and grams(text) is not None:
                    assert grams(text) not in [grams(v) for v in values]
                if q.field == "frequency" and words(text).strip() in ("bd", "twice daily"):
                    assert not {"BD", "q12h", "twice daily"} & set(values)
                if q.field == "route" and words(text).strip() in ("po", "oral"):
                    assert not {"PO", "oral", "by mouth"} & set(values)
        if task is not None and q.field == "owner":
            owners = {words(t.owner_label or "") for t in view.tasks
                      if words(t.title) == words(task.title)}
            staff = {words(s) for s in view.staff_labels}
            for text in wrong:
                assert words(text) in staff and words(text) not in owners


def test_owner_question_needs_three_other_people():
    from app.domain.types import HandoffView, TaskView
    task = TaskView(id="t", title="Serum potassium", item_type="LAB_TEST",
                    due_date=datetime(2026, 12, 25, 14), owner_label="dr.a@example.test")

    def fields(staff):
        view = HandoffView(id="h", summary="x", tasks=(task,), staff_labels=staff)
        return {q.field for seed in range(80)
                for q in every(rc.build_check(view, random.Random(seed))) if q.kind == "PENDING_TEST"}

    two = ("dr.a@example.test", "b@x.test", "B@x.test", "c@x.test")
    assert "owner" not in fields(two)
    assert "owner" in fields(two + ("d@x.test",))


@SETTINGS
@given(views(), seeds)
def test_deadline_options_are_two_hours_apart(view, seed):
    for q in every(rc.build_check(view, random.Random(seed))):
        if q.field not in ("due", "due_date", "date"):
            continue
        found = [o.text for o in q.options[:4] if o.text.endswith("UTC")]
        stamps = sorted(datetime.strptime(t, "%d %b %Y, %H:%M UTC") for t in found
                        if int(t.split()[2].rstrip(",")) >= 1000)
        assert all((b - a).total_seconds() >= 7200 for a, b in zip(stamps, stamps[1:]))


@SETTINGS
@given(views(), seeds)
def test_no_prompt_gives_an_answer_away(view, seed):
    planned = rc.build_check(view, random.Random(seed))
    for q in planned:
        for other in planned:
            assert not has(q.prompt, other.correct_text), (q.prompt, other.correct_text)
    for p in planned:
        if p.follow_up:
            assert not has(p.follow_up.prompt, p.follow_up.correct_text)
            for other in planned:
                if other is not p:
                    assert not has(p.follow_up.prompt, other.correct_text)
    kinds = {q.kind for q in planned}
    assert not {"ALLERGY", "ALLERGY_STATUS"} <= kinds


@SETTINGS
@given(views(), seeds)
def test_history_is_only_a_preference(view, seed):
    everything = []
    for i in range(4):
        state = rc.start(view, random.Random(seed + i), everything)
        assert len(state.questions) >= 2
        everything += [(q.fact_ref, q.field) for q in every(state.questions)]


@SETTINGS
@given(views(), seeds)
def test_same_seed_same_check(view, seed):
    assert rc.build_check(view, random.Random(seed)) == rc.build_check(view, random.Random(seed))
