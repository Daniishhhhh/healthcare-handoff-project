"""State machine, pass rule, guess probabilities, selection order and determinism."""

import itertools
import os
import random
import re
import subprocess
import sys
from dataclasses import replace
from datetime import datetime
from fractions import Fraction
from pathlib import Path
from random import Random

import pytest

from app.domain import receiver_check as rc
from app.domain.types import FactView, HandoffView, TaskView

from .rich import RICH

ROOT = Path(__file__).resolve().parents[2]


def sample(severity="UNSTABLE", priority="HIGH"):
    return HandoffView(
        id="h1", summary="Synthetic: admitted with pneumonia.", priority=priority,
        illness_severity=severity, allergy_status="HAS_ALLERGIES",
        follow_up_deadline=datetime(2026, 12, 25, 14, 0),
        facts=(
            FactView("a1", "ALLERGY", {"substance": "Penicillin", "reaction": "Rash"}),
            FactView("m1", "MEDICATION", {"drug": "Metformin", "action": "HOLD", "dose": "500 mg",
                                          "route": "oral", "frequency": "twice daily"}),
            FactView("m2", "MEDICATION", {"drug": "Furosemide", "action": "START",
                                          "dose": "40 mg", "route": "IV", "frequency": "OD"}),
            FactView("c1", "CONTINGENCY", {"condition": "lactate keeps rising",
                                           "action": "bleep the night consultant"}),
        ),
        tasks=(TaskView(id="t1", title="Repeat urea and electrolytes", item_type="LAB_TEST",
                        due_date=datetime(2026, 12, 25, 6, 0), owner_label="dr.a@example.test"),),
        staff_labels=("dr.b@example.test", "nurse.c@example.test", "nurse.d@example.test"))


def bare():
    return HandoffView(id="h2", summary="")


def option(question, right):
    if right:
        return question.correct_option_id
    return next(o.id for o in question.options[:4] if o.id != question.correct_option_id)


def run(state, first, follow):
    """first: right/wrong per planned question; follow: right/wrong for any follow-up."""
    plan = [q.id for q in state.questions]
    while (q := rc.next_question(state)) is not None:
        right = follow if q.is_follow_up else first[plan.index(q.id)]
        state, _ = rc.answer(state, q.id, option(q, right))
    return state


VIEWS = {2: sample("STABLE"), 3: sample("WATCHER"), 4: sample("UNSTABLE")}


@pytest.mark.parametrize("view,expected", [
    (sample("STABLE"), 2), (sample("WATCHER"), 3), (sample("UNSTABLE"), 4),
    (sample("STABLE", "CRITICAL"), 4), (sample(None, "LOW"), 2)])
def test_budget(view, expected):
    assert rc.budget(view) == expected
    assert len(rc.build_check(view, random.Random(1))) == expected


def test_zero_questions_is_impossible():
    assert [f.kind for f in rc.askable_facts(bare())] == [
        "ILLNESS_SEVERITY", "ALLERGY_STATUS", "DEADLINE"]
    for seed in range(50):
        planned = rc.build_check(bare(), random.Random(seed))
        assert len(planned) == 2 and all(q.follow_up for q in planned)


def test_one_of_each_high_risk_kind_first():
    for seed in range(60):
        planned = rc.build_check(sample(), random.Random(seed))
        assert sorted(q.kind for q in planned) == [
            "ALLERGY", "CONTINGENCY", "MEDICATION", "PENDING_TEST"]


def test_a_repeated_answer_in_a_source_line_does_not_drop_a_high_risk_fact():
    view = HandoffView(
        id="h3", summary="x", illness_severity="STABLE", allergy_status="NONE_KNOWN",
        follow_up_deadline=datetime(2026, 12, 25, 14),
        facts=(FactView("c1", "CONTINGENCY", {"condition": "Zorblax is refused",
                                              "action": "ring pharmacy"}),
               FactView("m1", "MEDICATION", {"drug": "Zorblax", "action": "START"})))
    for seed in range(60):
        planned = rc.build_check(view, random.Random(seed))
        assert {q.kind for q in planned} == {"CONTINGENCY", "MEDICATION"}


def asked(view, field, seeds=300, history=()):
    for seed in range(seeds):
        for p in rc.build_check(view, random.Random(seed), history):
            for q in (p, p.follow_up):
                if q and q.field == field:
                    yield q


def one_fact(kind, **payload):
    return HandoffView(id="h4", summary="x", facts=(FactView("f1", kind, payload),))


def test_allergen_options_mix_drugs_and_other_things():
    from app.domain import check_pools as pools
    for substance in ("Latex", "Penicillin"):
        wrong = {o.text for q in asked(one_fact("ALLERGY", substance=substance), "substance")
                 for o in q.options[:4]}
        assert wrong & set(pools.NON_DRUG_ALLERGENS) and wrong & set(pools.DRUGS)


def test_severe_can_be_the_answer():
    view = one_fact("ALLERGY", substance="Penicillin", severity="SEVERE")
    assert any(q.correct_text == "Severe" for q in asked(view, "severity"))


@pytest.mark.parametrize("field,view,key", [
    ("due", HandoffView(id="h", summary="x", follow_up_deadline=datetime(2026, 12, 25, 14)),
     lambda t: datetime.strptime(t, "%d %b %Y, %H:%M UTC")),
    ("dose", one_fact("MEDICATION", drug="Zorblax", action="START", dose="40 mg"),
     lambda t: float(t.split()[0])),
    ("condition", one_fact("CONTINGENCY", condition="SBP < 90", action="ring"),
     lambda t: float(t.split()[-1])),
])
def test_the_right_value_is_evenly_spread_over_the_ranks(field, view, key):
    ranks = [0, 0, 0, 0]
    for q in asked(view, field, seeds=800):
        ranks[sorted((o.text for o in q.options[:4]), key=key).index(q.correct_text)] += 1
    assert min(ranks) > sum(ranks) / 6, ranks


@pytest.mark.parametrize("field,payload,never", [
    ("frequency", {"frequency": "TDS"}, {"q8h"}),
    ("frequency", {"frequency": "every 6 hours"}, {"four times daily"}),
    ("frequency", {"frequency": "nocte"}, {"once daily"}),
])
def test_overlapping_frequencies_are_never_offered(field, payload, never):
    view = one_fact("MEDICATION", drug="Zorblax", action="START", **payload)
    seen = {o.text for q in asked(view, field) for o in q.options[:4]}
    assert seen and not seen & never


@pytest.mark.parametrize("kind,field,payload,never", [
    ("ALLERGY", "substance", {"substance": "Opiates"}, {"Morphine", "Codeine", "Tramadol"}),
    ("ALLERGY", "substance", {"substance": "Penicillins"}, {"Amoxicillin", "Penicillin"}),
    ("ALLERGY", "reaction", {"substance": "Zorblax", "reaction": "N&V"}, {"Vomiting", "Nausea"}),
    ("ALLERGY", "reaction", {"substance": "Zorblax", "reaction": "Itch"}, {"Itching"}),
    ("CONTINGENCY", "condition", {"condition": "melaena", "action": "ring"},
     {"black stools appear"}),
    ("CONTINGENCY", "condition", {"condition": "fits", "action": "ring"}, {"a seizure occurs"}),
    ("MEDICATION", "drug", {"drug": "Eliquis", "action": "START"}, {"Apixaban"}),
])
def test_another_name_for_the_answer_is_never_offered(kind, field, payload, never):
    seen = {o.text for q in asked(one_fact(kind, **payload), field) for o in q.options[:4]}
    assert seen and not seen & never


@pytest.mark.parametrize("condition,allowed", [
    ("temperature goes above 38 degrees", set(range(35, 42))),
    ("urine below 250 ml", set(range(100, 401, 50))),
    ("SBP < 90", set(range(60, 121, 10))),
    ("GCS below 13", set(range(10, 16))),
])
def test_other_thresholds_are_as_plausible_as_the_written_one(condition, allowed):
    view = one_fact("CONTINGENCY", condition=condition, action="ring")
    for q in asked(view, "condition", seeds=100):
        values = {int(x) for o in q.options[:4] for x in o.text.split() if x.isdigit()}
        assert len(values) == 4 and values <= allowed, values


@pytest.mark.parametrize("action", ["transfuse 1 unit", "call 2222"])
def test_a_single_unit_or_a_phone_number_is_not_varied(action):
    for q in asked(one_fact("CONTINGENCY", condition="melaena", action=action), "action", seeds=60):
        word = action.split()[0]
        assert sum(bool(re.match(word + r" \d", o.text)) for o in q.options[:4]) == 1, q.options


def test_a_full_stop_does_not_mark_the_answer():
    view = one_fact("CONTINGENCY", condition="Breathing gets worse.", action="ring")
    for q in asked(view, "condition", seeds=60):
        assert not any(o.text.endswith(".") for o in q.options[:4])


def test_a_stopped_drug_is_not_asked_about_as_to_be_given():
    view = one_fact("MEDICATION", drug="Warfarin", action="STOP", route="oral", frequency="OD")
    for field in ("route", "frequency"):
        prompts = [q.prompt for q in asked(view, field)]
        assert prompts and not any("to be given" in p for p in prompts)


def test_next_check_prefers_unasked_facts_and_fields():
    view = sample("STABLE")
    for seed in range(40):
        first = rc.start(view, random.Random(seed))
        history = [(q.fact_ref, q.field) for q in first.questions]
        second = rc.start(view, random.Random(seed + 1000), history)
        assert not {q.fact_ref for q in second.questions} & {ref for ref, _ in history}


def test_every_kind_asks_two_fields():
    seen = {}
    for seed in range(200):
        for view in (sample(), bare()):
            for p in rc.build_check(view, random.Random(seed)):
                for q in (p, p.follow_up):
                    seen.setdefault(q.kind, set()).add(q.field)
            # allergy status comes last, so it shows once severity and deadline were asked
            for p in rc.build_check(view, random.Random(seed),
                                    [("illness_severity", "priority"),
                                     ("follow_up_deadline", "due")]):
                for q in (p, p.follow_up):
                    seen.setdefault(q.kind, set()).add(q.field)
    assert set(seen) == set(rc.HIGH_RISK_KINDS + rc.ALWAYS_KINDS)
    assert all(len(fields) >= 2 for fields in seen.values()), seen


@pytest.mark.parametrize("asked", [2, 3, 4])
@pytest.mark.parametrize("follow", [True, False])
def test_pass_rule_exact(asked, follow):
    state = rc.start(VIEWS[asked], random.Random(5))
    assert len(state.questions) == asked
    for first in itertools.product([True, False], repeat=asked):
        outcome = rc.result(run(state, first, follow))
        wrong = first.count(False)
        assert outcome.passed == (wrong <= (1 if asked == 4 else 0))
        assert (outcome.asked, outcome.first_correct) == (asked, asked - wrong)


@pytest.mark.parametrize("asked,probability", [
    (2, Fraction(1, 16)), (3, Fraction(1, 64)), (4, Fraction(13, 256))])
def test_guess_probability_by_enumeration(asked, probability):
    start = rc.start(VIEWS[asked], random.Random(11))
    passed = total = 0
    for picks in itertools.product(range(4), repeat=asked):
        state = start
        choices = dict(zip((q.id for q in start.questions), picks))
        while (q := rc.next_question(state)) is not None:
            state, _ = rc.answer(state, q.id, q.options[choices.get(q.id, 0)].id)
        passed += rc.result(state).passed
        total += 1
    assert total == 4 ** asked
    assert Fraction(passed, total) == probability


def test_wrong_answer_shows_line_then_follow_up_once():
    state = rc.start(sample(), random.Random(3))
    q = rc.next_question(state)
    state, outcome = rc.answer(state, q.id, q.options[-1].id)  # "I am not sure"
    assert not outcome.correct and outcome.source_line == q.source_line
    follow = rc.next_question(state)
    assert follow.is_follow_up and follow.fact_ref == q.fact_ref and follow.field != q.field
    assert rc.result(state) is None
    state, _ = rc.answer(state, follow.id, follow.options[-1].id)
    assert rc.next_question(state).id == state.questions[1].id
    q2 = rc.next_question(state)
    state, outcome = rc.answer(state, q2.id, q2.correct_option_id)
    assert outcome == rc.AnswerOutcome(True, None)
    q3 = rc.next_question(state)
    assert not q3.is_follow_up
    assert rc.history_of(state) == (
        (q.fact_ref, q.field), (q2.fact_ref, q2.field), (q3.fact_ref, q3.field),
        (q.fact_ref, follow.field))


def test_a_question_shown_but_not_answered_counts_as_asked():
    view = sample("STABLE")
    for seed in range(40):
        state = rc.start(view, random.Random(seed))
        shown = rc.next_question(state)  # then the receiver reopens to read
        history = rc.history_of(state)
        assert history == ((shown.fact_ref, shown.field),)
        again = rc.start(view, random.Random(seed + 1000), history)
        assert shown.fact_ref not in {q.fact_ref for q in again.questions}


@pytest.mark.parametrize("view", RICH)
def test_pools_do_not_run_out_on_a_long_handoff(view):
    for seed in range(50):
        planned = rc.build_check(view, random.Random(seed))
        assert sorted(q.kind for q in planned) == sorted(rc.HIGH_RISK_KINDS)
    asked = {(q.fact_ref, q.field) for seed in range(300)
             for p in rc.build_check(view, random.Random(seed))
             for q in (p, p.follow_up) if q}
    for contingency in (f for f in view.facts if f.kind == "CONTINGENCY"):
        ref = f"facts[{contingency.id}]"
        assert {(ref, "condition"), (ref, "action")} <= asked


@pytest.mark.parametrize("dose", ["1 tablet", "2 tablets", "1 unit", "10 units", "2 puffs"])
def test_dose_unit_agrees_with_the_amount(dose):
    view = HandoffView(id="h5", summary="x", facts=(
        FactView("m1", "MEDICATION", {"drug": "Zorblax", "action": "START", "dose": dose}),))
    seen = 0
    for seed in range(100):
        for p in rc.build_check(view, random.Random(seed)):
            for q in (p, p.follow_up):
                if q and q.field == "dose":
                    for text in (o.text for o in q.options[:4]):
                        amount, unit = text.split()
                        assert unit.endswith("s") == (amount != "1"), text
                    seen += 1
    assert seen


def test_rejected_answers():
    state = rc.start(sample(), random.Random(3))
    q, later = state.questions[0], state.questions[1]
    for bad_question, bad_option, code in (
            (later.id, later.correct_option_id, "NOT_CURRENT_QUESTION"),
            (q.id, "nope", "UNKNOWN_OPTION")):
        with pytest.raises(rc.CheckError) as error:
            rc.answer(state, bad_question, bad_option)
        assert error.value.code == code
    after, _ = rc.answer(state, q.id, q.correct_option_id)
    with pytest.raises(rc.CheckError):
        rc.answer(after, q.id, q.correct_option_id)
    assert state.questions[0].selected_option_id is None  # immutable


def test_stored_records_rebuild_the_state_at_every_step():
    state = rc.start(sample(), random.Random(9))
    while True:
        assert rc.restore(rc.records(state)) == state
        q = rc.next_question(state)
        if q is None:
            break
        state, _ = rc.answer(state, q.id, q.options[-1].id)
    assert rc.result(state) == rc.Result(False, 4, 0)


def test_source_line_wording():
    view = sample()
    assert rc.source_line(view, "facts[m1]") == (
        "Medication: Hold Metformin, 500 mg, oral, twice daily")
    assert rc.source_line(view, "facts[a1]") == "Allergy: Penicillin; reaction: Rash"
    assert rc.source_line(view, "items[t1]") == (
        "Pending test: Repeat urea and electrolytes; due: 25 Dec 2026, 06:00 UTC; "
        "owner: dr.a@example.test")
    assert rc.source_line(view, "follow_up_deadline") == (
        "Follow-up deadline: 25 Dec 2026, 14:00 UTC")


_DUMP = """
import random
import re
from app.domain import receiver_check as rc
from tests.check.test_rules import sample
print([rc.build_check(sample(), random.Random(20261224), [("facts[m1]", "dose")])])
"""


def test_fixed_seed_is_identical_across_processes():
    def dump(hash_seed):
        env = dict(os.environ, PYTHONHASHSEED=hash_seed)
        return subprocess.run([sys.executable, "-c", _DUMP], cwd=ROOT, env=env,
                              capture_output=True, text=True, check=True).stdout

    first = dump("1")
    assert "Question(" in first
    assert first == dump("2") == dump("31337")


# ---------------------------------------------------------------- earlier checks on this content

def _shown_view():
    return sample()


def _asked(view, shown, seed):
    return rc.build_check(view, Random(seed), shown=shown)


@pytest.mark.parametrize("seed", range(20))
def test_what_earlier_checks_showed_is_not_asked_while_something_else_can_be(seed):
    view = _shown_view()
    shown = "What dose of Ceftriaxone is written? | In the contingency plan, what should be done " \
            "if \"temperature above 38.5 C\"?"
    for question in _asked(view, shown, seed):
        assert not rc.contains(shown, question.correct_text)


@pytest.mark.parametrize("seed", range(20))
def test_a_handoff_shown_in_full_can_still_be_checked(seed):
    view = _shown_view()
    everything = " | ".join(q.correct_text for s in range(60) for planned in
                            [rc.build_check(view, Random(s))]
                            for q in (*planned, *(p.follow_up for p in planned if p.follow_up)))
    assert len(_asked(view, everything, seed)) == rc.budget(view)


# ---------------------------------------------------------------- a sender's own wording

def _own_wording():
    """A drug, an allergen and a contingency that no pool holds."""
    return HandoffView(
        id="own", summary="Synthetic.", priority="HIGH", illness_severity="UNSTABLE",
        allergy_status="HAS_ALLERGIES", follow_up_deadline=datetime(2026, 12, 25, 14, 0),
        facts=(
            FactView("m", "MEDICATION", {"drug": "Dalteparin", "action": "START",
                                         "dose": "40 mg", "frequency": "twice daily"}),
            FactView("a", "ALLERGY", {"substance": "Hair dye", "reaction": "scalp burning",
                                      "severity": "MILD"}),
            FactView("c", "CONTINGENCY", {"condition": "the cast feels tight",
                                          "action": "split the cast and elevate"}),
        ))


def test_a_field_whose_own_wording_stands_out_is_asked_only_as_a_last_resort():
    view = _own_wording()
    for seed in range(100):
        fields = {q.fact_ref: q.field for q in rc.build_check(view, Random(seed))}
        assert fields["facts[m]"] != "drug"
        assert fields["facts[a]"] == "severity"
        # both its fields stand out: the plan is still asked about
        assert fields["facts[c]"] in ("condition", "action")


def test_a_pool_drug_is_still_asked_by_name():
    view = replace(_own_wording(), facts=(
        FactView("m", "MEDICATION", {"drug": "Warfarin", "action": "START", "dose": "5 mg"}),
        FactView("c", "CONTINGENCY", {"condition": "the cast feels tight",
                                      "action": "split the cast and elevate"})))
    asked = {q.field for seed in range(100) for q in rc.build_check(view, Random(seed))
             if q.fact_ref == "facts[m]"}
    assert "drug" in asked


@pytest.mark.parametrize("owner,asked", [("r", False), ("s", True), (None, True)])
def test_a_receiver_is_not_asked_who_owns_a_task_they_hold(owner, asked):
    view = replace(sample(), receiver_id="r")
    view = replace(view, tasks=(replace(view.tasks[0], owner_id=owner),))
    fields = set()
    for seed in range(200):
        for q in rc.build_check(view, random.Random(seed)):
            fields |= {(p.kind, p.field) for p in (q, q.follow_up) if p}
    assert (("PENDING_TEST", "owner") in fields) is asked
    assert ("PENDING_TEST", "due_date") in fields
