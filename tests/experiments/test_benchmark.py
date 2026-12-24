"""Scoring, field matching and determinism of E1.

The changed gate is never run here on the seed of its own test (revised.SEED): that run must
be the first. The real rules are tried on the hand-written case below, and the registered
gate once more on a few cases of the test it has already had.
"""

import copy
import json

import pytest

from experiments.benchmark import gates, revised, score
from experiments.benchmark.classes import NO_ORIGINAL_COLUMN, NOT_REPRESENTABLE, TARGETED_BY
from experiments.benchmark.generator import VARIANTS
from experiments.benchmark.matching import LIST_KIND, canonical, matches
from experiments.stats import MASTER_SEED, ROOT

F = gates.finding

CASE = {
    "case_id": "hand", "now": "2027-03-01T08:00:00Z", "shorthand": ["PRN"],
    "staff": [{"id": "s", "label": "a@example.org", "role": "doctor", "active": True},
              {"id": "r", "label": "b@example.org", "role": "doctor", "active": True}],
    "handoff": {
        "summary": "Hand-written test case", "illness_severity": "STABLE", "priority": "LOW",
        "allergy_status": "HAS_ALLERGIES", "follow_up_deadline": "2027-03-01T20:00:00Z",
        "medication_notes": None, "pending_test_notes": None, "additional_notes": None,
        "sender": "s", "receiver": "r",
        "facts": [
            {"id": "m1", "kind": "MEDICATION",
             "payload": {"drug": "Metformin", "action": "HOLD", "reason": "AKI"}},
            {"id": "a1", "kind": "ALLERGY", "payload": {"substance": "Latex"}}],
        "tasks": [{"id": "t1", "title": "Renal function", "item_type": "LAB_TEST",
                   "description": "monitor closely", "due_date": None, "owner": "s",
                   "proposed_to": "r"}]},
    "label": {"fault_type": None, "variant": None, "field": None, "description": None},
}


def labelled(variant, field, fault_type="x"):
    case = copy.deepcopy(CASE)
    case["label"] = {"fault_type": fault_type, "variant": variant, "field": field,
                     "description": ""}
    return case


def test_one_vocabulary_for_both_sides():
    assert canonical("receiver_id") == "receiver"
    assert canonical("items[t1].owner_id") == "items[t1].owner"
    assert canonical("items") == "tasks"
    assert canonical("medication_changes") == "medication_notes"
    assert canonical("pending_tests") == "pending_test_notes"
    assert canonical("items[t1].due_date") == "items[t1].due_date"


def test_primary_match_is_the_exact_field():
    case = labelled("dose_ten_times_too_high", "facts[m1].dose")
    assert matches(F("c", "WARN", "facts[m1].dose"), case)
    for other in ("facts[m1].drug", "facts[m1]", "facts[m2].dose", "facts", ""):
        assert not matches(F("c", "BLOCK", other), case, linked=True)


def test_a_missing_plan_finding_does_not_catch_a_missing_medication():
    case = labelled("medication_change_not_listed", "facts")
    plan = F("NO_CONTINGENCY", "BLOCK", "facts", "CONTINGENCY")
    assert not matches(plan, case)
    assert matches(plan, labelled("contingency_absent", "facts"))
    assert matches(F("c", "WARN", "facts"), case)  # a gate that names no kind
    assert matches(F("NO_TASKS", "WARN", "items", "TASK"),
                   labelled("drug_monitoring_not_listed", "tasks"))


@pytest.mark.parametrize("variant, field, finding_field", [
    ("allergy_entry_missing", "facts", "allergy_status"),
    ("medication_change_not_listed", "facts", "medication_changes"),
    ("pending_test_not_listed", "tasks", "pending_tests"),
    ("none_known_but_allergy_listed", "allergy_status", "facts[a1].substance")])
def test_linked_fields_count_only_in_the_secondary_figure(variant, field, finding_field):
    case = labelled(variant, field)
    found = F("c", "WARN", finding_field)
    assert not matches(found, case)
    assert matches(found, case, linked=True)


def test_an_allergy_conflict_links_to_a_started_drug_only():
    case = labelled("started_drug_is_allergen", "facts[a1].substance")
    found = F("c", "BLOCK", "facts[m1].drug")
    assert not matches(found, case, linked=True)  # m1 is only held
    case["handoff"]["facts"][0]["payload"]["action"] = "START"
    assert matches(found, case, linked=True) and not matches(found, case)


def test_the_tables_name_real_variants():
    names = {v[1] for v in VARIANTS}
    for table in (NOT_REPRESENTABLE, NO_ORIGINAL_COLUMN, set(TARGETED_BY), set(LIST_KIND)):
        assert table <= names


def test_targeted_codes_are_rules_of_the_gate():
    from app.domain.gate import RULES
    assert set(TARGETED_BY.values()) <= {rule.code for rule in RULES}


def test_scoring_separates_blocks_warnings_and_unrelated_blocks():
    clean, faulty = copy.deepcopy(CASE), labelled("dose_missing", "facts[m1].dose", "missing_fact")
    wrong = [F("c", "BLOCK", "summary")]
    assert score.score_case(clean, wrong) == {"blocked": True, "warned": False, "codes": ["c"]}
    miss = score.score_case(faulty, wrong)
    assert miss["unrelated_block"] and not miss["caught"]
    warned = score.score_case(faulty, wrong + [F("c", "WARN", "facts[m1].dose")])
    assert warned["caught"] and warned["by_warn_only"] and not warned["by_block"]
    assert not warned["unrelated_block"]

    cases = [clean, faulty, faulty]
    results = [score.score_case(clean, wrong), miss, warned]
    summary = score.summarise(cases, results)
    assert (summary["recall"]["all"]["caught"]["k"], summary["recall"]["all"]["caught"]["n"]) == (1, 2)
    assert summary["clean"]["false_block"]["k"] == 1
    assert summary["clean_by_token"]["PRN"]["false_block"]["n"] == 1
    # one caught fault and one clean case flagged
    assert (summary["precision"]["any_finding"]["k"], summary["precision"]["any_finding"]["n"]) == (1, 2)


def test_precision_is_also_given_over_every_flagged_case():
    clean, faulty = copy.deepcopy(CASE), labelled("dose_missing", "facts[m1].dose", "missing_fact")
    cases = [clean, faulty, faulty]
    results = [score.score_case(clean, [F("c", "BLOCK", "summary")]),
               score.score_case(faulty, [F("c", "BLOCK", "summary")]),
               score.score_case(faulty, [F("c", "BLOCK", "facts[m1].dose")])]
    summary = score.summarise(cases, results)
    # the registered figure leaves out the faulty case blocked only on another field
    assert (summary["precision"]["block"]["k"], summary["precision"]["block"]["n"]) == (1, 2)
    every = summary["precision_all_flagged"]["block"]
    assert (every["k"], every["n"]) == (1, 3)


def test_a_block_on_the_linked_field_is_counted_among_the_other_blocks():
    case = labelled("none_known_but_allergy_listed", "allergy_status", "contradiction")
    result = score.score_case(case, [F("c", "BLOCK", "facts[a1].substance")])
    row = score.summarise([case], [result])["recall"]["all"]
    assert row["unrelated_block"]["k"] == 1
    assert (row["unrelated_block_on_linked_field"]["k"],
            row["unrelated_block_on_linked_field"]["n"]) == (1, 1)


def verdict_report():
    """One clean case both arms warn on, and one fault only the new arm catches, by a rule
    that no one wrote for it."""
    clean = copy.deepcopy(CASE)
    fault = labelled("dose_ten_times_too_high", "facts[m1].dose", "contradiction")
    assert "dose_ten_times_too_high" not in TARGETED_BY

    def new(case):
        return [F("NOISY", "WARN", "facts[m1].dose")]

    arms = {"original": lambda case: [], "new_gate": new}
    results = {name: [score.score_case(c, gate(c)) for c in (clean, fault)]
               for name, gate in arms.items()}
    return {"stub": False, "cases": 2, "clean": 1, "faulty": 1,
            "gate": {"gate_commit": "x", "frozen_gate_commit": "x", "matches_frozen_gate": True,
                     "gate_sha256": "0" * 64},
            "arms": {n: score.summarise([clean, fault], r) for n, r in results.items()}}


def test_the_text_states_the_verdicts():
    text = score.markdown(verdict_report())
    assert "**H1 fails.**" not in text and "**H1 holds.**" in text
    assert "**H2 fails on both parts.**" in text and "a tie (0/1 against 0/1)" in text
    assert "Almost all of this is one noisy rule, NOISY: without it 0/1" in text


def test_the_committed_e1_result_still_renders():
    data = json.loads((ROOT / "experiments" / "results" / "e1.json").read_text(encoding="utf-8"))
    text = score.markdown(data)
    assert "**H1 holds.**" in text and "538/600 (89.7%)" in text
    assert "blocked, but not on the labelled field" in text


def test_gates_never_see_the_label():
    seen = []
    score.run([labelled("dose_missing", "facts[m1].dose")],
              {"spy": lambda case: seen.append(set(case)) or []}, 1)
    assert "label" not in seen[0] and "shorthand" not in seen[0]


def test_development_run_is_deterministic_and_refuses_the_benchmark_seed():
    with pytest.raises(ValueError):
        score.e1(dev=True, seed=MASTER_SEED, n_per_fault=1, n_clean=1)

    def once():
        report = score.e1(dev=True, n_per_fault=3, n_clean=4)
        report.pop("meta")
        return json.dumps(report, sort_keys=True)

    first = once()
    assert first == once()
    assert score.markdown(json.loads(first))


def test_original_rules_run_from_git_history():
    with gates.OriginalGate() as original:
        found = {(f["level"], f["field"]) for f in original(gates.blind(CASE))}
        late = copy.deepcopy(CASE)
        late["handoff"]["follow_up_deadline"] = "2027-03-01T07:00:00Z"
        late_fields = {f["field"] for f in original(gates.blind(late))}
    assert found == {("BLOCK", "facts[m1].reason"), ("BLOCK", "items[t1].due_date"),
                     ("BLOCK", "items[t1].description"), ("WARN", "")}
    assert "follow_up_deadline" in late_fields  # past by the case's own clock


def test_missing_history_stops_with_an_error():
    with pytest.raises(gates.OriginalUnavailable):
        with gates.OriginalGate(commit="0" * 40):
            pass


def test_unknown_original_message_is_not_dropped():
    with pytest.raises(ValueError):
        gates.original_findings({"items": []}, {"failures": ["something new"], "warnings": []})


@pytest.mark.parametrize("gate", [gates.registered_gate, gates.present_gate])
def test_new_gate_adapter(gate):
    found = gate(gates.blind(CASE))
    assert F("LAB_NO_DUE_DATE", "BLOCK", "items[t1].due_date") in found
    assert F("STABLE_NO_CONTINGENCY", "WARN", "facts", "CONTINGENCY") in found


def forbidden(*args, **kwargs):
    raise AssertionError("must not be reached")


def test_the_registered_run_scores_the_frozen_gate_not_the_one_in_the_app(monkeypatch):
    late = copy.deepcopy(CASE)
    late["handoff"]["tasks"][0]["due_date"] = "2099-01-01T00:00:00Z"
    dropped = F("TASK_AFTER_DEADLINE", "WARN", "items[t1].due_date")
    assert dropped in gates.registered_gate(gates.blind(late))
    assert dropped not in gates.present_gate(gates.blind(late))

    monkeypatch.setattr(gates, "present_gate", forbidden)
    report = score.e1(n_per_fault=1, n_clean=1)
    assert set(report["arms"]) == set(score.ARMS)
    committed = json.loads((ROOT / "experiments/results/e1.json").read_text(encoding="utf-8"))
    assert report["gate"] == committed["gate"]


def test_the_registered_run_refuses_changed_types_before_anything_runs(monkeypatch):
    real = gates.source_at
    monkeypatch.setattr(gates, "source_at", lambda commit, path=gates.GATE_FILE: (
        b"# another version\n" if path == gates.TYPES_FILE else real(commit, path)))
    monkeypatch.setattr(score, "generate", forbidden)
    monkeypatch.setattr(gates, "OriginalGate", forbidden)
    gates.gate_at.cache_clear()
    with pytest.raises(gates.GateNotFrozen):
        score.e1()


def test_the_changed_gate_is_never_scored_on_the_cases_that_led_to_the_change(monkeypatch):
    monkeypatch.setattr(revised, "generate", forbidden)
    with pytest.raises(ValueError):
        revised.revised(seed=MASTER_SEED)
    monkeypatch.setattr(revised, "git", lambda *args: " M app/domain/gate.py")
    with pytest.raises(revised.GateNotCommitted):
        revised.revised()


def test_original_rules_accept_every_kind_of_input():
    """Every item type and priority, the nulls a case may hold, and every message branch."""
    kinds = ("LAB_TEST", "MEDICATION", "FOLLOW_UP", "MONITORING", "CONSULTATION", "OTHER")
    full = copy.deepcopy(CASE)
    full["handoff"].update(summary="Septic, review later", priority="CRITICAL",
                           follow_up_deadline=None)
    full["handoff"]["facts"][0]["payload"]["reason"] = None
    full["handoff"]["tasks"] = [
        {"id": kind, "title": kind, "item_type": kind, "description": None, "due_date": None,
         "owner": "" if kind in ("FOLLOW_UP", "OTHER") else "s", "proposed_to": "r"}
        for kind in kinds]
    empty = copy.deepcopy(CASE)
    empty["handoff"].update(summary="", facts=[], tasks=[])
    long = copy.deepcopy(empty)
    long["handoff"]["summary"] = "x" * 501

    with gates.OriginalGate() as original:
        found = {f["field"] for f in original(gates.blind(full))}
        for priority in ("LOW", "MEDIUM", "HIGH", "CRITICAL"):
            empty["handoff"]["priority"] = priority
            assert {(f["code"], f["field"]) for f in original(gates.blind(empty))} == {
                ("SUMMARY", "summary"), ("NO_ITEMS", "items")}
        assert [f["code"] for f in original(gates.blind(long))] == ["SUMMARY", "NO_ITEMS"]
    assert found == {"summary", "follow_up_deadline", "facts[m1].reason",
                     "items[MEDICATION].description", "items[FOLLOW_UP].owner",
                     "items[OTHER].owner", "items[LAB_TEST].due_date", ""}
