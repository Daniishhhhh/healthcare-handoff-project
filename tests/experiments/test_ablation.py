"""The exploratory per-rule table. Hand-made findings only; no real rule runs here."""

import json

from experiments.benchmark.ablation import ablate, markdown
from experiments.benchmark.gates import finding
from experiments.stats import ROOT


def case(variant=None, field=None):
    return {"label": {"fault_type": variant and "x", "variant": variant, "field": field},
            "handoff": {"facts": []}}


def test_a_rule_that_fires_everywhere_is_told_apart_from_one_that_notices():
    noisy = finding("NOISY", "WARN", "items[a].due_date")
    useful = finding("USEFUL", "BLOCK", "illness_severity")
    cases = [case(), case(), case("severity_unset", "illness_severity"),
             case("deadline_years_away", "items[a].due_date")]
    result = ablate(cases, [[noisy], [noisy], [noisy, useful], [noisy]])

    assert result["all_rules"]["caught"]["k"] == 2
    assert result["all_rules"]["caught_no_rule_written"]["k"] == 1
    assert result["all_rules"]["false_warning"]["k"] == 2
    rules = result["rules"]
    assert list(rules) == ["NOISY", "USEFUL"]
    assert rules["NOISY"]["fires_on_clean"]["k"] == 2
    assert (rules["NOISY"]["catches"], rules["NOISY"]["catches_no_rule_written"]) == (1, 1)
    assert rules["NOISY"]["without_it"]["caught"]["k"] == 1
    assert rules["NOISY"]["without_it"]["false_warning"]["k"] == 0
    assert rules["USEFUL"]["without_it"]["caught"]["k"] == 1
    assert rules["USEFUL"]["without_it"]["false_warning"]["k"] == 2


def test_the_table_says_it_came_after_the_results():
    arm = ablate([case()], [[]])
    assert "after the official results were seen" in markdown(
        {"arms": {"new_gate": arm, "original": arm}})


def test_a_catch_on_the_linked_field_is_counted_apart_from_the_strict_ones():
    linked = case("none_known_but_allergy_listed", "allergy_status")
    linked["handoff"]["facts"] = [{"id": "a1", "kind": "ALLERGY", "payload": {}}]
    row = ablate([case(), linked],
                 [[], [finding("R", "BLOCK", "facts[a1].substance")]])["rules"]["R"]
    assert (row["catches"], row["catches_linked"]) == (0, 1)


def test_the_committed_ablation_still_renders_and_says_it_is_strict():
    data = json.loads((ROOT / "experiments" / "results" / "e1_ablation.json")
                      .read_text(encoding="utf-8"))
    assert "strict matches only" in markdown(data)
