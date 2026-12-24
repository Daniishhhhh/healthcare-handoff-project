"""When is a finding "about the faulty field"? Fixed before the first official run.

PRIMARY ("caught"): the finding's field equals the label's field, after one vocabulary for
both (FIELD ALIASES):
    receiver_id -> receiver            items[<id>].owner_id -> items[<id>].owner
    items -> tasks                     medication_changes -> medication_notes
    pending_tests -> pending_test_notes
A label that names a whole list ("facts", "tasks": something is absent) is matched only by
a finding on that list, and when the finding says what kind of thing is missing ("about"),
the kind must be that of the variant (LIST_KIND). Without this, "no contingency plan" on
"facts" would count as catching a missing medication.

SECONDARY ("caught, linked fields"), reported separately: PRIMARY, or a finding on the
other end of a fault that has two ends (linked_fields). It depends only on the variant and
the case, never on the arm.

A finding with field "" matches nothing.
"""

import re

LIST_KIND = {
    "allergy_entry_missing": "ALLERGY", "contingency_absent": "CONTINGENCY",
    "main_risk_plan_missing": "CONTINGENCY", "medication_change_not_listed": "MEDICATION",
    "pending_test_not_listed": "TASK", "drug_monitoring_not_listed": "TASK",
}

_WHOLE = {"receiver_id": "receiver", "items": "tasks", "medication_changes": "medication_notes",
          "pending_tests": "pending_test_notes"}


def canonical(field: str) -> str:
    return _WHOLE.get(field, re.sub(r"^(items\[[^\]]*\])\.owner_id$", r"\1.owner", field))


def linked_fields(case: dict) -> set:
    variant = case["label"]["variant"]
    facts = case["handoff"]["facts"]

    def of(kind, key, actions=None):
        return {f"facts[{f['id']}].{key}" for f in facts
                if f["kind"] == kind and (not actions or f["payload"].get("action") in actions)}

    if variant in ("started_drug_is_allergen", "cross_reacting_allergy"):
        return of("MEDICATION", "drug", ("START", "INCREASE"))
    if variant == "none_known_but_allergy_listed":
        return of("ALLERGY", "substance")
    if variant == "allergy_entry_missing":
        return {"allergy_status"}
    if variant == "medication_change_not_listed":
        return {"medication_notes"}
    if variant == "pending_test_not_listed":
        return {"pending_test_notes"}
    if variant == "text_against_medicine_list":
        return of("MEDICATION", "action")
    return set()


def matches(finding: dict, case: dict, linked: bool = False) -> bool:
    label = case["label"]
    field = canonical(finding["field"])
    if not field:
        return False
    if field == canonical(label["field"]):
        about = finding.get("about")
        kind = LIST_KIND.get(label["variant"])
        return not (label["field"] in ("facts", "tasks") and about and kind and about != kind)
    return linked and field in linked_fields(case)
