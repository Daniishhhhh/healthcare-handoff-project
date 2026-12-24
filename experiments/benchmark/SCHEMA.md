# Brief for the synthetic handoff generator

Write `generator.py`: Python 3.11, standard library only, no network, no language model.

    generate(seed: int, n_per_fault: int, n_clean: int) -> list[dict]     # same seed, same output, byte for byte
    python generator.py --seed 1 --n-per-fault 5 --n-clean 10 > cases.json

A handoff passes one hospital patient from a sending clinician to a receiving clinician. Everything is synthetic: no real people, hospitals or records. Do not include patient names.

## Case
    {"case_id": str, "now": ISO 8601 UTC ("...Z"),
     "staff": [{"id", "label" (an @example.org address), "role": intern|nurse|doctor|admin, "active": bool}],
     "handoff": {
       "summary": str (at most 500 characters),
       "illness_severity": "STABLE"|"WATCHER"|"UNSTABLE"|null,
       "priority": "LOW"|"MEDIUM"|"HIGH"|"CRITICAL",
       "allergy_status": "UNKNOWN"|"NONE_KNOWN"|"HAS_ALLERGIES",
       "follow_up_deadline": ISO or null,
       "medication_notes": str|null, "pending_test_notes": str|null, "additional_notes": str|null,
       "sender": staff id, "receiver": staff id,
       "facts": [{"id", "kind", "payload"}],
       "tasks": [{"id", "title", "item_type": LAB_TEST|MEDICATION|FOLLOW_UP|MONITORING|CONSULTATION|OTHER,
                  "description": str|null, "due_date": ISO|null, "owner": staff id, "proposed_to": staff id|null}]},
     "label": {"fault_type": one of the six below or null, "variant": str or null, "field": str or null, "description": str or null},
     "shorthand": [tokens such as "PRN" that appear in the text]}

Fact payloads:
- MEDICATION {drug, action: START|STOP|INCREASE|DECREASE|HOLD, dose?, route?, frequency?, reason?}
- ALLERGY {substance, reaction?, severity?: MILD|MODERATE|SEVERE}
- CONTINGENCY {condition, action}   meaning "if <condition>, then <action>"

A pending test is a LAB_TEST task, not a fact. When a handoff is written, the sender owns every task and it is proposed to the receiver.
`field` names the faulty place: `summary`, `illness_severity`, `allergy_status`, `follow_up_deadline`, `receiver`, `facts`, `tasks`, `facts[<id>].dose`, `items[<id>].due_date`, `items[<id>].owner` and so on. Use the list name (`facts`, `tasks`) when something is missing altogether.

## Clean
Severity set; allergy status set and consistent with the allergies listed; a non-empty, specific summary; a deadline in the future; every medication change has drug, action and a specific reason, and a dose when started or increased; every pending test has a due date in the future; WATCHER and UNSTABLE patients have a contingency plan; no contradiction; everybody active.
At least half of the clean cases must use valid clinical shorthand in natural places (PRN with an indication, STAT, NPO, q8h, BD, TDS, IV, PO, SOB, NKDA, d/c, w/ and similar). Shorthand is never a fault.

## Faults: exactly one per faulty case, injected into an otherwise clean case
- `missing_fact`: something the receiver needs is absent
- `contradiction`: two parts of the handoff cannot both be true or safe
- `wrong_owner`: a task or the handoff points at the wrong person
- `impossible_deadline`: a time that cannot work
- `padded_rationale`: a reason that fills the space without giving a reason
- `unclear_instruction`: an instruction the receiver could not act on

For each type write at least 5 variants, from blatant to subtle. At least 2 per type must be subtle: the kind a careful clinician would notice but simple form validation would not (for example, a dose ten times too high, or a plausible colleague who is not the right one). Think about what really goes wrong in handoffs, not about how software might check it.

## Variety
Cover many kinds of patient, drug, test and plan. Vary sentence structure and length so cases are not one template with words swapped. Between 1 and 8 facts and 0 and 5 tasks. Mix severities and priorities realistically.
