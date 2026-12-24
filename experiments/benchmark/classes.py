"""How variants are grouped in the report. Fixed before the first official run.

NOT_REPRESENTABLE: the fault concerns an allergy, the illness severity or a contingency
plan, which the original's tables have no place for (docs/EVALUATION.md).

NO_ORIGINAL_COLUMN: not excluded by the protocol, but the faulty value (dose, route,
frequency) is not carried into the original either; reported as a sensitivity figure.

TARGETED_BY: the rule of the new gate whose written definition (app/domain/gate.py,
docstring and rule list) is meant to fire on the variant. A variant that is not listed has
no rule written for it (question Q1). The list was made by the author of this harness, who
did not write the gate or the generator, before the gate was run on any benchmark case, and
revised the same way for the gate frozen at 0a248c8. It is a judgement; per-variant figures are reported so that it can be regrouped.
"""

NOT_REPRESENTABLE = frozenset({
    "severity_unset", "severity_against_picture", "allergy_status_unknown",
    "none_known_but_allergy_listed", "allergy_entry_missing", "started_drug_is_allergen",
    "cross_reacting_allergy", "contingency_absent", "main_risk_plan_missing",
    "action_says_nothing", "condition_says_nothing", "condition_without_threshold",
    "action_without_specifics", "action_with_unclear_referent",
})

NO_ORIGINAL_COLUMN = frozenset({
    "dose_missing", "dose_ten_times_too_high", "unsafe_frequency", "route_cannot_work",
    "dose_by_reference",
})

TARGETED_BY = {
    "severity_unset": "NO_SEVERITY",
    "allergy_status_unknown": "ALLERGY_UNKNOWN",
    "allergy_entry_missing": "ALLERGY_NOT_LISTED",
    "contingency_absent": "NO_CONTINGENCY",
    "dose_missing": "DOSE_MISSING",
    "dose_by_reference": "DOSE_MISSING",
    "pending_test_not_listed": "UNSTRUCTURED_TEST_NOTE",
    "medication_change_not_listed": "UNSTRUCTURED_MEDICATION_NOTE",
    "none_known_but_allergy_listed": "ALLERGY_CONTRADICTION",
    "started_drug_is_allergen": "DRUG_ALLERGY",
    "cross_reacting_allergy": "DRUG_ALLERGY",
    "receiver_inactive": "RECEIVER_INACTIVE",
    "follow_up_in_past": "DEADLINE_PAST",
    "task_due_in_past": "TASK_DUE_PAST",
    "empty_filler": "MEDICATION_PADDED_REASON",
    "restates_the_action": "MEDICATION_PADDED_REASON",
    "deferred_to_authority": "MEDICATION_PADDED_REASON",
    "action_says_nothing": "VAGUE_WORDING",
    "condition_says_nothing": "VAGUE_WORDING",
}
