"""Tests for app/domain/gate.py. Every case starts from a handoff with no findings."""

from dataclasses import replace
from datetime import datetime, timedelta, timezone

import pytest

from app.domain.gate import RULES, evaluate
from app.domain.types import BLOCK, WARN, FactView, HandoffView, TaskView

NOW = datetime(2026, 1, 10, 12, 0)
LATER = NOW + timedelta(hours=6)
DEADLINE = NOW + timedelta(hours=12)


def med(id="m1", **changes):
    payload = {"drug": "Metoprolol", "action": "START", "dose": "25 mg",
               "reason": "new atrial fibrillation, rate 130"}
    payload.update(changes)
    return FactView(id, "MEDICATION", payload)


def allergy(substance, id="a1"):
    return FactView(id, "ALLERGY", {"substance": substance})


def plan(condition="HR above 130", action="call the registrar", id="c1"):
    return FactView(id, "CONTINGENCY", {"condition": condition, "action": action})


def task(id="t1", **changes):
    values = dict(title="Potassium level", item_type="LAB_TEST", due_date=LATER)
    values.update(changes)
    return TaskView(id, **values)


CLEAN = HandoffView(
    id="h1", summary="72M admitted with AF with RVR.", illness_severity="STABLE",
    allergy_status="NONE_KNOWN", follow_up_deadline=DEADLINE,
    facts=(med(), plan()), tasks=(task(),), sender_id="u1", receiver_id="u2")


def with_facts(*facts, **changes):
    return replace(CLEAN, facts=tuple(facts) + (plan(),), **changes)


def with_allergy(substance, **med_changes):
    return with_facts(med(**med_changes), allergy(substance), allergy_status="HAS_ALLERGIES")


def codes(view):
    return {f.code for f in evaluate(view, NOW)}


def test_clean_handoff_has_no_findings():
    assert evaluate(CLEAN, NOW) == []


FIRING = [
    ("NO_SEVERITY", replace(CLEAN, illness_severity=None), "illness_severity"),
    ("EMPTY_SUMMARY", replace(CLEAN, summary="  ... "), "summary"),
    ("ALLERGY_UNKNOWN", replace(CLEAN, allergy_status="UNKNOWN"), "allergy_status"),
    ("ALLERGY_NOT_LISTED", with_facts(med(), allergy("  "), allergy_status="HAS_ALLERGIES"),
     "allergy_status"),
    ("ALLERGY_CONTRADICTION", with_facts(med(), allergy("latex")), "allergy_status"),
    ("NO_DEADLINE", replace(CLEAN, follow_up_deadline=None, tasks=(task(),)),
     "follow_up_deadline"),
    ("DEADLINE_PAST", replace(CLEAN, follow_up_deadline=NOW, tasks=(
        task(item_type="OTHER", due_date=None),)), "follow_up_deadline"),
    ("MEDICATION_INCOMPLETE", with_facts(med(drug=None)), "facts[m1].drug"),
    ("MEDICATION_INCOMPLETE", with_facts(med(action="PAUSE")), "facts[m1].action"),
    ("DOSE_MISSING", with_facts(med(dose="")), "facts[m1].dose"),
    ("DOSE_MISSING", with_facts(med(action="INCREASE", dose=None)), "facts[m1].dose"),
    ("LAB_NO_DUE_DATE", replace(CLEAN, tasks=(task(due_date=None),)), "items[t1].due_date"),
    ("TASK_DUE_PAST", replace(CLEAN, tasks=(task(due_date=NOW - timedelta(seconds=1)),)),
     "items[t1].due_date"),
    ("RECEIVER_INACTIVE", replace(CLEAN, receiver_active=False), "receiver_id"),
    ("OWNER_INACTIVE", replace(CLEAN, tasks=(task(owner_active=False),)), "items[t1].owner_id"),
    ("DRUG_ALLERGY", with_allergy("metoprolol"), "facts[m1].drug"),
    ("START_AND_STOP", with_facts(med(), med("m2", drug=" METOPROLOL 25mg", action="STOP")),
     "facts[m2].action"),
    ("NO_CONTINGENCY", replace(CLEAN, illness_severity="WATCHER", facts=(med(),)), "facts"),
    ("NO_CONTINGENCY", replace(CLEAN, illness_severity="UNSTABLE",
                               facts=(med(), plan(action=" "))), "facts"),
    ("STABLE_NO_CONTINGENCY", replace(CLEAN, facts=(med(),)), "facts"),
    ("MEDICATION_NO_REASON", with_facts(med(reason=" - ")), "facts[m1].reason"),
    ("MEDICATION_PADDED_REASON", with_facts(med(reason="Start metoprolol")), "facts[m1].reason"),
    ("VAGUE_WORDING", replace(CLEAN, summary="AF. Monitor closely."), "summary"),
    ("NO_TASKS", replace(CLEAN, tasks=()), "items"),
    ("PRN_NO_INDICATION", with_facts(med(frequency="PRN", reason="")), "facts[m1].reason"),
    ("UNSTRUCTURED_MEDICATION_NOTE", replace(CLEAN, medication_notes="warfarin was stopped"),
     "medication_changes"),
    ("UNSTRUCTURED_TEST_NOTE", replace(CLEAN, pending_test_notes="blood culture pending"),
     "pending_tests"),
]


@pytest.mark.parametrize("code,view,field", FIRING)
def test_rule_fires(code, view, field):
    assert (code, field) in {(f.code, f.field) for f in evaluate(view, NOW)}


def test_a_task_due_after_the_follow_up_is_no_longer_warned_about():
    """Dropped by the owner on 24 December: it warned about most clean handoffs."""
    assert evaluate(replace(CLEAN, tasks=(task(due_date=DEADLINE + timedelta(days=1)),)), NOW) == []


@pytest.mark.parametrize("severity,article", [("UNSTABLE", "An unstable"), ("WATCHER", "A watcher")])
def test_the_missing_plan_message_reads_well(severity, article):
    found = evaluate(replace(CLEAN, illness_severity=severity, facts=(med(),)), NOW)
    assert [f.message for f in found] == [f"{article} patient has no contingency plan."]


def test_every_rule_has_a_firing_case_and_a_quiet_case():
    all_codes = {r.code for r in RULES}
    assert len(all_codes) == len(RULES)
    assert {code for code, _, _ in FIRING} == all_codes
    assert {code for code, _ in QUIET} == all_codes
    assert all(r.level in (BLOCK, WARN) and r.reason and "\n" not in r.reason for r in RULES)


QUIET = [
    ("NO_SEVERITY", replace(CLEAN, illness_severity="watcher")),
    ("EMPTY_SUMMARY", replace(CLEAN, summary="CAP")),
    ("ALLERGY_UNKNOWN", with_allergy("latex")),
    ("ALLERGY_NOT_LISTED", with_allergy("latex")),
    ("ALLERGY_CONTRADICTION", with_facts(med(), allergy("NKDA"))),
    ("NO_DEADLINE", CLEAN),
    ("DEADLINE_PAST", replace(CLEAN, follow_up_deadline=NOW + timedelta(seconds=1), tasks=(
        task(item_type="OTHER", due_date=None),))),
    ("MEDICATION_INCOMPLETE", with_facts(med(action="hold", dose=None))),
    ("DOSE_MISSING", with_facts(med(action="STOP", dose=None))),
    ("DOSE_MISSING", with_facts(med(action="DECREASE", dose=None))),
    ("LAB_NO_DUE_DATE", replace(CLEAN, tasks=(task(item_type="OTHER", due_date=None),))),
    ("LAB_NO_DUE_DATE", replace(CLEAN, tasks=(task(due_date=None, done=True),))),
    ("TASK_DUE_PAST", replace(CLEAN, tasks=(task(due_date=NOW),))),
    ("TASK_DUE_PAST", replace(CLEAN, tasks=(task(due_date=NOW - timedelta(1), done=True),))),
    ("RECEIVER_INACTIVE", replace(CLEAN, sender_active=False)),
    ("OWNER_INACTIVE", replace(CLEAN, tasks=(task(owner_active=False, done=True),))),
    ("DRUG_ALLERGY", with_allergy("penicillin")),
    ("DRUG_ALLERGY", with_allergy("metoprolol", action="STOP", dose=None)),
    ("START_AND_STOP", with_facts(med(), med("m2", drug="bisoprolol", action="STOP"))),
    ("NO_CONTINGENCY", replace(CLEAN, illness_severity="UNSTABLE")),
    ("STABLE_NO_CONTINGENCY", CLEAN),
    ("MEDICATION_NO_REASON", with_facts(med(reason="AKI"))),
    ("MEDICATION_PADDED_REASON", with_facts(med(reason="rash"))),
    ("VAGUE_WORDING", replace(CLEAN, summary="Review at 18:00. Monitor K closely q4h.")),
    ("NO_TASKS", CLEAN),
    ("PRN_NO_INDICATION", with_facts(med(frequency="PRN", reason="palpitations"))),
    ("UNSTRUCTURED_MEDICATION_NOTE",
     replace(CLEAN, medication_notes="Metoprolol started today")),
    ("UNSTRUCTURED_TEST_NOTE", replace(CLEAN, pending_test_notes="K / potassium due 18:00")),
]


@pytest.mark.parametrize("code,view", QUIET)
def test_rule_stays_quiet(code, view):
    assert code not in codes(view)


SHORTHAND = [
    "paracetamol 1 g PRN for pain", "STAT ECG", "NPO from midnight", "piperacillin q8h",
    "metformin BD", "amoxicillin TDS", "enoxaparin OD", "insulin QDS with meals",
    "temazepam nocte PRN for insomnia", "salbutamol PRN for wheeze",
    "morphine 2.5 mg SC q4h PRN pain", "furosemide 40 mg IV STAT", "NBM for OGD",
    "obs q4h", "BM QID ac/hs", "K+ 6.1, repeat U&E STAT", "SpO2 >92% on 2L NC",
    "IVF 1L NS over 8h", "DVT ppx: enoxaparin 40 mg SC OD", "Hx of CKD 3b, T2DM, HTN",
    "s/p lap appy POD1", "CXR: RLL consolidation", "GCS 15/15, A&Ox3", "DNACPR, for ward care",
    "ondansetron as needed for nausea", "lactulose as required for constipation",
    "PCM SOS for fever", "f/u CBC, LFTs in AM", "c/o SOB, ?PE, CTPA ordered",
    "I/O charting, daily wt", "abx D3/7", "hold ACEi ?AKI", "rv 0600", "NEWS2 3 -> escalate if ≥5",
]


@pytest.mark.parametrize("phrase", SHORTHAND)
def test_shorthand_raises_nothing(phrase):
    view = replace(
        CLEAN, summary=phrase, additional_notes=phrase,
        facts=(med(reason=phrase), plan(condition=phrase, action=phrase)),
        tasks=(task(item_type="OTHER", title=phrase, description=phrase),))
    assert evaluate(view, NOW) == []


@pytest.mark.parametrize("frequency", ["BD", "TDS", "q8h", "STAT", "PRN pain",
                                       "q6h PRN for nausea", "as needed for pain"])
def test_shorthand_frequency_raises_nothing(frequency):
    assert evaluate(with_facts(med(frequency=frequency, reason="chest pain")), NOW) == []
    if "for" in frequency or "pain" in frequency:  # the indication can be inline
        assert evaluate(with_facts(med(frequency=frequency)), NOW) == []


@pytest.mark.parametrize("frequency", ["PRN", "q4h prn max 4 doses in 24 h", "p.r.n.", "SOS", "PRN IV"])
def test_prn_dosing_words_are_not_an_indication(frequency):
    assert "PRN_NO_INDICATION" in codes(with_facts(med(frequency=frequency, reason="PRN")))


@pytest.mark.parametrize("substance,drug", [
    ("Penicillin", "Amoxicillin 500 mg"), ("penicillins", "co-amoxiclav"),
    ("PENICILLIN", "CoAmoxiclav"), ("amoxicillin", "Penicillin V"),
    ("Amoxicillin", "amoxicillin/clavulanate"), ("amoxicillin-clavulanate", "Amoxicillin"),
    ("sulfa drugs", "co-trimoxazole"), ("NSAIDs", "ibuprofen"), ("Aspirin (rash)", "aspirin"),
])
def test_drug_matches_allergy(substance, drug):
    assert "DRUG_ALLERGY" in codes(with_allergy(substance, drug=drug))


@pytest.mark.parametrize("substance,drug", [
    ("amoxicillin", "flucloxacillin"), ("penicillin", "ceftriaxone"),
    ("insulin glargine", "insulin lispro"), ("sodium valproate", "sodium chloride"),
    ("cillin", "amoxicillin"), ("latex", "metoprolol"),
])
def test_drug_does_not_match_allergy(substance, drug):
    assert "DRUG_ALLERGY" not in codes(with_allergy(substance, drug=drug))


@pytest.mark.parametrize("reason", [
    "as per plan", "Clinically indicated.", "metoprolol started as advised", "per protocol",
    "pain pain relief", "rate control rate control", "AF AF control",
])
def test_padded_reasons(reason):
    assert "MEDICATION_PADDED_REASON" in codes(with_facts(med(reason=reason)))


@pytest.mark.parametrize("reason", [
    "AKI", "K+ 6.6", "per sepsis protocol", "BP 180/100, BP rising despite amlodipine",
    "pain in leg and in back", "बुखार", "↑HR",
])
def test_brief_but_real_reasons(reason):
    assert evaluate(with_facts(med(reason=reason)), NOW) == []


def test_same_reason_on_two_drugs_is_fine():
    assert evaluate(with_facts(med(action="HOLD", reason="AKI"),
                               med("m2", drug="ramipril", action="HOLD", reason="AKI")), NOW) == []


@pytest.mark.parametrize("phrase", ["Follow-up soon", "keep an   eye on him", "WHEN POSSIBLE"])
def test_vague_variants_in_each_kind_of_field(phrase):
    view = replace(
        CLEAN, additional_notes=phrase, facts=(med(), plan(action=phrase)),
        tasks=(task(description=phrase),))
    fields = {f.field for f in evaluate(view, NOW) if f.code == "VAGUE_WORDING"}
    assert fields == {"additional_notes", "facts[c1].action", "items[t1].description"}


@pytest.mark.parametrize("phrase", ["unchecked sooner", "review laterally", "soon", "stable"])
def test_vague_needs_the_whole_phrase(phrase):
    assert evaluate(replace(CLEAN, summary=phrase), NOW) == []


@pytest.mark.parametrize("note", ["None", "nil.", "N/A", "No changes", "", "  "])
def test_empty_notes_are_ignored(note):
    assert evaluate(replace(CLEAN, medication_notes=note, pending_test_notes=note), NOW) == []


def test_order_is_blocks_first_then_field_and_keys_are_unique():
    view = HandoffView(id="h", summary="", facts=(med(dose=None, reason=""),) * 2,
                       tasks=(task(due_date=None),), receiver_active=False)
    result = evaluate(view, NOW)
    keys = [(f.level != BLOCK, f.field, f.code) for f in result]
    assert keys == sorted(keys)
    assert len({(f.code, f.field) for f in result}) == len(result)
    assert {f.level for f in result} == {BLOCK, WARN}
    assert all(f.message and f.fix for f in result)
    assert result == evaluate(view, NOW)


def test_aware_datetimes_are_compared_in_utc():
    ist = timezone(timedelta(hours=5, minutes=30))
    ahead = (NOW + timedelta(hours=6)).replace(tzinfo=timezone.utc).astimezone(ist)
    view = replace(CLEAN, follow_up_deadline=ahead, tasks=(task(due_date=ahead),))
    assert evaluate(view, NOW) == []
    assert evaluate(view, NOW.replace(tzinfo=timezone.utc)) == []


ODD = [None, "", " ", 0, 5, True, 1.5, [], {}, ["x"], 10 ** 5000, "x" * 100_000,
       "word " * 20_000, "as " * 20_000, "keep " * 20_000, "💊", "\x00", "\ud800",
       "Ａｍｏｘｉｃｉｌｌｉｎ", "دواء"]


@pytest.mark.parametrize("value", ODD, ids=[str(i) for i in range(len(ODD))])
def test_never_raises_on_odd_values(value):
    keys = ("drug", "action", "dose", "route", "frequency", "reason", "substance", "condition")
    payload = {key: value for key in keys}
    view = HandoffView(
        id="h", summary=value, priority=value, illness_severity=value, allergy_status=value,
        follow_up_deadline=value, medication_notes=value, pending_test_notes=value,
        additional_notes=value,
        facts=tuple(FactView(value if isinstance(value, str) else "f", kind, payload)
                    for kind in ("MEDICATION", "ALLERGY", "CONTINGENCY")),
        tasks=(TaskView("t", title=value, item_type=value, description=value, due_date=value),))
    assert isinstance(evaluate(view, NOW), list)


@pytest.mark.parametrize("payload", [{}, None, "text", [1]])
def test_never_raises_on_missing_payload(payload):
    view = replace(CLEAN, facts=tuple(
        FactView(str(i), kind, payload)
        for i, kind in enumerate(("MEDICATION", "ALLERGY", "CONTINGENCY", None))))
    assert "MEDICATION_INCOMPLETE" in codes(view)


def test_never_raises_on_missing_collections():
    assert evaluate(replace(CLEAN, facts=None, tasks=None), NOW)


def test_very_long_drug_and_allergen_names():
    long = "word " * 20_000
    assert "DRUG_ALLERGY" not in codes(with_allergy("penicillin " + long, drug=long + "x"))
    assert "DRUG_ALLERGY" in codes(with_allergy("penicillin", drug=long + "amoxicillin"))


def test_digits_inside_a_drug_name_are_kept():
    pair = with_facts(med(drug="Vitamin B12"), med("m2", drug="Vitamin D3", action="STOP"))
    assert "START_AND_STOP" not in codes(pair)
    assert "DRUG_ALLERGY" not in codes(with_allergy("vitamin B12", drug="Vitamin D3"))
    assert "DRUG_ALLERGY" in codes(with_allergy("vitamin B12", drug="Vitamin B12 1000mcg"))


def test_a_trend_of_readings_is_not_padded():
    reason = "HR 130, HR 110, BP 90/50, BP 100/60"
    assert "MEDICATION_PADDED_REASON" not in codes(with_facts(med(reason=reason)))


@pytest.mark.parametrize("reason", ["As per doctor's orders", "As per doctor\u2019s orders"])
def test_possessive_does_not_hide_padding(reason):
    assert "MEDICATION_PADDED_REASON" in codes(with_facts(med(reason=reason)))


@pytest.mark.parametrize("frequency", [
    "as needed every 6 hours", "PRN BID", "PRN TID", "PRN at night", "PRN after meals",
    "for 5 days PRN",
])
def test_prn_timing_is_not_an_indication(frequency):
    assert "PRN_NO_INDICATION" in codes(with_facts(med(frequency=frequency, reason="")))


@pytest.mark.parametrize("frequency", ["for pain PRN", "if temperature over 38, PRN"])
def test_prn_indication_may_come_before_the_marker(frequency):
    assert "PRN_NO_INDICATION" not in codes(with_facts(med(frequency=frequency, reason="")))


@pytest.mark.parametrize("substance,drug", [
    ("amoxicillin", "co-amoxiclav"), ("amoxicillin", "Augmentin"),
    ("sulfamethoxazole", "co-trimoxazole"), ("piperacillin", "Tazocin"),
    ("alpha beta gamma delta epsilon", "Alpha beta gamma delta epsilon"),
])
def test_combinations_and_long_names_match(substance, drug):
    assert "DRUG_ALLERGY" in codes(with_allergy(substance, drug=drug))


def test_note_may_name_a_drug_by_its_distinctive_word():
    def note(drug, text):
        return codes(replace(with_facts(med(drug=drug)), medication_notes=text))

    assert "UNSTRUCTURED_MEDICATION_NOTE" not in note("Metoprolol tartrate", "metoprolol started")
    assert "UNSTRUCTURED_MEDICATION_NOTE" in note("sodium valproate", "sodium chloride started")
