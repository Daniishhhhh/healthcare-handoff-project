"""The exploratory per-rule table. Hand-made findings only; no real rule runs here."""

from experiments.benchmark.ablation import ablate, markdown
from experiments.benchmark.gates import finding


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
